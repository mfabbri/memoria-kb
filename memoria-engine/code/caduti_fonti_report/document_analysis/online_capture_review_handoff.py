"""Prepare a review-ready claim queue from one registered online capture."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .candidate_evidence_claim_review import build_candidate_evidence_claim_review
from .candidate_evidence_claims import build_source_report_candidate_claims
from .claim_evidence_quote_verification import verify_claim_evidence_quotes
from .document_transcription_review import load_reviewed_manual_transcription
from .online_capture_binding import load_online_image_capture, load_online_text_capture
from .source_document_catalog import resolve_source_documents
from .text_extraction import extract_document_text


def _reference(path: Path) -> dict[str, str]:
    path = path.resolve(strict=True)
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def load_review_handoff(path: Path) -> tuple[Path, dict[str, str]]:
    """Validate a completed handoff before allowing interactive review."""
    from .candidate_evidence_claim_review import _checked_reference, _load_review_preview

    reference = _reference(path)
    payload = json.loads(path.read_bytes())
    if (not isinstance(payload, dict) or payload.get("@type") != "OnlineCaptureReviewHandoff"
            or payload.get("schema_version") != "1.0" or payload.get("review_status") != "unreviewed"):
        raise ValueError("Expected a completed OnlineCaptureReviewHandoff v1.0.")
    for flag in ("human_review_recorded", "claim_review_recorded", "claim_promotion_allowed", "canonical_write_allowed"):
        if payload.get(flag) is not False:
            raise ValueError(f"Invalid handoff flag: {flag}.")
    required = ("source_report", "candidate_claims", "candidate_claims_manifest", "review_manifest")
    for key in required:
        _checked_reference(payload.get(key), key)
    for key in ("processed_text", "quote_verification", "transcription_receipt"):
        if key in payload:
            _checked_reference(payload[key], key)
    if ("processed_text" in payload) != ("quote_verification" in payload):
        raise ValueError("Incomplete handoff quote diagnostics.")
    manifest_path = Path(payload["review_manifest"]["path"])
    manifest, _, queue = _load_review_preview(manifest_path)
    if (manifest["claims_input"] != payload["candidate_claims"]
            or manifest["source_documents_catalog"] != payload.get("source_documents_catalog")
            or len(queue["items"]) != payload.get("claim_count") or not queue["items"]
            or any(item["profile_id"] != payload.get("profile_id")
                   or item["source_document_id"] != payload.get("source_document_id") for item in queue["items"])
            or manifest.get("quote_verification") != payload.get("quote_verification")):
        raise ValueError("Handoff differs from its review queue.")
    comparison = manifest.get("document_comparison")
    if payload.get("transcription_review_attested") is not bool(comparison):
        raise ValueError("Invalid handoff transcription binding.")
    if comparison:
        if any(payload.get(key) != comparison.get(other) for key, other in (
            ("comparison_claim_id", "claim_id"), ("transcription_document_id", "transcription_document_id"),
            ("transcription_receipt", "transcription_receipt"),
        )):
            raise ValueError("Handoff differs from its document comparison.")
    elif any(key in payload for key in ("comparison_claim_id", "transcription_document_id", "transcription_receipt")):
        raise ValueError("Unexpected handoff comparison.")
    claims_manifest = json.loads(Path(payload["candidate_claims_manifest"]["path"]).read_bytes())
    if claims_manifest.get("source_report") != payload["source_report"]:
        raise ValueError("Handoff source report differs from claim provenance.")
    if _reference(path) != reference:
        raise ValueError("Handoff changed during validation.")
    return manifest_path, reference


def _require_registered_capture(database_path: Path, capture: Any) -> dict[str, Any]:
    catalog = resolve_source_documents(database_path, {capture.document_id})
    uri = database_path.resolve().as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            row = connection.execute(
                "SELECT payload_json FROM source_documents WHERE document_id=?", (capture.document_id,)
            ).fetchone()
    except sqlite3.Error as exc:
        raise ValueError("Could not read the captured SourceDocument payload.") from exc
    if not row or json.loads(row[0]) != asdict(capture):
        raise ValueError("Catalog SourceDocument differs from selected online capture.")
    return catalog


def build_online_capture_review_handoff(
    *, source_report: Path, profile_id: str, document_id: str,
    source_documents_db: Path, output_dir: Path, quote_check: bool = False,
    comparison_claim_id: str | None = None, transcription_receipt: Path | None = None,
    transcription_document_id: str | None = None,
) -> dict[str, Any]:
    """Compose existing claim, text and review components without deciding claims."""
    comparison = (comparison_claim_id, transcription_receipt, transcription_document_id)
    if any(value is not None for value in comparison) and not all(value is not None for value in comparison):
        raise ValueError("Comparison requires claim ID, transcription receipt and image ID together.")
    if comparison_claim_id is not None and (not comparison_claim_id.strip() or not transcription_document_id.strip()):
        raise ValueError("Comparison claim and image IDs must be non-empty.")
    compare = all(value is not None for value in comparison)
    parent = load_online_text_capture(
        source_report=source_report, profile_id=profile_id, document_id=document_id,
    )
    catalog = _require_registered_capture(source_documents_db, parent)
    if compare:
        verified_parent, image = load_online_image_capture(
            source_report=source_report, profile_id=profile_id, image_id=transcription_document_id,
        )
        if verified_parent != parent:
            raise ValueError("Comparison image does not belong to selected text capture.")
        _require_registered_capture(source_documents_db, image)
        reviewed = load_reviewed_manual_transcription(
            receipt_path=transcription_receipt, document_id=transcription_document_id,
        )
        if reviewed["parent_source_document_id"] != document_id:
            raise ValueError("Reviewed transcription parent differs from selected text capture.")
    output_dir = output_dir.resolve()
    if output_dir.exists():
        raise ValueError("Review handoff output directory must be new.")
    database = source_documents_db.resolve()
    reserved = (database, Path(str(database) + "-wal"), Path(str(database) + "-shm"))
    if any(path == output_dir or path in output_dir.parents for path in reserved):
        raise ValueError("Review handoff output must not replace the catalog or its SQLite sidecars.")

    claims_dir = output_dir / "claims"
    claims_manifest = build_source_report_candidate_claims(
        report_json=source_report, profile_id=profile_id, output_dir=claims_dir,
        source_document_ids=[document_id],
    )
    if claims_manifest["claim_count"] < 1:
        raise ValueError("Selected online detail has no candidate claims to review.")
    if claims_manifest["source_report"]["sha256"] != parent.metadata["source_report_sha256"]:
        raise ValueError("Source report changed after catalog binding.")
    claims_path = claims_dir / "candidate_evidence_claims.json"
    text_reference = None
    quote_reference = None
    quote_statuses = None
    if quote_check or compare:
        text_dir = output_dir / "processed-text"
        text_set = extract_document_text(
            metadata_dir=Path(parent.metadata["capture_sidecar_path"]).parent,
            output_dir=text_dir, raw_root_dir=source_report.resolve().parent,
            metadata_paths=[Path(parent.metadata["capture_sidecar_path"])],
        )
        if (text_set["document_count"] != 1 or text_set["extracted_count"] != 1
                or text_set["documents"][0]["source_document_id"] != document_id
                or text_set["documents"][0]["claim_eligible"] is not True):
            raise ValueError("Selected online capture did not produce one eligible processed text.")
        text_reference = _reference(Path(text_set["documents"][0]["text_path"]))
        quote_dir = output_dir / "quote-check"
        verification = verify_claim_evidence_quotes(
            claims_json=claims_path, processed_text_paths=[Path(text_reference["path"])], output_dir=quote_dir,
        )
        quote_statuses = verification["status_counts"]
        quote_reference = _reference(quote_dir / "quote-verification.json")
    review_dir = output_dir / "review"
    review = build_candidate_evidence_claim_review(
        claims_json=claims_path, source_documents_db=source_documents_db, output_dir=review_dir,
        quote_verification_path=Path(quote_reference["path"]) if quote_reference else None,
        claim_ids=[comparison_claim_id] if comparison_claim_id else None,
        comparison_claim_id=comparison_claim_id, transcription_receipt=transcription_receipt,
        transcription_document_id=transcription_document_id,
    )
    if load_online_text_capture(
        source_report=source_report, profile_id=profile_id, document_id=document_id,
    ) != parent:
        raise ValueError("Selected online capture changed during review handoff.")
    if _require_registered_capture(source_documents_db, parent) != catalog:
        raise ValueError("SourceDocument catalog changed during review handoff.")
    if review["source_documents_catalog"] != catalog:
        raise ValueError("Review queue catalog binding differs from registered capture.")
    report_reference = _reference(source_report)
    if report_reference["sha256"] != parent.metadata["source_report_sha256"]:
        raise ValueError("Source report changed during review handoff.")
    if compare:
        _, current_image = load_online_image_capture(
            source_report=source_report, profile_id=profile_id, image_id=transcription_document_id,
        )
        if current_image != image:
            raise ValueError("Selected comparison image changed during review handoff.")
        if _require_registered_capture(source_documents_db, image)["sha256"] != catalog["sha256"]:
            raise ValueError("Comparison image catalog changed during review handoff.")
        receipt_reference = _reference(transcription_receipt)
        if review["document_comparison"]["transcription_receipt"] != receipt_reference:
            raise ValueError("Transcription receipt changed during review handoff.")
    payload = {
        "@type": "OnlineCaptureReviewHandoff", "schema_version": "1.0",
        "profile_id": profile_id, "source_document_id": document_id,
        "source_report": report_reference, "source_documents_catalog": catalog,
        "candidate_claims": _reference(claims_path),
        "candidate_claims_manifest": _reference(claims_dir / "candidate_evidence_claims_manifest.json"),
        "review_manifest": _reference(review_dir / "candidate_claim_review_manifest.json"),
        "claim_count": review["counts"]["claims"],
        "review_status": "unreviewed", "human_review_recorded": False,
        "claim_review_recorded": False, "transcription_review_attested": compare,
        "claim_promotion_allowed": False, "canonical_write_allowed": False,
        **({"processed_text": text_reference, "quote_verification": quote_reference,
            "quote_status_counts": quote_statuses} if quote_reference else {}),
        **({"comparison_claim_id": comparison_claim_id,
            "transcription_document_id": transcription_document_id,
            "transcription_receipt": receipt_reference} if compare else {}),
    }
    handoff_path = output_dir / "review-handoff.json"
    handoff_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload
