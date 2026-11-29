"""Selected claim-review requests as existing feedback actions, with stable IDs."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from ..candidate_profile_updates import _validated_claim_review_receipt
from .research_feedback_actions import render_research_feedback_actions_markdown

GENERATION_METHOD = "selected_claim_review_feedback_preview"


def build_claim_review_feedback_actions(
    *, receipt_path: Path, claim_ids: list[str], suggested_sources: list[str],
    output_json: Path | None = None, output_md: Path | None = None,
) -> dict[str, Any]:
    receipt_path = receipt_path.resolve(strict=True)
    receipt, receipt_hash = _validated_claim_review_receipt(receipt_path)
    selected = sorted(set(claim_ids))
    sources = sorted(set(suggested_sources))
    if not selected or any(not isinstance(value, str) or not value.strip() for value in selected):
        raise ValueError("Select explicit claim IDs from the receipt.")
    if not sources or any(not isinstance(value, str) or not value.strip() for value in sources):
        raise ValueError("Select explicit suggested source IDs for the research plan.")
    decisions = {row["claim_id"]: row for row in receipt["decisions"]}
    if not set(selected) <= decisions.keys():
        raise ValueError("Selected claim IDs must occur in the verified receipt.")
    receipt_ref = {"path": str(receipt_path), "sha256": receipt_hash}
    documents: dict[str, dict[str, Any]] = {}
    for claim_id in selected:
        decision = decisions[claim_id]
        if decision["decision"] != "needs_more_evidence" or not decision["note"].strip():
            raise ValueError("Selected decisions must request more evidence with a nonempty reviewer note.")
        # The request identity follows the exact human decision, independently
        # of output paths, selection order and suggested sources.
        identity = json.dumps([receipt_hash, claim_id], separators=(",", ":"))
        action_id = "research-feedback-action:" + hashlib.sha256(identity.encode()).hexdigest()
        document_id = decision["source_document_id"]
        document = documents.setdefault(document_id, {
            "@type": "ResearchFeedbackActionDocument", "source_id": decision["source_id"],
            "source_document_id": document_id, "review_status": "unreviewed", "actions": [],
        })
        document["actions"].append({
            "@type": "ResearchFeedbackAction", "@id": action_id, "action_id": action_id,
            "trigger_type": "claim_review_needs_more_evidence", "action_kind": "request_source_specific_search",
            "source_candidate_id": claim_id, "supporting_candidate_ids": [],
            "person_id": decision["profile_id"], "field": "research.search_hint", "value": decision["profile_id"],
            "source_id": decision["source_id"], "source_document_id": document_id,
            "chunk_id": "", "weak_segment_id": "",
            "context": {"quote": decision["evidence_span"] or decision["context"],
                        "confidence": decision["confidence"]},
            "research_gap": {"field": decision["candidate"]["field"], "value": decision["candidate"]["value"],
                             "note": decision["note"]},
            "claim_review": {"receipt": receipt_ref, "decision": decision},
            "suggested_sources": sources,
            "suggested_search_hints": [
                {"field": "research.profile_id", "value": decision["profile_id"]},
                {"field": "research.request", "value": decision["note"]},
            ],
            "priority": "medium", "risk": "high", "reasons": ["human_requested_more_evidence"],
            "warnings": ["requires_human_review_before_search", "claim_profile_identity_unresolved"],
            "generation_method": GENERATION_METHOD, "review_status": "unreviewed",
            "execution_allowed": False, "profile_write_allowed": False, "claim_promotion_allowed": False,
        })
    for document in documents.values():
        document["action_count"] = len(document["actions"])
    result = {
        "@type": "ResearchFeedbackActionSet", "generation_method": GENERATION_METHOD,
        "claim_review_receipt": receipt_ref, "selection": {"claim_ids": selected, "suggested_sources": sources},
        "document_count": len(documents), "action_count": len(selected), "skipped_count": 0,
        "documents": [documents[key] for key in sorted(documents)], "skipped_documents": [],
        "review_status": "unreviewed", "preview_only": True, "execution_allowed": False,
        "online_search_started": False, "profile_write_allowed": False, "claim_promotion_allowed": False,
    }
    if output_json is not None or output_md is not None:
        _, final_hash = _validated_claim_review_receipt(receipt_path)
        if final_hash != receipt_hash:
            raise ValueError("Claim review receipt changed before publishing feedback actions.")
    return publish_feedback_preview(result, output_json, output_md, render_research_feedback_actions_markdown)


def validate_claim_review_feedback_actions(payload: dict[str, Any]) -> None:
    reference = payload.get("claim_review_receipt")
    selection = payload.get("selection")
    if not isinstance(reference, dict) or not isinstance(selection, dict):
        raise ValueError("Claim feedback requires receipt and selection references.")
    path = reference.get("path")
    if not isinstance(path, str) or not Path(path).is_absolute():
        raise ValueError("Claim feedback requires an absolute receipt path.")
    expected = build_claim_review_feedback_actions(
        receipt_path=Path(path), claim_ids=selection.get("claim_ids", []),
        suggested_sources=selection.get("suggested_sources", []),
    )
    if payload != expected:
        raise ValueError("Claim feedback differs from its verified human decisions and explicit selection.")


def publish_feedback_preview(payload, output_json, output_md, render_markdown):
    """Publish immutable artifacts, recover identical retries and partial publications."""
    def reuse(existing):
        comparable = dict(payload)
        if "generated_at" in comparable and isinstance(existing, dict):
            comparable["generated_at"] = existing.get("generated_at")
        if existing != comparable:
            raise ValueError("Feedback output already contains a different preview; choose a new output path.")
        return existing

    json_path = output_json.resolve() if output_json is not None else None
    if json_path is not None and json_path.exists():
        payload = reuse(json.loads(json_path.read_bytes()))
    files = {}
    if output_json is not None:
        files[json_path] = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode()
    if output_md is not None:
        path = output_md.resolve()
        if path in files:
            raise ValueError("JSON and Markdown outputs must be distinct.")
        files[path] = render_markdown(payload).encode("utf-8")
    for path, raw in files.items():
        if path.exists() and path.read_bytes() != raw:
            if path != json_path:
                raise ValueError("Feedback output already contains different bytes.")
            payload = reuse(json.loads(path.read_bytes()))
            files[path] = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode()
    for path, raw in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(raw)
        try:
            try:
                if os.name == "nt":
                    os.rename(temporary, path)  # Windows rename cannot overwrite an existing file.
                else:
                    os.link(temporary, path)
            except FileExistsError:
                if path.read_bytes() != raw:
                    if path != json_path:
                        raise ValueError("A different feedback preview appeared during publication.") from None
                    payload = reuse(json.loads(path.read_bytes()))
        finally:
            temporary.unlink(missing_ok=True)
    return payload
