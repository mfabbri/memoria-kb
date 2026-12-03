"""Offline, hash-bound handoff for a single bibliographic publication review."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from .bibliographic_institutional_evidence import publication_source_packet

_BINDING = ("source_id", "source_record_id", "edition_id", "holding_id", "asset_id",
            "title", "url", "local_path", "expected_sha256", "catalog_snapshot_path",
            "catalog_snapshot_sha256", "rights_basis_url", "download_permission")


def _digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def review_handoff(manifest: dict) -> dict:
    """Recompute the source packet and prepare questions and an exact asset request."""
    packet = publication_source_packet(manifest)
    if "packet_path" in manifest:
        saved = json.loads(Path(manifest["packet_path"]).read_text(encoding="utf-8"))
        if saved != packet:
            raise ValueError("Saved publication packet differs from current sources")
    if packet.get("packet_sha256") != _digest({k: v for k, v in packet.items() if k != "packet_sha256"}):
        raise ValueError("Publication packet digest mismatch")
    draft = json.loads(Path(manifest["draft_path"]).read_text(encoding="utf-8"))
    for key, packet_key in (("source_id", "source_id"), ("source_record_id", "source_record_id"),
                            ("edition_id", "edition_id"), ("holding_id", "holding_id"),
                            ("asset_id", "asset_id"), ("expected_sha256", "original_sha256"),
                            ("catalog_snapshot_sha256", "catalog_snapshot_sha256")):
        if draft.get(key) != packet.get(packet_key):
            raise ValueError(f"Draft/packet binding mismatch: {key}")
    if draft.get("approved") is not False:
        raise ValueError("Handoff requires an unapproved acquisition draft")
    questions = [
        {"field": "title_relation", "status": packet["title_relation"],
         "question": "Quale titolo appartiene all'edizione e come si spiega la variante della pagina?",
         "requires_human_review": packet["title_review_required"]},
        {"field": "editorial_credits", "status": packet["institutional_credits_status"],
         "question": "Quali sono i crediti editoriali completi attestati da una fonte indipendente?",
         "requires_human_review": True},
        {"field": "publication_extent", "status": packet["extent_status"],
         "question": "Quale fonte indipendente attesta l'estensione della pubblicazione?",
         "requires_human_review": True},
        {"field": "asset_link", "status": "current_page_link_unverified",
         "question": "Il link PDF corrente coincide con quello dello snapshot precedente?",
         "requires_human_review": True},
    ]
    request = {key: draft[key] for key in _BINDING}
    request.update({"packet_sha256": packet["packet_sha256"],
                    "source_document_id": None, "review_status": "unreviewed",
                    "claim_eligible": False, "approved": False,
                    "approval_id": "pending-specific-approval",
                    "authorized_scope": "register_unreviewed_source_document",
                    "unresolved_items_acknowledged": False,
                    "reviewer_id": None, "decision_at": None,
                    "questions": questions})
    core = {"type": "BibliographicReviewHandoff", "packet_sha256": packet["packet_sha256"],
            "source_id": packet["source_id"], "asset_id": packet["asset_id"],
            "original_sha256": packet["original_sha256"],
            "publication_scope_status": "undetermined",
            "qualified_complete_monograph_count": 0,
            "review_questions": questions, "acquisition_request": request,
            "source_document_id": None, "review_status": "unreviewed", "confidence": "unknown",
            "claim_eligible": False, "network_used": False}
    if "z3950_comparison_manifest" in manifest:
        from .bibliographic_z3950_compare import compare_z3950_istoreco

        comparison_manifest = manifest["z3950_comparison_manifest"]
        if not isinstance(comparison_manifest, dict) or comparison_manifest.get("publication_manifest") != {
                key: value for key, value in manifest.items() if key != "z3950_comparison_manifest"}:
            raise ValueError("SBN comparison must bind to the same publication manifest")
        comparison = compare_z3950_istoreco(comparison_manifest)
        if comparison["publication_packet_sha256"] != packet["packet_sha256"]:
            raise ValueError("SBN comparison publication packet mismatch")
        core["independent_edition_records"] = {
            "source_id": comparison["source_id"], "query": comparison["query"],
            "inspection_sha256": comparison["inspection_sha256"],
            "records_compared": comparison["records_compared"],
            "records_unread": comparison["records_unread"],
            "records": comparison["records"],
            "edition_identity_status": "unresolved",
        }
    if "independent_record_manifest" in manifest:
        from .bibliographic_independent_edition import inspect_independent_edition_record

        core["supplied_independent_record"] = inspect_independent_edition_record(
            manifest["independent_record_manifest"]
        )
    core["handoff_sha256"] = _digest(core)
    return core


def review_preflight(input_data: dict) -> dict:
    """Check a human-filled request against the current evidence, without applying it."""
    if "decision_receipt_path" in input_data:
        from .bibliographic_review_decision import preflight_bibliographic_decision

        if set(input_data) != {"decision_receipt_path"}:
            raise ValueError("Receipt preflight requires only decision_receipt_path")
        return preflight_bibliographic_decision(Path(input_data["decision_receipt_path"]))
    handoff = review_handoff(input_data["manifest"])
    request = input_data["approval"]
    template = handoff["acquisition_request"]
    for key in _BINDING + ("packet_sha256", "authorized_scope"):
        if request.get(key) != template[key]:
            raise ValueError(f"Acquisition request binding mismatch: {key}")
    reasons = []
    if request.get("approved") is not True:
        reasons.append("specific_approval_missing")
    if request.get("approval_id") in (None, "", "pending-specific-approval", "pending-historian-approval"):
        reasons.append("approval_id_missing")
    if not isinstance(request.get("reviewer_id"), str) or not request["reviewer_id"].strip():
        reasons.append("reviewer_missing")
    if request.get("unresolved_items_acknowledged") is not True:
        reasons.append("unresolved_items_not_acknowledged")
    for field in ("decision_at", "expires_at"):
        try:
            value = datetime.fromisoformat(request[field].replace("Z", "+00:00"))
            if value.tzinfo is None or (field == "expires_at" and value <= datetime.now(UTC)):
                raise ValueError
        except (KeyError, AttributeError, ValueError):
            reasons.append(f"{field}_invalid")
    return {"type": "BibliographicAcquisitionPreflight", "status": "ready_for_preview" if not reasons else "blocked",
            "reasons": reasons, "packet_sha256": handoff["packet_sha256"],
            "asset_id": template["asset_id"], "original_sha256": template["expected_sha256"],
            "publication_scope_status": "undetermined", "qualified_complete_monograph_count": 0,
            "source_document_id": None, "review_status": "unreviewed", "claim_eligible": False,
            "network_used": False, "applied": False}
