"""Prepare a deterministic, review-only queue from explicit person claim candidates."""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import textwrap
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from .source_document_catalog import resolve_source_documents

DECISIONS = ("accept_candidate", "reject_candidate", "needs_more_evidence")


def _build_review_queue(*, claims_json: Path, source_documents_db: Path,
                        quote_verification_path: Path | None = None,
                        claim_ids: list[str] | None = None,
                        comparison_claim_id: str | None = None,
                        transcription_receipt: Path | None = None,
                        transcription_document_id: str | None = None,
                        citation_claim_id: str | None = None,
                        citation_selection: Path | None = None,
                        reconciliation_json: Path | None = None,
                        catalog_may_have_grown: bool = False) -> dict[str, Any]:
    raw = claims_json.read_bytes()
    payload = json.loads(raw)
    if not isinstance(payload, dict) or payload.get("@type") != "CandidateEvidenceClaimSet":
        raise ValueError("Expected a CandidateEvidenceClaimSet object.")
    claims = payload.get("candidate_evidence_claims")
    if not isinstance(claims, list):
        raise ValueError("CandidateEvidenceClaimSet requires a candidate_evidence_claims list.")
    citation_origin = None
    if ("bibliographic_claim_request" in payload or "bibliographic_citation_packet" in payload
            or any(isinstance(claim, dict) and claim.get("extraction_method") == "explicit_bibliographic_citation_proposal"
                   for claim in claims)):
        from .bibliographic_citation_claims import verify_citation_candidates

        citation_origin = verify_citation_candidates(payload, source_documents_db)
    input_ref = {"path": str(claims_json.resolve()), "sha256": _digest(raw)}
    items = []
    seen: set[str] = set()
    for claim in claims:
        if not isinstance(claim, dict) or claim.get("@type") != "CandidateEvidenceClaim":
            raise ValueError("Every claim must be a CandidateEvidenceClaim object.")
        claim_id = _required_text(claim, "@id", fallback="claim_id")
        if claim_id in seen:
            raise ValueError(f"Duplicate claim ID: {claim_id}")
        seen.add(claim_id)
        profile_id = _required_text(claim, "profile_id", fallback="person_candidate_id")
        for key in ("source_id", "source_document_id", "field", "value", "extraction_method"):
            _required_text(claim, key)
        if claim.get("review_status") != "unreviewed":
            raise ValueError(f"Claim {claim_id} must have review_status=unreviewed.")
        confidence = claim.get("confidence")
        if isinstance(confidence, bool) or not isinstance(confidence, (float, int)) or not 0 <= confidence <= 1 or not math.isfinite(confidence):
            raise ValueError(f"Claim {claim_id} requires a numeric confidence in [0, 1].")
        evidence = _optional_text(claim, "evidence_span")
        context = _optional_text(claim, "context")
        if not evidence and not context:
            raise ValueError(f"Claim {claim_id} requires evidence_span or context.")
        item_digest = _digest(_json_bytes(claim))
        items.append({
            "@type": "CandidateEvidenceClaimReviewItem",
            "item_id": f"claim-review:{item_digest}",
            "claim_id": claim_id,
            "profile_id": profile_id,
            "person_candidate_id": _optional_text(claim, "person_candidate_id"),
            "source_id": claim["source_id"],
            "source_document_id": claim["source_document_id"],
            "source_document_title": "",
            "source_document_url": "",
            "candidate": {"field": claim["field"], "value": claim["value"],
                          "normalized_value": _optional_text(claim, "normalized_value")},
            "question": f"Accettare come candidato {claim['field']} = {claim['value']} per {profile_id}?",
            "evidence_span": evidence,
            "context": context,
            "confidence": confidence,
            "extraction_method": claim["extraction_method"],
            "allowed_decisions": list(DECISIONS),
            "review_status": "unreviewed",
            "source_claim": claim,
        })
    document_ids = {item["source_document_id"] for item in items}
    if citation_origin is not None:
        for item in items:
            item["bibliographic_citation"] = citation_origin
    catalog_reference = resolve_source_documents(source_documents_db, document_ids, include_metadata=True)
    if catalog_reference["resolved_document_ids"] != sorted(document_ids):
        raise ValueError("Claim SourceDocument IDs must match catalog IDs exactly.")
    catalog_documents = {document["document_id"]: document for document in catalog_reference.get("documents", [])}
    catalog_manifest_reference = {key: value for key, value in catalog_reference.items() if key != "documents"}
    for item in items:
        document = catalog_documents.get(item["source_document_id"], {})
        item["source_document_title"] = str(document.get("title") or "")
        item["source_document_url"] = str(document.get("url") or "")
    quote_reference = None
    if quote_verification_path is not None:
        quote_reference, quote_statuses = _load_quote_verification(
            quote_verification_path, claims_json=claims_json, claims_input=input_ref, claims=items,
        )
        for item in items:
            item["evidence_quote_status"] = quote_statuses[item["claim_id"]]
    selection = {}
    if claim_ids is not None:
        if not claim_ids or len(set(claim_ids)) != len(claim_ids) or not set(claim_ids) <= seen:
            raise ValueError("Select distinct claim IDs present in the claims input.")
        selection["selected_claim_ids"] = sorted(claim_ids)
        items = [item for item in items if item["claim_id"] in claim_ids]
    comparison_args = (comparison_claim_id, transcription_receipt, transcription_document_id)
    if any(value is not None for value in comparison_args):
        if not all(comparison_args):
            raise ValueError("Comparison requires claim ID, transcription receipt and image document ID together.")
        target = next((item for item in items if item["claim_id"] == comparison_claim_id), None)
        if target is None or target.get("evidence_quote_status") != "exact_match":
            raise ValueError("Comparison requires a selected claim with an exact quote verification.")
        from .document_transcription_review import load_reviewed_manual_transcription

        target["document_comparison"] = load_reviewed_manual_transcription(
            receipt_path=transcription_receipt, document_id=transcription_document_id,
        )
        selection["document_comparison"] = {
            "claim_id": comparison_claim_id, "transcription_document_id": transcription_document_id,
            "transcription_receipt": target["document_comparison"]["receipt"],
        }
    if citation_claim_id is not None or citation_selection is not None:
        if not citation_claim_id or citation_selection is None:
            raise ValueError("Citation comparison requires claim ID and selection together.")
        target = next((item for item in items if item["claim_id"] == citation_claim_id), None)
        if target is None:
            raise ValueError("Citation comparison requires a selected claim.")
        from .bibliographic_acquisition import citation_packet

        citation_bytes = citation_selection.read_bytes()
        target["bibliographic_citation"] = citation_packet(json.loads(citation_bytes), source_documents_db)
        selection["bibliographic_citation"] = {
            "claim_id": citation_claim_id,
            "selection": {"path": str(citation_selection.resolve()), "sha256": _digest(citation_bytes)},
            "packet_sha256": target["bibliographic_citation"]["packet_sha256"],
        }
    if reconciliation_json is not None:
        from .candidate_claim_reconciliation import load_claim_reconciliation

        reconciliation, reference = load_claim_reconciliation(
            reconciliation_json, source_documents_db, catalog_may_have_grown=catalog_may_have_grown)
        for item in items:
            matches = [group for group in reconciliation["groups"]
                       if any(row["item"]["claim_id"] == item["claim_id"]
                              and input_ref in row["input_references"] for row in group["observations"])]
            if len(matches) != 1:
                raise ValueError("Every selected claim must belong to the exact reconciliation input")
            item["candidate_reconciliation"] = {**matches[0], "preview": reference}
        selection["candidate_reconciliation"] = reference
    return {
        "@type": "CandidateEvidenceClaimReviewQueue",
        "claims_input": input_ref,
        "review_status": "unreviewed",
        "source_documents_catalog": catalog_manifest_reference,
        "source_document_existence_verified": True,
        **({"quote_verification": quote_reference} if quote_reference else {}),
        "items": items,
        **selection,
        **_review_only_flags(),
    }


def build_candidate_evidence_claim_review(
    *, claims_json: Path, source_documents_db: Path, output_dir: Path,
    quote_verification_path: Path | None = None,
    claim_ids: list[str] | None = None, comparison_claim_id: str | None = None,
    transcription_receipt: Path | None = None, transcription_document_id: str | None = None,
    citation_claim_id: str | None = None, citation_selection: Path | None = None,
    reconciliation_json: Path | None = None,
) -> dict[str, Any]:
    queue = _build_review_queue(claims_json=claims_json, source_documents_db=source_documents_db,
                                quote_verification_path=quote_verification_path, claim_ids=claim_ids,
                                comparison_claim_id=comparison_claim_id, transcription_receipt=transcription_receipt,
                                transcription_document_id=transcription_document_id,
                                citation_claim_id=citation_claim_id, citation_selection=citation_selection,
                                reconciliation_json=reconciliation_json)
    input_ref, items = queue["claims_input"], queue["items"]
    queue_bytes = _json_bytes(queue)
    markdown = _render_markdown(queue).encode("utf-8")
    output_dir = output_dir.resolve()
    queue_path = output_dir / "candidate_claim_review_queue.json"
    markdown_path = output_dir / "candidate_claim_review_queue.md"
    manifest = {
        "@type": "CandidateEvidenceClaimReviewManifest",
        "schema_version": "1.5" if reconciliation_json is not None else (
            "1.4" if claim_ids is not None or comparison_claim_id or citation_claim_id else (
                "1.3" if quote_verification_path is not None else "1.2")),
        "claims_input": input_ref,
        "artifacts": {
            "review_queue": {"path": str(queue_path), "sha256": _digest(queue_bytes)},
            "review_markdown": {"path": str(markdown_path), "sha256": _digest(markdown)},
        },
        "counts": {"claims": len(items), "profiles": len({item["profile_id"] for item in items}),
                   "source_documents": len({item["source_document_id"] for item in items})},
        "review_status": "unreviewed",
        "source_document_existence_verified": True,
        "source_documents_catalog": queue["source_documents_catalog"],
        "warnings": ["catalog_membership_does_not_validate_claim_content",
                     "claim_acceptance_does_not_resolve_person_identity"],
        **_review_only_flags(),
    }
    if quote_verification_path is not None:
        manifest["quote_verification"] = queue["quote_verification"]
        manifest["quote_status_counts"] = dict(sorted(Counter(item["evidence_quote_status"] for item in items).items()))
    for key in ("selected_claim_ids", "document_comparison", "bibliographic_citation", "candidate_reconciliation"):
        if key in queue:
            manifest[key] = queue[key]
    files = {queue_path.name: queue_bytes, markdown_path.name: markdown,
             "candidate_claim_review_manifest.json": _json_bytes(manifest)}
    _protect_catalog_output(output_dir, queue["source_documents_catalog"])
    if output_dir.exists():
        if not output_dir.is_dir():
            raise ValueError("Review output must be a directory.")
        entries = list(output_dir.iterdir())
        if entries and (set(path.name for path in entries) != set(files)
                        or any(not (output_dir / name).is_file() or (output_dir / name).read_bytes() != data
                               for name, data in files.items())):
            raise ValueError("Review output must be new, empty, or an identical prior preview.")
        if entries:
            return manifest
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (output_dir / name).write_bytes(data)
    return manifest


