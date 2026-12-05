"""Explicit candidate proposals from a registered, exactly verified citation."""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict
from pathlib import Path

from ..models import EvidenceClaim
from .bibliographic_acquisition import citation_packet
from .bibliographic_review_decision import _publish, _publish_bytes
from .candidate_evidence_claim_review import (
    _digest,
    _json_bytes,
    _protect_catalog_output,
    _review_only_flags,
    build_candidate_evidence_claim_review,
)

METHOD = "explicit_bibliographic_citation_proposal"


def _candidate_payload(request_path: Path, database: Path) -> tuple[dict, dict]:
    raw = request_path.read_bytes()
    request = json.loads(raw)
    required = {"subject_id", "subject_name", "field", "value", "confidence", "citation_selection"}
    if not isinstance(request, dict) or set(request) - {"normalized_value"} != required:
        raise ValueError("Citation proposal requires subject ID/name, field, value, confidence and selection")
    for key in ("subject_id", "subject_name", "field", "value"):
        value = request[key]
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise ValueError("Citation proposal requires explicit, nonempty " + key)
    normalized = request.get("normalized_value", request["value"])
    if not isinstance(normalized, str) or not normalized.strip():
        raise ValueError("normalized_value must be nonempty text")
    confidence = request["confidence"]
    if (isinstance(confidence, bool) or not isinstance(confidence, (int, float))
            or not math.isfinite(confidence) or not 0 <= confidence <= 1):
        raise ValueError("Proposal confidence must be a finite number in [0, 1]")
    packet = citation_packet(request["citation_selection"], database)
    if packet["passage_count"] != 1:
        raise ValueError("Select exactly one passage for a new candidate proposal")
    passage = packet["passages"][0]
    for key in ("subject_name", "value"):
        if not re.search(r"(?<!\w)" + re.escape(request[key]) + r"(?!\w)", passage["quote"]):
            raise ValueError("The selected quote must contain the exact " + key)
    request_ref = {"path": str(request_path.resolve()), "sha256": _digest(raw)}
    identity = {"subject_id": request["subject_id"], "field": request["field"],
                "value": request["value"], "normalized_value": normalized,
                "packet_sha256": packet["packet_sha256"]}
    claim = EvidenceClaim(
        claim_id="claim:citation:" + _digest(_json_bytes(identity)), subject_id=request["subject_id"],
        field=request["field"], value=request["value"], normalized_value=normalized,
        source_document_id=passage["source_document_id"], source_url=passage["url"],
        quote=passage["quote"], extraction_method=METHOD, confidence=confidence,
    )
    candidate = {**asdict(claim), "@type": "CandidateEvidenceClaim", "@id": claim.claim_id,
                 "profile_id": claim.subject_id, "source_id": passage["source_id"],
                 "evidence_span": claim.quote, "context": claim.quote,
                 "provenance": {"citation_request": request_ref,
                                "citation_packet_sha256": packet["packet_sha256"],
                                "original_sha256": passage["original_sha256"],
                                "locator": passage["locator"], "subject_name": request["subject_name"],
                                "subject_binding_method": "explicit_request",
                                "identity_review_status": "unreviewed", "confidence_method": "explicit_request"}}
    return {"@type": "CandidateEvidenceClaimSet", "claim_count": 1,
            "bibliographic_claim_request": request_ref, "bibliographic_citation_packet": packet,
            "candidate_evidence_claims": [candidate], "review_status": "unreviewed",
            "network_used": False, **_review_only_flags()}, request


def verify_citation_candidates(payload: dict, database: Path) -> dict:
    """Regenerate the candidate and citation from the hash-bound proposal before review."""
    reference = payload.get("bibliographic_claim_request")
    if not isinstance(reference, dict) or not isinstance(reference.get("path"), str):
        raise ValueError("Citation candidates require the original proposal reference")
    path = Path(reference["path"])
    if not path.is_absolute():
        raise ValueError("Citation proposal path must be absolute")
    if _digest(path.read_bytes()) != reference.get("sha256"):
        raise ValueError("Citation proposal changed since candidate preparation")
    expected, _request = _candidate_payload(path, database)
    if payload != expected:
        raise ValueError("Citation candidates differ from their verified proposal")
    return expected["bibliographic_citation_packet"]


def _publish_identical(payload: dict, path: Path) -> None:
    try:
        _publish(payload, path)
    except FileExistsError:
        if json.loads(path.read_bytes()) != payload:
            raise ValueError("Citation output contains a different artifact") from None


def prepare_citation_claim(*, request_json: Path, source_documents_db: Path, output_dir: Path) -> dict:
    """Prepare one new candidate and the ordinary review preview with exact provenance."""
    payload, request = _candidate_payload(request_json, source_documents_db)
    original_reference = payload["bibliographic_claim_request"]
    raw_request = request_json.read_bytes()
    if _digest(raw_request) != original_reference["sha256"]:
        raise ValueError("Citation proposal changed during preparation")
    output_dir = output_dir.resolve()
    _protect_catalog_output(output_dir, {"path": str(source_documents_db.resolve())})
    if output_dir.exists():
        allowed = {"citation-request.json", "candidate_evidence_claims.json", "citation-selection.json", "review"}
        if not output_dir.is_dir() or any(path.name not in allowed for path in output_dir.iterdir()):
            raise ValueError("Citation output must be new or belong to an identical preparation")
    output_dir.mkdir(parents=True, exist_ok=True)
    request_path = output_dir / "citation-request.json"
    try:
        _publish_bytes(raw_request, request_path)
    except FileExistsError:
        if request_path.read_bytes() != raw_request:
            raise ValueError("Citation output contains a different proposal") from None
    stored_reference = {**original_reference, "path": str(request_path)}
    payload["bibliographic_claim_request"] = stored_reference
    payload["candidate_evidence_claims"][0]["provenance"]["citation_request"] = stored_reference
    claims_path = output_dir / "candidate_evidence_claims.json"
    selection_path = output_dir / "citation-selection.json"
    _publish_identical(payload, claims_path)
    _publish_identical(request["citation_selection"], selection_path)
    claim_id = payload["candidate_evidence_claims"][0]["claim_id"]
    review = build_candidate_evidence_claim_review(
        claims_json=claims_path, source_documents_db=source_documents_db, output_dir=output_dir / "review",
        citation_claim_id=claim_id, citation_selection=selection_path,
    )
    return {"type": "BibliographicCitationClaimPreparation", "claim_id": claim_id,
            "subject_id": request["subject_id"], "claim_count": 1,
            "candidate_claims_path": str(claims_path),
            "request_path": str(request_path), "proposal_input": original_reference,
            "review_manifest_path": str(output_dir / "review" / "candidate_claim_review_manifest.json"),
            "citation_packet_sha256": payload["bibliographic_citation_packet"]["packet_sha256"],
            "source_document_id": payload["candidate_evidence_claims"][0]["source_document_id"],
            "source_document_existence_verified": review["source_document_existence_verified"],
            "identity_review_status": "unreviewed", "review_status": "unreviewed",
            "network_used": False, **_review_only_flags()}
