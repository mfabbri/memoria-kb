"""Validated, append-only import of an explicit research reconciliation and its receipts."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore

from .candidate_claim_reconciliation import load_claim_reconciliation
from .candidate_evidence_claim_review import DECISIONS, _json_bytes, _load_review_preview
from .evidence_store_import import _record_from_item
from .local_source_registration import register_local_source_document


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def _reference(path: Path) -> dict:
    path = path.resolve(strict=True)
    return {"path": str(path), "sha256": _digest(path.read_bytes())}


def _record(run_id: str, kind: str, key: str, payload: dict, source_file: Path) -> dict:
    record = _record_from_item(item={"@id": key, **payload}, source_run_id=run_id,
                               record_kind=kind, source_file=source_file.resolve())
    if record is None:
        raise ValueError("Could not construct evidence record")
    return record


def prepare_source_associations(*, manifest: Path, database: Path, run_id: str,
                                profiles_index: Path | None, apply: bool = False,
                                expected_payload_hash: str = "") -> dict:
    """Append documented research relevance without creating historical claims."""
    import sqlite3
    from contextlib import closing
    from dataclasses import asdict
    from caduti_fonti_report.profile_repository import ProfileRepository
    if not database.is_file() or not run_id.strip() or run_id != run_id.strip():
        raise ValueError("Existing store and stable run ID required")
    spec = _object(manifest)
    if spec.get("@type") != "SourceDocumentResearchAssociations" or not spec.get("associations"):
        raise ValueError("Nonempty source association manifest required")
    profiles = {e.profile_id for e in ProfileRepository(profiles_index).list_entries()} if profiles_index else set()
    records, seen = [], set()
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for item in spec["associations"]:
            doc_id, scope = item.get("source_document_id"), item.get("scope_id")
            reason = item.get("relevance", "")
            if (not isinstance(doc_id, str) or not isinstance(scope, str)
                    or (scope not in profiles and not scope.startswith("research:"))
                    or not isinstance(reason, str) or not reason.strip()):
                raise ValueError("Exact canonical profile or explicit research scope and relevance required")
            ref = item.get("provenance", {})
            path = (manifest.parent / ref.get("path", "")).absolute()
            if not path.is_file() or _digest(path.read_bytes()) != ref.get("sha256"):
                raise ValueError("Association provenance digest mismatch")
            row = db.execute("SELECT payload_json FROM source_documents WHERE document_id=?", (doc_id,)).fetchone()
            if not row:
                raise ValueError("SourceDocument must already be registered")
            document = json.loads(row[0])
            observations = json.loads(path.read_text(encoding="utf-8-sig"))
            observations = observations if isinstance(observations, list) else [observations]
            matched = [o for o in observations if isinstance(o, dict) and o.get("status") == "success"
                       and (o.get("source_document_id") == doc_id or
                            (document.get("url") and o.get("url") == document["url"]))]
            if len(matched) != 1:
                raise ValueError("Provenance must identify one successful observation of this document")
            key = "source-research-association:" + _digest(_json_bytes([doc_id, scope, ref["sha256"], reason]))
            if key in seen:
                raise ValueError("Duplicate source association")
            seen.add(key)
            records.append(_record(run_id, "source_research_association", key, {
                "@type": "SourceDocumentResearchAssociation", "@id": key,
                "source_document_id": doc_id, "scope_id": scope, "retrieval_scope_ids": [scope],
                "relevance": reason, "provenance": {"path": str(path), "sha256": ref["sha256"],
                                                  "observation": matched[0]},
                "source_document": document, "review_status": "unreviewed",
                "association_status": "candidate", "claim_eligible": False}, manifest))
    records.sort(key=lambda r: r["record_id"])
    sha = _digest(_json_bytes({"records": records}))
    if apply and expected_payload_hash != sha:
        raise ValueError("Apply requires the exact payload hash from the consolidated preview")
    batch = {"@type": "EvidenceImportBatch", "import_batch_id": f"evidence-import:{run_id}:{sha[:16]}",
             "source_run_id": run_id, "source_run_dir": str(manifest.resolve().parent),
             "record_count": len(records), "payload_hash": sha, "review_status": "unreviewed",
             "publication_status": "not_publishable_without_human_review"}
    for record in records:
        record["import_batch_id"] = batch["import_batch_id"]
    outcome = SQLiteEvidenceStore(database).import_research_bundle(batch=batch, records=records, documents={}, apply=apply)
    return {"@type": "ResearchImportResult" if apply else "ResearchImportPreview", "apply": apply,
            "batch": batch, "records": records, "record_kind_counts": {"source_research_association": len(records)},
            **outcome, "canonical_write_allowed": False, "claim_promotion_allowed": False}


def prepare_research_import(*, reconciliation: Path, validation_catalog: Path, receipts: list[Path],
                            document_previews: list[Path], database: Path, run_id: str, apply: bool = False) -> dict:
    if not run_id.strip() or run_id != run_id.strip():
        raise ValueError("An explicit stable run ID is required")
    if not database.is_file():
        raise ValueError("Operational database must already exist")
    comparison, comparison_ref = load_claim_reconciliation(reconciliation, validation_catalog)
    claims = {}
    groups = comparison["groups"]
    for group in groups:
        for observation in group["observations"]:
            claim = observation["item"]["source_claim"]
            claim_id = claim.get("@id") or claim.get("claim_id")
            if not claim_id or claim_id in claims:
                raise ValueError("Missing or duplicate claim ID")
            claims[claim_id] = claim
    if not claims:
        raise ValueError("Empty import is not permitted")
    document_ids = {c["source_document_id"] for c in claims.values()}
    documents = {}
    document_refs = {}
    for path in document_previews:
        preview = _object(path)
        if preview.get("apply") is not False or not isinstance(preview.get("source_document"), dict):
            raise ValueError("Expected a local SourceDocument registration preview")
        doc = preview["source_document"]
        metadata = doc.get("metadata", {})
        checked = register_local_source_document(
            database_path=database, file_path=Path(doc["local_path"]), source_id=doc["source_id"],
            title=doc["title"], access_date=doc["access_date"],
            archival_reference=metadata.get("archival_reference", ""), timestamp="")
        if checked["source_document"] != doc or checked["run_id"] != preview.get("run_id"):
            raise ValueError("SourceDocument preview differs from current file or registration")
        doc_id = doc["document_id"]
        if doc_id in documents:
            raise ValueError("Duplicate SourceDocument")
        documents[doc_id] = (SourceDocument(**doc), checked["run_id"], checked["status"])
        document_refs[doc_id] = _reference(path)
    if set(documents) != document_ids:
        raise ValueError("Document previews must match the exact claim SourceDocument IDs")
    for claim in claims.values():
        if documents[claim["source_document_id"]][0].source_id != claim["source_id"]:
            raise ValueError("Claim source differs from registered document")

    receipt_rows = []
    decisions = {}
    for path in receipts:
        receipt = _object(path)
        if (receipt.get("@type") != "CandidateEvidenceClaimReviewReceipt"
                or receipt.get("review_complete") is not True or receipt.get("review_status") != "complete"
                or receipt.get("canonical_write_allowed") is not False):
            raise ValueError("Expected a complete review-only claim receipt")
        from .candidate_evidence_claim_review import _checked_reference
        manifest_path, _ = _checked_reference(receipt.get("preview_manifest"), "receipt manifest")
        manifest, _, queue = _load_review_preview(manifest_path)
        if (receipt.get("claims_input") != manifest["claims_input"]
                or receipt.get("source_documents_catalog") != manifest["source_documents_catalog"]
                or receipt.get("preview_artifacts") != manifest["artifacts"]):
            raise ValueError("Receipt does not match its preview")
        rows = receipt.get("decisions")
        if not isinstance(rows, list) or not rows or receipt.get("decisions_source", {}).get("sha256") != _digest(
                _json_bytes({"decisions": rows})):
            raise ValueError("Invalid receipt decision digest")
        items = {item["claim_id"]: item for item in queue["items"]}
        if len(rows) != len(items):
            raise ValueError("Incomplete receipt decisions")
        ref = _reference(path)
        for row in rows:
            cid = row.get("claim_id")
            item = items.get(cid)
            if (not item or cid in decisions or cid not in claims or row.get("source_claim") != claims[cid]
                    or any(row.get(k) != v for k, v in item.items())
                    or row.get("decision") not in DECISIONS
                    or (row["decision"] == "needs_more_evidence" and not row.get("note", "").strip())):
                raise ValueError("Receipt decision does not match the reconciled claim")
            decisions[cid] = (row, ref)
        receipt_rows.append((receipt, ref))

    records = []
    for doc_id, (doc, _registration_run, _status) in sorted(documents.items()):
        records.append(_record(run_id, "source_document", doc_id, {
            "@type": "SourceDocument", "@id": doc_id, **asdict(doc), "source_document_id": doc_id,
            "profile_ids": sorted({c["profile_id"] for c in claims.values() if c["source_document_id"] == doc_id}),
            "registration_preview": document_refs[doc_id], "review_status": "unreviewed"}, reconciliation))
    for cid, claim in sorted(claims.items()):
        records.append(_record(run_id, "candidate_evidence_claim", cid, {
            **claim, "stable_document_reference": documents[claim["source_document_id"]][0].local_path}, reconciliation))
    for group in groups:
        records.append(_record(run_id, "candidate_claim_reconciliation", group["group_id"], {
            **group, "@id": group["group_id"], "review_status": "unreviewed",
            "reconciliation_reference": comparison_ref}, reconciliation))
    for cid, (decision, ref) in sorted(decisions.items()):
        key = "claim-review-decision:" + cid
        records.append(_record(run_id, "historical_review_decision", key, {
            "@type": "EvidenceStoreRecordPayload", "@id": key, "profile_id": decision["profile_id"],
            "source_document_id": decision["source_document_id"], "claim_id": cid,
            "review_status": decision["review_status"], "decision": decision, "receipt_reference": ref}, reconciliation))
    for receipt, ref in receipt_rows:
        key = "claim-review-receipt:" + ref["sha256"]
        records.append(_record(run_id, "candidate_claim_review_receipt", key, {
            "@type": receipt["@type"], "@id": key,
            "profile_ids": sorted({d["profile_id"] for d in receipt["decisions"]}), "receipt": receipt,
            "receipt_reference": ref, "review_status": receipt["review_status"]}, reconciliation))
    records.sort(key=lambda r: r["record_id"])
    payload_hash = _digest(_json_bytes({"records": records}))
    batch = {"@type": "EvidenceImportBatch", "import_batch_id": f"evidence-import:{run_id}:{payload_hash[:16]}",
             "source_run_id": run_id, "source_run_dir": str(reconciliation.resolve().parent),
             "record_count": len(records), "payload_hash": payload_hash, "review_status": "unreviewed",
             "publication_status": "not_publishable_without_human_review"}
    for record in records:
        record["import_batch_id"] = batch["import_batch_id"]
    outcome = SQLiteEvidenceStore(database).import_research_bundle(
        batch=batch, records=records, documents=documents, apply=apply)
    from collections import Counter
    return {"@type": "ResearchImportPreview" if not apply else "ResearchImportResult",
            "apply": apply, "run_id": run_id, "batch": batch, "documents": [asdict(x[0]) for x in documents.values()],
            "records": records, "record_kind_counts": dict(sorted(Counter(r["record_kind"] for r in records).items())),
            "reconciliation": comparison_ref, "receipt_count": len(receipt_rows), **outcome,
            "canonical_write_allowed": False, "profile_write_allowed": False, "claim_promotion_allowed": False}


def _verified_receipt(path: Path) -> tuple[dict, dict, Path]:
    """Check a completed claim receipt and everything its reviewer saw, allowing the catalog to have grown.

    The wizard binds a receipt to the whole catalog database, which any later write changes. All other
    checks of the review preview still apply.
    """
    from .candidate_evidence_claim_review import _checked_reference, _load_review_preview
    receipt = _object(path)
    if (receipt.get("@type") != "CandidateEvidenceClaimReviewReceipt"
            or receipt.get("review_complete") is not True or receipt.get("review_status") != "complete"
            or receipt.get("human_review_recorded") is not True
            or receipt.get("canonical_write_allowed") is not False):
        raise ValueError("Expected a complete review-only claim receipt")
    manifest_path, _ = _checked_reference(receipt.get("preview_manifest"), "receipt manifest")
    manifest, _, queue = _load_review_preview(manifest_path, catalog_may_have_grown=True)
    if (receipt.get("claims_input") != manifest.get("claims_input")
            or receipt.get("source_documents_catalog") != manifest.get("source_documents_catalog")
            or receipt.get("preview_artifacts") != manifest.get("artifacts")):
        raise ValueError("Receipt does not match its preview")
    items = {item["claim_id"]: item for item in queue["items"]}
    rows = receipt.get("decisions")
    if not isinstance(rows, list) or not rows or receipt.get("decisions_source", {}).get("sha256") != _digest(
            _json_bytes({"decisions": rows})):
        raise ValueError("Invalid receipt decision digest")
    if sorted(row.get("claim_id") for row in rows) != sorted(items):
        raise ValueError("Receipt decisions must cover the review queue exactly")
    for row in rows:
        if (any(row.get(k) != v for k, v in items[row["claim_id"]].items())
                or row.get("decision") not in DECISIONS):
            raise ValueError("Receipt decision does not match the reviewed claim")
    return receipt, items, Path(manifest["claims_input"]["path"])


def _verified_document(db, item: dict) -> dict:
    """The reviewed document must still be registered as the reviewer saw it."""
    row = db.execute("SELECT payload_json FROM source_documents WHERE document_id=?",
                     (item["source_document_id"],)).fetchone()
    if not row:
        raise ValueError(f"Reviewed SourceDocument is not in the store: {item['source_document_id']}")
    document = json.loads(row[0])
    seen = [("source_id", item["source_id"])]
    seen += [(key, item[f"source_document_{key}"]) for key in ("title", "url") if item.get(f"source_document_{key}")]
    changed = [key for key, value in seen if str(document.get(key) or "") != str(value or "")]
    if changed:
        raise ValueError(f"SourceDocument changed since the review ({', '.join(changed)}): "
                         f"{item['source_document_id']}")
    expected, local = document.get("content_hash"), document.get("local_path")
    if not expected:
        return {"document_content_verified": False, "basis": "registered_record_without_content_hash"}
    if not local or not Path(local).is_file() or _digest(Path(local).read_bytes()) != expected:
        raise ValueError(f"SourceDocument content is missing or changed: {item['source_document_id']}")
    return {"document_content_verified": True, "basis": "current_record_content_hash"}


def prepare_receipt_import(*, receipts: list[Path], database: Path, run_id: str, apply: bool = False,
                           expected_payload_hash: str = "") -> dict:
    """Append reviewed claims and their decisions for documents already in the store."""
    import sqlite3
    from collections import Counter
    from contextlib import closing
    if not run_id.strip() or run_id != run_id.strip() or not database.is_file() or not receipts:
        raise ValueError("Existing store, stable run ID and receipts required")
    records, unverified, unnoted, uncompared, decided, seen = {}, set(), set(), set(), {}, set()
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for path in receipts:
            receipt, items, claims_path = _verified_receipt(path)
            reference = _reference(path)
            if reference["sha256"] in seen:  # the same receipt copied elsewhere is one review
                continue
            seen.add(reference["sha256"])
            for row in receipt["decisions"]:
                cid, item = row["claim_id"], items[row["claim_id"]]
                check = _verified_document(db, item)
                decided.setdefault(cid, []).append(row["decision"])
                if not (item.get("source_document_title") or item.get("source_document_url")):
                    uncompared.add(item["source_document_id"])
                if not check["document_content_verified"]:
                    unverified.add(item["source_document_id"])
                # Older wizards allowed this note to be empty: the decision is kept as given and listed.
                if row["decision"] == "needs_more_evidence" and not str(row.get("note", "")).strip():
                    unnoted.add(cid)
                claim = item["source_claim"]
                built = [_record(run_id, "candidate_evidence_claim", cid,
                                 {**claim, "document_verification": check}, claims_path)]
                key = "claim-review-decision:" + cid
                built.append(_record(run_id, "historical_review_decision", key, {
                    "@type": "EvidenceStoreRecordPayload", "@id": key, "profile_id": row["profile_id"],
                    "source_document_id": row["source_document_id"], "claim_id": cid,
                    "review_status": row["review_status"], "decision": row, "receipt_reference": reference}, path))
                records.update({record["record_id"]: record for record in built})
            key = "claim-review-receipt:" + reference["sha256"]
            record = _record(run_id, "candidate_claim_review_receipt", key, {
                "@type": receipt["@type"], "@id": key,
                "profile_ids": sorted({d["profile_id"] for d in receipt["decisions"]}), "receipt": receipt,
                "receipt_reference": reference, "review_status": receipt["review_status"]}, path)
            records[record["record_id"]] = record
    ordered = [records[key] for key in sorted(records)]
    payload_hash = _digest(_json_bytes({"records": ordered}))
    if apply and expected_payload_hash != payload_hash:
        raise ValueError("Apply requires the exact payload hash from the preview")
    batch = {"@type": "EvidenceImportBatch", "import_batch_id": f"evidence-import:{run_id}:{payload_hash[:16]}",
             "source_run_id": run_id, "source_run_dir": str(receipts[0].resolve().parent),
             "record_count": len(ordered), "payload_hash": payload_hash, "review_status": "unreviewed",
             "publication_status": "not_publishable_without_human_review"}
    for record in ordered:
        record["import_batch_id"] = batch["import_batch_id"]
    outcome = SQLiteEvidenceStore(database).import_research_bundle(
        batch=batch, records=ordered, documents={}, apply=apply)
    return {"@type": "ResearchImportResult" if apply else "ResearchImportPreview", "apply": apply,
            "batch": batch, "records": ordered, "receipt_count": len(seen),
            "record_kind_counts": dict(sorted(Counter(r["record_kind"] for r in ordered).items())),
            "documents_without_content_verification": sorted(unverified),
            "needs_more_evidence_without_note": sorted(unnoted),
            "documents_without_identity_comparison": sorted(uncompared),
            "claims_with_multiple_decisions": {c: d for c, d in sorted(decided.items()) if len(d) > 1},
            **outcome,
            "canonical_write_allowed": False, "profile_write_allowed": False, "claim_promotion_allowed": False}


def retrieve_run_research(*, database: Path, run_id: str) -> dict:
    from .evidence_store_profile_status import _fetch_records
    if not database.is_file() or not run_id.strip():
        raise ValueError("Existing store and exact run ID required")
    from collections import Counter
    records = _fetch_records(db_path=database, source_run_ids=[run_id])
    return {"@type": "ResearchRunInventory", "source_run_id": run_id, "record_count": len(records),
            "record_kind_counts": dict(Counter(r["record_kind"] for r in records)),
            "records": [{"record_id": r["record_id"], "payload_hash": r["payload_hash"]} for r in records],
            "canonical_write_allowed": False}


def retrieve_source_research(*, database: Path, document_id: str) -> dict:
    import sqlite3
    from contextlib import closing
    from .evidence_store_profile_status import _fetch_records
    if not database.is_file() or not document_id.strip():
        raise ValueError("Existing store and exact document ID required")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT payload_json FROM source_documents WHERE document_id=?", (document_id,)).fetchone()
    records = [r for r in _fetch_records(db_path=database, source_run_ids=[])
               if r["source_document_id"] == document_id]
    return {"@type": "SourceResearchMemoryView", "source_document": json.loads(row[0]) if row else None,
            "associated_sources": [r["payload"] for r in records if r["record_kind"] == "source_research_association"],
            "stored_records": records, "canonical_write_allowed": False, "claim_promotion_allowed": False}


def _claim_version_review(payload: dict) -> tuple[dict, dict] | None:
    """Decision and reviewed claim of a review record that names both; None for older formats."""
    decision = payload.get("decision")
    source = decision.get("source_claim") if isinstance(decision, dict) else None
    if (isinstance(source, dict) and isinstance(decision.get("claim_id"), str)
            and isinstance(decision.get("decision"), str)):
        return decision, source
    return None


def retrieve_unapplied_reviews(*, database: Path) -> dict:
    """The review records that recorded evidence counts but cannot attach to a claim. Read-only."""
    from .evidence_store_profile_status import _fetch_records
    if not database.is_file():
        raise ValueError("Existing database required")
    records = [{key: record[key] for key in (
                    "record_id", "import_batch_id", "source_run_id", "subject_id", "source_document_id",
                    "review_status", "payload")}
               for record in _fetch_records(db_path=database, source_run_ids=[])
               if record["record_kind"] == "historical_review_decision"
               and _claim_version_review(record["payload"]) is None]
    return {"@type": "UnappliedReviewRecords", "record_count": len(records), "records": records,
            "canonical_write_allowed": False, "claim_promotion_allowed": False}


def retrieve_recorded_claims(*, database: Path) -> dict | None:
    """Candidate claims on record, grouped by exact profile ID and field. Read-only.

    No name matching and no reconciliation: differing values stay side by side.
    """
    import sqlite3
    from contextlib import closing
    from .evidence_store_profile_status import _fetch_records
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='evidence_records'").fetchone():
            return None
    records = _fetch_records(db_path=database, source_run_ids=[])
    # A claim ID can recur across runs: each distinct version keeps its own row and its own reviews.
    def version(claim_id: str, claim: dict) -> tuple:
        return (claim_id, *(str(claim.get(key)) for key in ("profile_id", "field", "value", "source_document_id")))

    claims, decisions, skipped, unapplied = {}, {}, 0, 0
    for record in records:
        kind, payload = record["record_kind"], record["payload"]
        if kind == "candidate_evidence_claim":
            claim_id = payload.get("claim_id") or payload.get("@id")
            if isinstance(claim_id, str) and isinstance(payload.get("profile_id"), str) and payload["profile_id"]:
                # Rows merge only when everything shown is equal: a different quote or method stays visible.
                shown = tuple(str(payload.get(key)) for key in
                              ("evidence_span", "confidence", "extraction_method", "review_status", "context"))
                claims[(*version(claim_id, payload), *shown)] = payload
            else:
                skipped += 1
        elif kind == "historical_review_decision":
            review = _claim_version_review(payload)
            if review:
                decision, source = review
                decisions.setdefault(version(decision["claim_id"], source), []).append((source, decision["decision"]))
            else:
                # Older formats name no claim version: counted, never attached or interpreted.
                unapplied += 1
    if not claims and not skipped:
        return None
    grouped: dict[str, dict[str, list]] = {}
    entities: dict[str, dict] = {}
    for key, claim in sorted(claims.items()):
        item = {"claim_id": key[0], "value": claim.get("value"),
                "review_status": str(claim.get("review_status") or "unreviewed"),
                "source_id": claim.get("source_id"), "source_document_id": claim.get("source_document_id"),
                "confidence": claim.get("confidence"), "extraction_method": claim.get("extraction_method"),
                "quote": claim.get("evidence_span")}
        # The note or surrounding text recorded with the claim: it can say why the quote alone is not enough.
        context = claim.get("context")
        if isinstance(context, str) and context.strip() not in ("", str(item["quote"] or "").strip()):
            item["context"] = context.strip()
        # A review that quotes a different passage or method was given on another row.
        found = sorted({value for source, value in decisions.get(key[:5], ()) if all(
            name not in source or str(source[name]) == str(claim.get(name))
            for name in ("evidence_span", "confidence", "extraction_method"))})
        if len(found) == 1:
            item["review_decision"] = found[0]
        elif found:
            # Discordant reviews are shown, not ranked: choosing one is a human act.
            item["review_decisions"] = found
        grouped.setdefault(claim["profile_id"], {}).setdefault(str(claim.get("field")), []).append(item)
        if isinstance(claim.get("provisional_entity"), dict):
            entities[claim["profile_id"]] = claim["provisional_entity"]
    result = {"claim_count": len(claims), "profiles": [
        {"profile_id": profile_id,
         **({"provisional_entity": entities[profile_id]} if profile_id in entities else {}), "fields": [
            {"field": field, "differing_values": len({str(item["value"]) for item in items}) > 1,
             "claims": items} for field, items in sorted(fields.items())]}
        for profile_id, fields in sorted(grouped.items())]}
    if skipped:
        result["skipped_record_count"] = skipped
    if unapplied:
        result["unapplied_review_record_count"] = unapplied
    return result


def retrieve_research(*, database: Path, profile_id: str, profiles_index: Path | None = None,
                      entity_jsonld: Path | None = None) -> dict:
    from .evidence_store_profile_status import _fetch_profile_records
    if not database.is_file() or not profile_id.strip():
        raise ValueError("Existing database and exact profile ID required")
    records = _fetch_profile_records(db_path=database, profile_id=profile_id, limit=0, source_run_ids=[])
    documents, decisions, conflicts = [], [], []
    receipts = []
    updates, relationships, patches, artifacts, associations, claims = [], [], [], [], [], []
    for record in records:
        payload = record["payload"]
        kind = record["record_kind"]
        if kind == "source_document":
            documents.append(payload)
        elif kind == "candidate_claim_review_receipt":
            receipts.append(payload.get("receipt_reference", {}))
        elif kind == "historical_review_decision" and isinstance(payload.get("decision"), dict):
            decision = payload["decision"]
            ref = payload.get("receipt_reference", {})
            decisions.append({"claim_id": decision.get("claim_id"), "profile_id": profile_id,
                "decision": decision.get("decision"), "reviewer": decision.get("reviewer"),
                "reviewed_at": decision.get("reviewed_at"), "note": decision.get("note"),
                "candidate": decision.get("candidate"), "source_id": decision.get("source_id"),
                "source_document_id": decision.get("source_document_id"),
                "evidence_span": decision.get("evidence_span"),
                "receipt_path": ref.get("path"), "receipt_sha256": ref.get("sha256")})
        elif kind == "candidate_claim_reconciliation" and payload.get("status") == "different_values":
            conflicts.append({"profile_id": profile_id, "field": payload.get("field"),
                              "observations": payload.get("observations", []),
                              "source_independence": payload.get("source_independence", "unassessed"),
                              "identity_review_status": payload.get("identity_review_status", "unreviewed")})
        elif kind == "candidate_profile_update":
            updates.append(payload)
        elif kind == "source_research_association":
            associations.append(payload)
        elif kind == "candidate_evidence_claim":
            claims.append(payload)
        elif kind == "candidate_entity_relationship":
            relationships.append(payload)
        elif kind == "profile_patch_artifact":
            patches.append(payload)
        elif kind == "workflow_artifact":
            artifacts.append({k: v for k, v in payload.items() if k != "original_base64"})
    canonical = None
    if profiles_index is not None:
        from caduti_fonti_report.profile_repository import ProfileRepository
        repo = ProfileRepository(profiles_index)
        entries = [e for e in repo.list_entries() if e.profile_id == profile_id]
        if len(entries) > 1:
            raise ValueError("Duplicate canonical profile ID")
        if entries:
            canonical = repo.load_entry_jsonld(entries[0])
    entity = None
    if entity_jsonld is not None:
        from .semantic_bundle import event_identity, place_identity_to_place
        original = _object(entity_jsonld)
        if original.get("@type") == "PlaceResearchIdentity":
            entity = place_identity_to_place(original)
            key = entity["place_id"]
        elif original.get("@type") == "HistoricalEvent":
            key = event_identity(original)
            entity = original
        else:
            raise ValueError("Expected PlaceResearchIdentity or HistoricalEvent")
        if key != profile_id:
            raise ValueError("Entity identifier does not match requested ID")
    return {"@type": "ResearchMemoryView", "schema_version": "1.0", "profile_ids": [profile_id],
            "source_database": str(database.resolve()), "source_mode": "evidence_store",
            "session_count": len(receipts), "documents": documents, "claim_decisions": decisions,
            "conflicts": conflicts, "feedback_outcomes": [], "source_document_lineage": [],
            "evidence_quote_checks": [], "feedback_state": "not_provided",
            "canonical_profile": canonical, "candidate_profile_updates": updates,
            "associated_sources": associations, "candidate_evidence_claims": claims,
            "research_entity": entity,
            "candidate_entity_relationships": relationships, "profile_patch_artifacts": patches,
            "workflow_artifacts": artifacts,
            "stored_records": records, "record_count": len(records), "preview_only": True,
            "canonical_write_allowed": False, "claim_promotion_allowed": False}