def run_candidate_evidence_claim_review_wizard(
    *, manifest_json: Path, input_fn=None, output_fn=print, now_fn=None, handoff_json: Path | None = None,
) -> dict[str, Any] | None:
    handoff_reference = None
    if handoff_json is not None:
        from .online_capture_review_handoff import load_review_handoff

        manifest_json, handoff_reference = load_review_handoff(handoff_json)
    manifest, manifest_hash, queue = _load_review_preview(manifest_json)
    items = queue["items"]
    if not items:
        raise ValueError("The review queue contains no claims.")
    ask = input_fn or input
    output_fn(f"Claim da revisionare: {len(items)}; manifest SHA-256: {manifest_hash}")
    output_fn("SourceDocument: presenza verificata nel catalogo; contenuti e identita restano da revisionare.")
    output_fn("Accettare un candidato non crea fatti verificati e non risolve l'identita della persona.")
    reviewer = ask("Identificativo reviewer ([q] annulla): ").strip()
    if reviewer.lower() == "q":
        return None
    if not reviewer:
        raise ValueError("An explicit reviewer is required.")
    decisions = []
    choices = {"a": "accept_candidate", "r": "reject_candidate", "e": "needs_more_evidence"}
    for index, item in enumerate(items, start=1):
        for line in _claim_card(item, index, len(items)):
            output_fn(line)
        while True:
            for line in _decision_lines(item):
                output_fn(line)
            answer = ask("Scelta: [a] candidato / [r] respingi / [e] altra evidenza / [q] annulla: ").strip().lower()
            if answer == "q":
                return None
            if answer in choices:
                break
            output_fn("Scelta non valida; usa a, r, e o q.")
        timestamp = now_fn() if now_fn else datetime.now().astimezone()
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("The review clock must provide a timezone-aware datetime.")
        if choices[answer] == "needs_more_evidence":
            while True:
                note = ask("Quale evidenza manca? Nota obbligatoria ([q] annulla): ").strip()
                if note.lower() == "q":
                    return None
                if note:
                    break
                output_fn("Per richiedere altra evidenza, specifica quale informazione o fonte manca.")
        else:
            note = ask("Nota (opzionale, [q] annulla): ").strip()
            if note.lower() == "q":
                return None
        decisions.append({**item, "decision": choices[answer], "reviewer": reviewer,
                          "reviewed_at": timestamp.isoformat(), "note": note})
    counts = dict(sorted(Counter(item["decision"] for item in decisions).items()))
    output_fn("\nRiepilogo: " + ", ".join(f"{key}={value}" for key, value in counts.items()))
    if ask("Confermare e scrivere la receipt review-only? [s/N]: ").strip().lower() not in {"s", "si", "y", "yes"}:
        return None
    if handoff_json is not None:
        if load_review_handoff(handoff_json) != (manifest_json, handoff_reference):
            raise ValueError("Handoff changed while collecting decisions.")
    _, final_hash, final_queue = _load_review_preview(manifest_json)
    if final_hash != manifest_hash or final_queue != queue:
        raise ValueError("Review inputs changed while collecting decisions; no receipt can be recorded.")
    return {
        "@type": "CandidateEvidenceClaimReviewReceipt",
        **({"review_handoff": handoff_reference} if handoff_reference else {}),
        "preview_manifest": {"path": str(manifest_json.resolve()), "sha256": manifest_hash},
        "claims_input": manifest["claims_input"],
        "source_documents_catalog": manifest["source_documents_catalog"],
        "preview_artifacts": manifest["artifacts"],
        "decisions_source": {"method": "interactive_cli_wizard", "sha256": _digest(_json_bytes({"decisions": decisions}))},
        "review_status": "complete", "review_complete": True,
        "decision_count": len(decisions), "decision_counts": counts, "decisions": decisions,
        **_review_only_flags(), "decisions_recorded": True, "human_review_recorded": True,
        "reviewer_identity_authenticated": False, "person_identity_resolved": False,
        "source_document_existence_verified": True,
        "warnings": ["candidate_decisions_do_not_create_verified_facts_or_resolve_person_identity",
                     "reviewer_identity_not_authenticated", "catalog_membership_does_not_validate_claim_content"],
    }


