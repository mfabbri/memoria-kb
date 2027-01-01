"""Claim proposals of the research host: checked against the indexed page, never trusted.

The host names profile (or a new person, place or event), field, value, document, page and quote. The CLI finds the quote on that
page, verifies the original file and assigns ID, source, method, confidence and `unreviewed`.
A document is linked to the store only by its exact ID or by an identical original file; a missing
one is registered under the corpus ID, and only by `track_claims` with `apply`.
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import re
import sqlite3
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

import yaml

from ..models import SourceDocument
from ..profile_repository import ProfileRepository
from ..source_catalog import resolve_source_registry_path
from ..sqlite_store import SQLiteEvidenceStore
from . import research_state
from .evidence_store_profile_status import _fetch_records
from .local_corpus import _bound_provenance
from .research_import import _record, retrieve_recorded_claims

RUNNER = "local-claim-propose"
MAX_CLAIMS = 8
# Used only when the page carries no OCR score: the review wizard needs a number.
DEFAULT_CONFIDENCE = 0.5
_REQUIRED = {"profile_id": 200, "field": 100, "value": 500, "document_id": 512, "page_id": 512, "quote": 1000}
_CONTEXT_CHARS = 200
ENTITY_KINDS = {"person": "persona", "place": "luogo", "event": "evento"}
_PROVISIONAL = ":provisional:"


def valid_claim_payload(payload: object) -> bool:
    if not isinstance(payload, dict) or set(payload) != {"claims"}:
        return False
    claims = payload["claims"]
    if not isinstance(claims, list) or not 1 <= len(claims) <= MAX_CLAIMS:
        return False
    for claim in claims:
        if not isinstance(claim, dict):
            return False
        # Exactly one of the two: a known ID, or a new entity named on the page.
        new = "new_entity" in claim
        required = {key: size for key, size in _REQUIRED.items() if not (new and key == "profile_id")}
        if not set(required) <= set(claim) <= {*required, "note", *(["new_entity"] if new else [])}:
            return False
        if new:
            entity = claim["new_entity"]
            if (not isinstance(entity, dict) or set(entity) != {"kind", "name"}
                    or entity["kind"] not in ENTITY_KINDS or not isinstance(entity["name"], str)
                    or not entity["name"].strip() or entity["name"] != entity["name"].strip()
                    or len(entity["name"]) > 200):
                return False
        for key, size in required.items():
            value = claim[key]
            if not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > size:
                return False
        note = claim.get("note", "")
        if not isinstance(note, str) or len(note) > 500:
            return False
    return True


class _Refused(ValueError):
    pass


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _known_profiles(evidence_store: Path, data_root: Path) -> set[str]:
    recorded = retrieve_recorded_claims(database=evidence_store) or {}
    known = {profile["profile_id"] for profile in recorded.get("profiles", [])}
    index = data_root / "ricerche" / "person_profiles" / "purocielo.index.jsonld"
    if index.is_file():
        known |= {entry.profile_id for entry in ProfileRepository(index).list_entries()}
    return known


def _provisional_id(kind: str, corpus_id: str, name: str) -> str:
    """One per written name and document: the same name elsewhere is not assumed to be the same entity."""
    written = " ".join(name.split()).casefold()
    return f"{kind}{_PROVISIONAL}" + _digest(json.dumps([corpus_id, written]).encode("utf-8"))[:20]


def _page_with_quote(index_db, claim: dict) -> tuple[str, str, dict]:
    """The exact passage of the indexed page, the text around it and the page metadata."""
    rows = index_db.execute("SELECT path,text,metadata FROM pages WHERE document_id=? AND page_id=? ORDER BY path",
                            (claim["document_id"], claim["page_id"])).fetchall()
    if not rows:
        raise _Refused("page_not_in_corpus_index")
    # Only line breaks and spacing may differ: the recorded span is always the page's own text.
    # A quote never starts or ends inside a word or a number: "2 ottobre" is not in "12 ottobre".
    head = r"(?<!\w)" if re.match(r"\w", claim["quote"]) else ""
    tail = r"(?!\w)" if re.search(r"\w$", claim["quote"]) else ""
    for body in (re.escape(claim["quote"]), r"\s+".join(map(re.escape, claim["quote"].split()))):
        for row in rows:
            text = row["text"]
            found = re.search(head + body + tail, text)
            if not found:
                continue
            start, end = found.span()
            meta = json.loads(row["metadata"])
            artifact = Path(meta.get("artifact_path") or row["path"].split("#page:")[0])
            if not artifact.is_file() or _digest(artifact.read_bytes()) != meta.get("artifact_sha256"):
                raise _Refused("corpus_artifact_changed")
            meta["artifact_path"] = str(artifact)
            around = text[max(0, start - _CONTEXT_CHARS):end + _CONTEXT_CHARS]
            return text[start:end], around, meta
    raise _Refused("quote_not_on_page")


def _page_images(index_db, corpus_id: str) -> int:
    """How many different page images the index holds for one document."""
    hashes = set()
    for (metadata,) in index_db.execute("SELECT metadata FROM pages WHERE document_id=?", (corpus_id,)):
        page = (json.loads(metadata).get("source_page") or {}).get("original_page") or {}
        hashes.add(page.get("source_image_hash"))
    return len(hashes - {None})


def _store_document(store_db, corpus_id: str, meta: dict, access_date: str,
                    page_images: int) -> tuple[str, SourceDocument | None]:
    """The store ID of the document, and the record to register when the store has none."""
    original_hash, original_path = meta.get("original_sha256"), meta.get("original_path")
    if meta.get("provenance_status") != "source_hash_verified" or not original_hash or not original_path:
        raise _Refused("original_not_verified")
    if page_images > 1:
        # No single file stands for the document: only its exact ID links it, and it is not registered here.
        if store_db.execute("SELECT 1 FROM source_documents WHERE document_id=?", (corpus_id,)).fetchone():
            return corpus_id, None
        raise _Refused("multipage_document_not_registered")
    same_file = [row[0] for row in store_db.execute(
        "SELECT document_id FROM source_documents WHERE content_hash=?", (original_hash,))]
    same_id = store_db.execute("SELECT content_hash FROM source_documents WHERE document_id=?",
                               (corpus_id,)).fetchone()
    found = sorted({*same_file, *([corpus_id] if same_id else [])})
    if len(found) > 1:
        raise _Refused("document_registered_more_than_once: " + ", ".join(found))
    if same_id and same_id[0] and same_id[0] != original_hash:
        raise _Refused("registered_document_has_another_file")
    if found:
        return found[0], None
    source_id = str(meta.get("source_id") or "")
    registry = yaml.safe_load(resolve_source_registry_path().read_text(encoding="utf-8-sig"))
    if source_id not in registry.get("enabled_sources", []):
        raise _Refused("source_not_enabled_in_registry")
    return corpus_id, SourceDocument(
        document_id=corpus_id, source_id=source_id, title=Path(original_path).name, access_date=access_date,
        media_type=mimetypes.guess_type(original_path)[0] or "application/octet-stream",
        local_path=str(original_path), content_hash=original_hash,
        metadata={"registration_method": "rcp_claim_proposal", "review_status": "unreviewed",
                  "archival_reference": str(meta.get("archival_reference") or "")})


def check_claims(index: Path, evidence_store: Path, data_root: Path, payload: dict, *,
                 access_date: str, allow_recorded: bool = False) -> dict:
    """Verify every proposal; one refused claim refuses the whole action. Read-only."""
    if not valid_claim_payload(payload):
        return {"status": "BLOCKED", "blockers": ["invalid_claim_payload"]}
    profiles = _known_profiles(evidence_store, data_root)
    recorded = retrieve_recorded_claims(database=evidence_store) or {}
    on_record = {(profile["profile_id"], field["field"], item["value"], item["source_document_id"]): item["claim_id"]
                 for profile in recorded.get("profiles", []) for field in profile["fields"]
                 for item in field["claims"]}
    provisional_names = {profile["profile_id"]: [profile["provisional_entity"]["name"]]
                         for profile in recorded.get("profiles", []) if profile.get("provisional_entity")}
    claims, registrations, refused = [], {}, []
    with closing(sqlite3.connect(Path(index).resolve().as_uri() + "?mode=ro", uri=True)) as index_db, \
            closing(sqlite3.connect(Path(evidence_store).resolve().as_uri() + "?mode=ro", uri=True)) as store_db:
        index_db.row_factory = sqlite3.Row
        for number, proposed in enumerate(payload["claims"]):
            try:
                entity = proposed.get("new_entity")
                if entity:
                    try:
                        _page_with_quote(index_db, {**proposed, "quote": entity["name"]})
                    except _Refused as error:
                        if str(error) != "quote_not_on_page":
                            raise
                        raise _Refused("entity_name_not_on_page") from None
                    profile_id = _provisional_id(entity["kind"], proposed["document_id"], entity["name"])
                else:
                    profile_id = proposed["profile_id"]
                    if profile_id not in profiles:
                        raise _Refused("unknown_profile_id")
                    if _PROVISIONAL in profile_id and profile_id not in {
                            _provisional_id(profile_id.split(":")[0], proposed["document_id"], name)
                            for name in provisional_names.get(profile_id, ())}:
                        raise _Refused("provisional_entity_of_another_document")
                span, around, meta = _page_with_quote(index_db, proposed)
                meta = _bound_provenance(meta, proposed["document_id"], index_db)
                document_id, registration = _store_document(
                    store_db, proposed["document_id"], meta, access_date,
                    _page_images(index_db, proposed["document_id"]))
                key = [profile_id, proposed["field"], proposed["value"], document_id]
                # Built on the corpus ID, so a later registration of the same file does not change it.
                claim_id = "claim:rcp:" + _digest(json.dumps(
                    [*key[:3], proposed["document_id"], proposed["page_id"], span],
                    ensure_ascii=False).encode("utf-8"))[:32]
                if not allow_recorded and tuple(key) in on_record:
                    raise _Refused("claim_already_recorded: " + on_record[tuple(key)])
                method = str(meta.get("transcription_method") or meta.get("kind") or "unknown")
                score = meta.get("confidence")
                scored = type(score) in (int, float) and 0 <= score <= 1
                note = proposed.get("note", "").strip()
                context = (f"Pagina {proposed['page_id']}. Testo {method}, non rivisto sull'originale. "
                           + (f"Entità NUOVA e provvisoria ({ENTITY_KINDS[entity['kind']]}): «{entity['name']}». "
                              "L'identità non è verificata. " if entity else "")
                           + ("" if scored else "Confidence convenzionale: la pagina non ha un punteggio. ")
                           + f"Testo circostante: {around}"
                           + (f" Nota dell'host, non verificata: {note}" if note else ""))
                if registration:
                    registrations[document_id] = asdict(registration)
                claims.append({
                    "@type": "CandidateEvidenceClaim", "@id": claim_id, "claim_id": claim_id,
                    **({"provisional_entity": dict(entity)} if entity else {}),
                    "profile_id": profile_id, "field": proposed["field"], "value": proposed["value"],
                    "source_id": str(meta.get("source_id") or "unknown"), "source_document_id": document_id,
                    "evidence_span": span, "context": context, "confidence": score if scored else DEFAULT_CONFIDENCE,
                    "extraction_method": "rcp_host_proposal_quote_verified:" + method,
                    "review_status": "unreviewed",
                    "provenance": {"corpus_document_id": proposed["document_id"], "page_id": proposed["page_id"],
                                   "raw_file": meta["original_path"], "original_sha256": meta["original_sha256"],
                                   "artifact_path": meta["artifact_path"],
                                   "artifact_sha256": meta["artifact_sha256"]},
                })
            except (_Refused, OSError, ValueError) as error:
                refused.append(f"claim[{number}]: {error}")
    if not refused and len({claim["claim_id"] for claim in claims}) != len(claims):
        refused.append("duplicate_claim_in_payload")
    if refused:
        return {"status": "BLOCKED", "blockers": refused}
    return {"status": "COMPLETED", "claims": claims, "documents_to_register": registrations,
            "claim_eligible": False, "network_used": False}


def _proposals(ledger: Path, campaign_id: str, track_id: str) -> list[dict]:
    """Claims persisted in the checkpoints of the successful proposal actions of one track."""
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        actions = {row[0]: json.loads(row[1]) for row in db.execute(
            "SELECT action_id,payload_json FROM rcp_actions WHERE track_id=? AND runner=?", (track_id, RUNNER))}
        rows = db.execute("SELECT payload_json,created_at FROM rcp_checkpoints WHERE campaign_id=? ORDER BY version",
                          (campaign_id,)).fetchall()
    found = {}
    for payload_json, created_at in rows:
        payload = json.loads(payload_json)
        action_id = payload.get("action_id")
        result = payload.get("result")
        if action_id in actions and isinstance(result, dict) and result.get("claims"):
            found[action_id] = {"action_id": action_id, "payload": actions[action_id],
                                "result": result, "access_date": str(created_at)[:10]}
    return list(found.values())


def track_claims(ledger: Path, evidence_store: Path, index: Path, data_root: Path, campaign_id: str,
                 track_id: str, *, apply: bool = False, expected_payload_hash: str = "") -> dict:
    """Preview, or with `apply` import the proposed claims and register the missing documents."""
    base = {"campaign_id": campaign_id, "track_id": track_id, "dispatch_allowed": False,
            "claim_promotion": False, "canonical_write_allowed": False}
    state = research_state.resume_campaign(ledger, campaign_id)
    proposals = _proposals(ledger, state["campaign_id"], track_id)
    if not proposals:
        return {**base, "status": "BLOCKED", "blockers": ["no_proposed_claims"]}
    proposed_ids = {claim["claim_id"] for proposal in proposals for claim in proposal["result"]["claims"]}
    next_step = ("review claims-preview --claims-json <claims_json> --source-documents-db <evidence store>, "
                 "then claims-wizard, research-import --receipt and research track-review")
    # Claims already in the store are never checked, offered or reviewed a second time.
    stored_claims = {
        record["payload"]["claim_id"]: record["payload"].get("source_import_file")
        for record in _fetch_records(db_path=Path(evidence_store), source_run_ids=[])
        if record["record_kind"] == "candidate_evidence_claim" and record["payload"].get("claim_id") in proposed_ids}
    if len(stored_claims) == len(proposed_ids):
        return {**base, "status": "ALREADY_IMPORTED", "writes": False, "claim_ids": sorted(proposed_ids),
                "claims_json": sorted(set(stored_claims.values())), "next_step": next_step}
    claims, documents, refused = {}, {}, []
    for proposal in proposals:
        # The runner returns the claims in the order of the payload.
        for asked, saved in zip(proposal["payload"]["claims"], proposal["result"]["claims"], strict=True):
            claim_id = saved["claim_id"]
            if claim_id in stored_claims or claim_id in claims:
                continue
            checked = check_claims(index, evidence_store, data_root, {"claims": [asked]},
                                   access_date=proposal["access_date"], allow_recorded=True)
            if checked["status"] != "COMPLETED" or checked["claims"][0]["claim_id"] != claim_id:
                refused.append({"claim_id": claim_id, "blockers": checked.get("blockers")
                                or ["proposed_claim_changed_since_the_cycle"]})
                continue
            claim = checked["claims"][0]
            claims[claim_id] = {**claim, "provenance": {**claim["provenance"], "action_id": proposal["action_id"]}}
            documents.update(checked["documents_to_register"])
    # One claim that no longer verifies does not hold back the others.
    if not claims:
        return {**base, "status": "BLOCKED", "blockers": ["no_verifiable_claim"], "refused_claims": refused}
    ordered = [claims[key] for key in sorted(claims)]
    documents = {d: v for d, v in documents.items() if any(c["source_document_id"] == d for c in ordered)}
    raw = json.dumps({"@type": "CandidateEvidenceClaimSet", "campaign_id": state["campaign_id"],
                      "track_id": track_id, "candidate_evidence_claims": ordered},
                     ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
    new_ids = [claim["claim_id"] for claim in ordered]
    run_id = "rcp-claims-" + _digest(json.dumps(new_ids).encode("utf-8"))[:24]
    claims_path = (data_root / "risultati" / "runs" / run_id / "candidate_evidence_claims.json").resolve()
    claims_path.parent.mkdir(parents=True, exist_ok=True)
    claims_path.write_bytes(raw)
    with closing(sqlite3.connect(Path(evidence_store).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        document_ids = sorted({claim["source_document_id"] for claim in ordered})
        stored = {document_id: documents.get(document_id) or json.loads(db.execute(
            "SELECT payload_json FROM source_documents WHERE document_id=?", (document_id,)).fetchone()[0])
            for document_id in document_ids}
    records = []
    for document_id, document in stored.items():
        records.append(_record(run_id, "source_document", document_id, {
            **document, "@type": "SourceDocument", "@id": document_id, "source_document_id": document_id,
            "profile_ids": sorted({c["profile_id"] for c in ordered if c["source_document_id"] == document_id}),
            "review_status": "unreviewed"}, claims_path))
    records += [_record(run_id, "candidate_evidence_claim", claim["claim_id"], claim, claims_path)
                for claim in ordered]
    records.sort(key=lambda record: record["record_id"])
    payload_hash = _digest(json.dumps(
        [[r["record_id"], r["payload_hash"]] for r in records], sort_keys=True).encode("utf-8"))
    summary = {"claims_json": str(claims_path), "claim_ids": new_ids,
               "documents_already_registered": sorted(set(document_ids) - set(documents)),
               "documents_to_register": [
                   {key: documents[d][key] for key in ("document_id", "source_id", "title", "local_path")}
                   for d in sorted(documents)],
               "payload_hash": payload_hash, **({"refused_claims": refused} if refused else {})}
    if not apply:
        return {**base, "status": "PREVIEW", "writes": False, **summary}
    if expected_payload_hash != payload_hash:
        return {**base, "status": "BLOCKED", "blockers": ["payload_hash_mismatch"], **summary}
    batch = {"@type": "EvidenceImportBatch", "import_batch_id": f"evidence-import:{run_id}:{payload_hash[:16]}",
             "source_run_id": run_id, "source_run_dir": str(claims_path.parent), "record_count": len(records),
             "payload_hash": payload_hash, "review_status": "unreviewed",
             "publication_status": "not_publishable_without_human_review"}
    for record in records:
        record["import_batch_id"] = batch["import_batch_id"]
    SQLiteEvidenceStore(evidence_store).import_research_bundle(
        batch=batch, records=records, apply=True,
        documents={d: (SourceDocument(**documents[d]), f"{run_id}:{d}", "would_register") for d in documents})
    return {**base, "status": "IMPORTED", "writes": True, **summary, "next_step": next_step}