def _load_review_preview(manifest_json: Path, *, catalog_may_have_grown: bool = False
                         ) -> tuple[dict[str, Any], str, dict[str, Any]]:
    raw = manifest_json.read_bytes()
    manifest = json.loads(raw)
    if (not isinstance(manifest, dict)
            or manifest.get("@type") != "CandidateEvidenceClaimReviewManifest"
            or manifest.get("schema_version") not in {"1.1", "1.2", "1.3", "1.4", "1.5"}):
        raise ValueError("Expected a catalog-bound CandidateEvidenceClaimReviewManifest v1.1 to v1.5.")
    for key, value in {**_review_only_flags(), "source_document_existence_verified": True}.items():
        if manifest.get(key) is not value:
            raise ValueError(f"Review manifest has an invalid {key} flag.")
    if manifest.get("review_status") != "unreviewed":
        raise ValueError("Review manifest must be unreviewed.")
    claims_path, _ = _checked_reference(manifest.get("claims_input"), "claims input")
    catalog = manifest.get("source_documents_catalog")
    if not isinstance(catalog, dict) or not isinstance(catalog.get("path"), str) or not Path(catalog["path"]).is_absolute():
        raise ValueError("Review manifest requires an absolute SourceDocument catalog reference.")
    quote_verification_path = None
    if manifest["schema_version"] == "1.3" or (manifest["schema_version"] in {"1.4", "1.5"} and "quote_verification" in manifest):
        quote_ref = manifest.get("quote_verification")
        quote_verification_path, _ = _checked_reference(quote_ref, "quote verification")
    elif manifest.get("quote_verification") is not None:
        raise ValueError("Legacy review manifests cannot add quote-verification references.")
    comparison = manifest.get("document_comparison")
    citation = manifest.get("bibliographic_citation")
    selection = manifest.get("selected_claim_ids")
    comparison_path = None
    if manifest["schema_version"] not in {"1.4", "1.5"} and (comparison is not None or selection is not None or citation is not None):
        raise ValueError("Document comparison and claim selection require manifest v1.4.")
    if comparison is not None:
        if not isinstance(comparison, dict):
            raise ValueError("Expected an explicit document comparison binding.")
        comparison_path, _ = _checked_reference(comparison.get("transcription_receipt"), "transcription receipt")
    citation_path = None
    if citation is not None:
        if not isinstance(citation, dict):
            raise ValueError("Expected an explicit bibliographic citation binding.")
        citation_path, _ = _checked_reference(citation.get("selection"), "citation selection")
    if selection is not None and (not isinstance(selection, list) or any(not isinstance(x, str) for x in selection)):
        raise ValueError("Expected explicit selected claim IDs.")
    reconciliation = manifest.get("candidate_reconciliation")
    if (manifest["schema_version"] == "1.5") != (reconciliation is not None):
        raise ValueError("Candidate reconciliation requires manifest v1.5 with its preview reference")
    reconciliation_path = None
    if reconciliation is not None:
        reconciliation_path, _ = _checked_reference(reconciliation, "candidate reconciliation")
    expected_queue = _build_review_queue(
        claims_json=claims_path, source_documents_db=Path(catalog["path"]),
        quote_verification_path=quote_verification_path, claim_ids=selection,
        comparison_claim_id=comparison.get("claim_id") if comparison is not None else None,
        transcription_receipt=comparison_path,
        transcription_document_id=comparison.get("transcription_document_id") if comparison is not None else None,
        citation_claim_id=citation.get("claim_id") if citation is not None else None,
        citation_selection=citation_path,
        reconciliation_json=reconciliation_path,
        catalog_may_have_grown=catalog_may_have_grown,
    )
    for key in ("selected_claim_ids", "document_comparison", "bibliographic_citation", "candidate_reconciliation"):
        if manifest.get(key) != expected_queue.get(key):
            raise ValueError("Claim selection or comparison differs from the review queue.")
    if manifest["schema_version"] == "1.1":
        for item in expected_queue["items"]:
            item.pop("source_document_title", None)
            item.pop("source_document_url", None)
        if catalog_may_have_grown:  # some older wizards wrote these two fields empty
            recorded = json.loads(Path(manifest["artifacts"]["review_queue"]["path"]).read_bytes())["items"]
            for item, old in zip(expected_queue["items"], recorded):
                item.update({k: "" for k in ("source_document_title", "source_document_url") if old.get(k) == ""})
    # Recording a finished receipt: a live store has new hashes after any write. The same catalog
    # must still hold the same documents, and the queue rebuilt from it must be unchanged.
    current = expected_queue["source_documents_catalog"]
    if catalog_may_have_grown and all(catalog.get(k) == current.get(k) for k in ("path", "resolved_document_ids")):
        expected_queue["source_documents_catalog"] = catalog
    if catalog != expected_queue["source_documents_catalog"]:
        raise ValueError("SourceDocument catalog changed or referenced IDs differ from the preview.")
    if quote_verification_path is not None and manifest.get("quote_verification") != expected_queue.get("quote_verification"):
        raise ValueError("Quote-verification reference does not match the review queue.")
    if quote_verification_path is not None:
        expected_quote_counts = dict(sorted(Counter(item["evidence_quote_status"] for item in expected_queue["items"]).items()))
        if manifest.get("quote_status_counts") != expected_quote_counts:
            raise ValueError("Quote-verification status counts do not match the review queue.")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or set(artifacts) != {"review_queue", "review_markdown"}:
        raise ValueError("Review manifest requires the exact queue and Markdown artifact references.")
    _, queue_raw = _checked_reference(artifacts["review_queue"], "review queue")
    _, markdown_raw = _checked_reference(artifacts["review_markdown"], "review Markdown")
    queue = json.loads(queue_raw)
    if queue != expected_queue or queue_raw != _json_bytes(expected_queue):
        raise ValueError("Review queue items do not match the original candidate claims.")
    if markdown_raw != _render_markdown(expected_queue).encode("utf-8"):
        raise ValueError("Review Markdown does not match the original candidate claims.")
    if manifest["claims_input"] != expected_queue["claims_input"]:
        raise ValueError("Review manifest refers to a different claims input.")
    items = queue["items"]
    counts = {"claims": len(items), "profiles": len({item["profile_id"] for item in items}),
              "source_documents": len({item["source_document_id"] for item in items})}
    if manifest.get("counts") != counts:
        raise ValueError("Review manifest counts do not match the queue.")
    return manifest, _digest(raw), queue


def _checked_reference(reference: Any, label: str) -> tuple[Path, bytes]:
    if not isinstance(reference, dict) or not isinstance(reference.get("path"), str) or not reference["path"]:
        raise ValueError(f"Missing {label} path.")
    path = Path(reference["path"])
    if not path.is_absolute():
        raise ValueError(f"The {label} path must be absolute.")
    raw = path.read_bytes()
    if reference.get("sha256") != _digest(raw):
        raise ValueError(f"SHA-256 mismatch for {label}.")
    return path, raw


def _review_only_flags() -> dict[str, bool]:
    return {"preview_only": True, "decisions_recorded": False, "human_review_recorded": False,
            "claim_promotion_allowed": False, "canonical_write_allowed": False, "profile_write_allowed": False}


def _protect_catalog_output(output_dir: Path, catalog: dict[str, Any]) -> None:
    database = Path(catalog["path"]).resolve()
    reserved = (database, Path(str(database) + "-wal"), Path(str(database) + "-shm"))
    if any(path == output_dir or path in output_dir.parents for path in reserved):
        raise ValueError("Review output must not replace a catalog or its SQLite sidecars.")


def _load_quote_verification(
    path: Path, *, claims_json: Path, claims_input: dict[str, str], claims: list[dict[str, Any]],
) -> tuple[dict[str, str], dict[str, str]]:
    path = path.resolve(strict=True)
    raw = path.read_bytes()
    report = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(report, dict) or report.get("@type") != "CandidateEvidenceQuoteVerification":
        raise ValueError("Expected a CandidateEvidenceQuoteVerification artifact.")
    if report.get("schema_version") != "1.0" or report.get("preview_only") is not True:
        raise ValueError("Quote verification must be a preview-only v1.0 artifact.")
    claims_reference = report.get("claims_input")
    if (not isinstance(claims_reference, dict) or not isinstance(claims_reference.get("path"), str)
            or Path(claims_reference["path"]).resolve() != claims_json.resolve()
            or claims_reference.get("sha256") != claims_input["sha256"]):
        raise ValueError("Quote verification must bind to the exact claims input path and SHA-256.")
    text_inputs = report.get("processed_text_inputs")
    if not isinstance(text_inputs, list) or not text_inputs:
        raise ValueError("Quote verification requires hash-bound ProcessedDocumentText inputs.")
    processed_documents: dict[str, tuple[str, str]] = {}
    for reference in text_inputs:
        text_path, text_raw = _checked_reference(reference, "ProcessedDocumentText")
        processed_text = json.loads(text_raw.decode("utf-8-sig"))
        source_document_id = processed_text.get("source_document_id") if isinstance(processed_text, dict) else None
        source_id = processed_text.get("source_id") if isinstance(processed_text, dict) else None
        body = processed_text.get("text") if isinstance(processed_text, dict) else None
        actual_text_sha256 = _digest(body.encode("utf-8")) if isinstance(body, str) else None
        if (not isinstance(processed_text, dict) or processed_text.get("@type") != "ProcessedDocumentText"
                or not isinstance(source_document_id, str) or not source_document_id
                or not isinstance(source_id, str) or not source_id
                or not isinstance(body, str)
                or source_document_id in processed_documents
                or reference.get("source_document_id") != source_document_id
                or reference.get("text_sha256") != actual_text_sha256
                or processed_text.get("text_sha256") not in (None, actual_text_sha256)):
            raise ValueError(f"Invalid ProcessedDocumentText binding: {text_path}")
        processed_documents[source_document_id] = (source_id, body)
    rows = report.get("claims")
    if (not isinstance(rows, list) or isinstance(report.get("claim_count"), bool)
            or not isinstance(report.get("claim_count"), int) or report.get("claim_count") != len(rows)):
        raise ValueError("Quote verification claim count does not match its rows.")
    expected_ids = {item["claim_id"] for item in claims}
    statuses: dict[str, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Quote verification contains an invalid claim row.")
        claim_id, status = row.get("claim_id"), row.get("status")
        if not isinstance(claim_id, str) or not claim_id or claim_id not in expected_ids or claim_id in statuses:
            raise ValueError("Quote verification claim IDs must match the review queue without duplicates.")
        if not isinstance(status, str) or status not in {
            "exact_match", "not_exact", "missing_document_text", "source_id_mismatch", "empty_evidence_span",
        }:
            raise ValueError(f"Unsupported quote verification status for {claim_id}.")
        matching_claim = next(item for item in claims if item["claim_id"] == claim_id)
        source_document_id = matching_claim["source_document_id"]
        if row.get("source_document_id") != source_document_id or row.get("source_id") != matching_claim["source_id"]:
            raise ValueError(f"Quote verification SourceDocument differs for {claim_id}.")
        source_document = processed_documents.get(source_document_id)
        span = matching_claim["source_claim"].get("evidence_span")
        if source_document is None:
            expected_status = "missing_document_text"
        elif matching_claim["source_id"] != source_document[0]:
            expected_status = "source_id_mismatch"
        elif not isinstance(span, str) or not span:
            expected_status = "empty_evidence_span"
        else:
            expected_status = "exact_match" if span in source_document[1] else "not_exact"
        if (row.get("evidence_span") != (span if isinstance(span, str) else "")
                or status != expected_status):
            raise ValueError(f"Quote verification status is inconsistent with hash-bound evidence for {claim_id}.")
        statuses[claim_id] = expected_status
    if set(statuses) != expected_ids:
        raise ValueError("Quote verification must cover every claim in the review queue.")
    counts = dict(sorted(Counter(statuses.values()).items()))
    if report.get("status_counts") != counts:
        raise ValueError("Quote verification status counts do not match its claim rows.")
    return {"path": str(path), "sha256": _digest(raw)}, statuses


def _required_text(payload: dict[str, Any], key: str, *, fallback: str = "") -> str:
    value = _optional_text(payload, key)
    if not value and fallback:
        value = _optional_text(payload, fallback)
    if not value:
        raise ValueError(f"Candidate claim requires non-empty text: {key}.")
    return value


def _optional_text(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key, "")
    if not isinstance(value, str):
        raise ValueError(f"Candidate claim {key} must be text.")
    return value.strip()


def _claim_subject(item: dict[str, Any]) -> str:
    entity = item["source_claim"].get("provisional_entity")
    name = entity.get("name") if isinstance(entity, dict) else None
    return f"{name} (nome come scritto nella fonte)" if name else item["profile_id"]


def _wrapped(text: str, indent: str = "  ") -> list[str]:
    width = max(60, min(shutil.get_terminal_size((100, 24)).columns, 100))
    return textwrap.wrap(text, width=width, initial_indent=indent, subsequent_indent=indent,
                         break_long_words=False, break_on_hyphens=False)


def _context_parts(context: str) -> tuple[str, str, str]:
    """Split a composed context into warnings, surrounding text and host note; other contexts stay whole."""
    warnings, found, rest = context.partition(" Testo circostante: ")
    if not found:
        return "", context, ""
    around, _, note = rest.partition(" Nota dell'host, non verificata: ")
    return warnings, around, note


def _claim_card(item: dict[str, Any], index: int, total: int) -> list[str]:
    evidence = item["evidence_span"] or item["context"]
    warnings, around, note = _context_parts(item["context"])
    lines = ["", "=" * 60, f"[{index}/{total}] CLAIM CANDIDATO", "=" * 60,
             "", "DATO PROPOSTO",
             *_wrapped(f"Chi:  {_claim_subject(item)}"),
             *_wrapped(f"Cosa: {_explain_field(item['candidate']['field'])} = {item['candidate']['value']}"),
             "", "FRASE CHE LO SOSTIENE", *_wrapped("Evidenza: " + evidence)]
    if item.get("evidence_quote_status"):
        lines += _wrapped(f"Verifica esatta della citazione: {item['evidence_quote_status']} "
                          "(diagnostica; nessuna correzione automatica)")
    if around and around != item["evidence_span"]:
        marked = " ".join(around.split())
        quote = " ".join(evidence.split())
        marked = marked.replace(quote, f">>> {quote} <<<", 1)
        lines += ["", "NEL SUO CONTESTO", *_wrapped(marked)]
    if warnings:
        lines += ["", "AVVERTENZE"]
        for sentence in re.split(r"(?<=[.!?]) (?=[A-ZÀ-Ý])", warnings):
            lines += _wrapped(sentence)
    if note:
        lines += ["", "NOTA DELL'HOST (non verificata, non fa parte della frase)", *_wrapped(note)]
    # Paths and URLs stay on one line, so they can be copied.
    lines += ["", "DOCUMENTO"]
    if item.get("source_document_title"):
        lines.append(f"  Titolo: {item['source_document_title']}")
    lines.append(f"  Fonte: {item['source_id']}")
    if item.get("source_document_url"):
        lines.append(f"  URL della scheda: {item['source_document_url']}")
    source_claim = item["source_claim"]
    provenance = source_claim.get("provenance") if isinstance(source_claim.get("provenance"), dict) else {}
    for key in ("source_url", "raw_file", "weak_segment_id", "chunk_id"):
        reference = source_claim.get(key) or provenance.get(key)
        if reference:
            lines.append(f"  {key}: {reference}")
    extra = [*_comparison_lines(item), *_reconciliation_lines(item)]
    if "bibliographic_citation" in item:
        extra += [f"Citazione bibliografica {passage['source_document_id']} {passage['locator']}: {passage['quote']}"
                  for passage in item["bibliographic_citation"]["passages"]]
    if extra:
        lines += ["", "CONFRONTI E CITAZIONI", *(f"  {line}" for line in extra)]
    lines += ["", "RIFERIMENTI TECNICI",
              f"  Claim: {item['claim_id']}",
              f"  Profilo a cui il report propone di collegare il dato: {item['profile_id']}",
              f"  SourceDocument: {item['source_document_id']}",
              f"  Estrazione: {item['extraction_method']}",
              f"  Confidenza tecnica: {item['confidence']} (non è una valutazione storica)"]
    person_candidate_id = item.get("person_candidate_id")
    if person_candidate_id and person_candidate_id != item["profile_id"]:
        lines += [f"  Record persona indicato dal claim: {person_candidate_id}",
                  *_wrapped("ATTENZIONE: il claim indica un record persona diverso dal profilo. Il report "
                            "propone il collegamento, ma il catalogo non verifica l'identita.")]
    return lines


def _decision_lines(item: dict[str, Any]) -> list[str]:
    return ["", "-" * 60, "DA DECIDERE",
            *_wrapped("La frase sostiene questo dato? L'identità della persona non si decide qui."),
            *_wrapped(f"{_claim_subject(item)}: {_explain_field(item['candidate']['field'])} = "
                      f"{item['candidate']['value']}"),
            "",
            "  [a] candidato       registra il dato sul profilo, solo come candidato",
            "  [r] respingi        lo esclude dal profilo",
            "  [e] altra evidenza  lo lascia in sospeso; chiede che cosa manca",
            "  [q] annulla         esce senza registrare nessuna decisione",
            "  Nessuna scelta crea un fatto canonico."]


def _explain_field(field: str) -> str:
    explanations = {
        "archive.series": "serie archivistica: sezione/serie del catalogo in cui è descritta la scheda",
        "archive.recognition_commission": "commissione che ha riconosciuto la qualifica",
        "partisan.recognition_status": "qualifica partigiana riconosciuta",
        "formation.name": "formazione partigiana indicata nella scheda",
        "birth.municipality": "comune di nascita",
        "birth.province": "provincia di nascita",
        "person.full_name": "nominativo riportato nella scheda",
        "person.given_name": "nome riportato nella scheda",
        "person.family_name": "cognome riportato nella scheda",
    }
    return explanations.get(field, field.replace("_", " "))



def _reconciliation_lines(item: dict[str, Any]) -> list[str]:
    comparison = item.get("candidate_reconciliation")
    if comparison is None:
        return []
    lines = [f"Confronto candidati per {comparison['profile_id']} e campo {comparison['field']}",
             f"Esito lessicale {comparison['status']}", "Indipendenza delle fonti da verificare."]
    for row in comparison["observations"]:
        peer = row["item"]
        provenance = peer["source_claim"].get("provenance")
        if isinstance(provenance, dict) and isinstance(provenance.get("locator"), str):
            lines.append(f"Locator {peer['claim_id']}: {provenance['locator']}")
        for reading in row.get("transcription_comparisons", []):
            lines += [f"Trascrizione {reading['image_id']} per {peer['claim_id']}",
                      f"Documento padre {reading['source_document_id']}; profilo {reading['capture_profile_id']}",
                      f"Report {reading['source_report']['path']}; SHA-256 {reading['source_report']['sha256']}",
                      "Identità da verificare.",
                      f"Ambito {reading['scope']}; copertura {reading['coverage']}",
                      "Lettura: " + reading["text"],
                      f"Receipt {reading['receipt']['path']}; SHA-256 {reading['receipt']['sha256']}",
                      "La trascrizione non costituisce una fonte indipendente."]
        if peer["claim_id"] == item["claim_id"]:
            continue
        lines += [f"Altro claim {peer['claim_id']} con valore {peer['candidate']['value']}",
                  f"Fonte {peer['source_id']} e documento {peer['source_document_id']}",
                  f"Metodo {peer['extraction_method']} e confidence {peer['confidence']}",
                  "Evidenza " + (peer["evidence_span"] or peer["context"])]
        if peer.get("person_candidate_id") and peer["person_candidate_id"] != peer["profile_id"]:
            lines.append("Record persona proposto nel claim " + peer["person_candidate_id"])
        if "evidence_quote_status" in peer:
            lines.append("Diagnostica citazione " + peer["evidence_quote_status"])
        for passage in peer.get("bibliographic_citation", {}).get("passages", []):
            lines.append(f"Locator bibliografico {passage['locator']}")
    return lines


def _json_bytes(payload: dict[str, Any]) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _render_markdown(queue: dict[str, Any]) -> str:
    lines = ["# Review dei claim persona candidati", "", f"Input SHA-256: `{queue['claims_input']['sha256']}`", "",
             f"Catalogo SHA-256 (DB + eventuale WAL): `{queue['source_documents_catalog']['sha256']}`", "",
             "Stato: unreviewed. Nessuna decisione o modifica canonica registrata.", ""]
    for index, item in enumerate(queue["items"], start=1):
        lines.extend([f"## {index}. {item['question']}", "", f"- Claim: `{item['claim_id']}`",
                      f"- Fonte: `{item['source_id']}`; SourceDocument: `{item['source_document_id']}`",
                      f"- Metodo: `{item['extraction_method']}`; confidence: `{item['confidence']}`", "",
                      item["evidence_span"] or item["context"], ""])
        if item.get("evidence_quote_status"):
            lines.insert(-1, f"- Quote verification: `{item['evidence_quote_status']}` (diagnostic only)")
        if item["context"] and item["context"] != item["evidence_span"]:
            lines.extend(["Contesto: " + item["context"], ""])
        lines.extend(_comparison_lines(item))
        lines.extend(_reconciliation_lines(item))
        if "bibliographic_citation" in item:
            packet = item["bibliographic_citation"]
            lines.extend([f"Citazione bibliografica selezionata: `{packet['packet_sha256']}`", ""])
            for passage in packet["passages"]:
                lines.extend([f"- `{passage['source_document_id']}` {passage['locator']}: {passage['quote']}", ""])
    return "\n".join(lines) + "\n"


def _comparison_lines(item: dict[str, Any]) -> list[str]:
    comparison = item.get("document_comparison")
    if comparison is None:
        return []
    return [
        "Confronto documentale selezionato per questo claim",
        f"Citazione del claim ({item['source_document_id']}): {item['evidence_span']}",
        f"Fonte della trascrizione: {comparison['source_id']}",
        f"Immagine: {comparison['source_document_id']}; parent: {comparison['parent_source_document_id']}",
        f"File immagine: {comparison['image']['path']}",
        f"Porzione trascritta: {comparison['scope']}; copertura: {comparison['coverage']}",
        f"Lettura confermata: {comparison['text']}",
        f"Stato: {comparison['review_status']}; claim_eligible=false; metodo: {comparison['transcription_method']}",
        f"Receipt trascrizione: {comparison['receipt']['path']}; SHA-256: {comparison['receipt']['sha256']}",
        "Il collegamento di confronto è una selezione esplicita. Identità e indipendenza delle fonti richiedono review.",
    ]
