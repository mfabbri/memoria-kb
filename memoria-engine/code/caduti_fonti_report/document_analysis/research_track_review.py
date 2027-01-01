"""Reopen a track that waits for a document review, only on a review recorded after the wait began.

The host can run this but declares nothing: documents come from the checkpoints, decisions and
receipts from the Evidence Store. The track goes back to `open`; only a `stop` assessment closes it.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from . import research_state
from .evidence_store_profile_status import _fetch_records
from .research_import import _claim_version_review
from .research_orchestrator import _CLAIM_RUNNER, _DOCUMENT_ACQUIRE_RUNNER, _LOCAL_DOCUMENT_RUNNER, opens_review_wait

INCREMENT = "track_review"
_VERSION = ("claim_id", "profile_id", "field", "value", "source_document_id")
_SHOWN = ("evidence_span", "confidence", "extraction_method")


def _time(value: object) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else None


def _waiting(ledger: Path, campaign_id: str, track_id: str) -> tuple[datetime | None, list, bool, dict]:
    """Since when the track waits and for which documents, after its last reopening.

    A read document waits for all its claims; a claim proposal only for the claims it named.

    An interrupted cycle leaves no final `outcomes`: the per-action checkpoints count too, and so
    does a document action that no checkpoint records.
    """
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT payload_json,created_at FROM rcp_checkpoints WHERE campaign_id=? "
                          "ORDER BY version", (campaign_id,)).fetchall()
        actions = {row[0]: row[1:] for row in db.execute(
            "SELECT action_id,runner,payload_json,state,created_at FROM rcp_actions WHERE track_id=?",
            (track_id,))}
    since, documents, unnamed, recorded, reopened = None, set(), False, set(), None
    proposed: dict[str, set] = {}
    for payload_json, created_at in rows:
        payload = json.loads(payload_json)
        if payload.get("increment_kind") == INCREMENT and payload.get("track_id") == track_id:
            since, documents, unnamed, reopened = None, set(), False, _time(created_at)
            proposed = {}
        outcomes = [item for item in payload.get("outcomes") or [] if item.get("track_id") == track_id]
        action_id = payload.get("action_id")
        if action_id in actions:
            outcomes.append({"runner": actions[action_id][0], "status": payload.get("attempt_status"),
                             "network": payload.get("increment_kind") == "network_attempt",
                             "result": payload.get("result")})
            recorded.add(action_id)
        recorded.update(item.get("action_id") for item in outcomes)
        for outcome in outcomes:
            if not opens_review_wait(outcome):
                continue
            result = outcome.get("result")
            if outcome.get("runner") == _CLAIM_RUNNER and isinstance(result, dict) and result.get("claims"):
                since = _time(created_at)
                for claim in result["claims"]:
                    proposed.setdefault(claim["source_document_id"], set()).add(claim["claim_id"])
                continue
            document_id = result.get("source_document_id") if isinstance(result, dict) else None
            since = _time(created_at)
            if isinstance(document_id, str) and document_id:
                documents.add(document_id)
            else:
                unnamed = True
    for action_id, (runner, action_payload, state, created_at) in actions.items():
        created = _time(created_at)
        if action_id in recorded or created is None or (reopened and created <= reopened):
            continue
        if runner == _LOCAL_DOCUMENT_RUNNER and state not in {"FAILED", "NO_RESULT", "SKIPPED"}:
            documents.add(str(json.loads(action_payload).get("source_document_id")))
            since = max(since, created) if since else created
        elif runner == _DOCUMENT_ACQUIRE_RUNNER and state == "SUCCEEDED":
            unnamed = True
    return since, sorted(documents), unnamed, proposed


def _reviews(records: list[dict], since: datetime) -> list[tuple]:
    """Decisions given after `since` that a stored receipt of a human review also carries."""
    receipts = {}
    for record in records:
        if record["record_kind"] == "candidate_claim_review_receipt":
            payload = record["payload"]
            receipt = payload.get("receipt") or {}
            if receipt.get("human_review_recorded") is True:
                receipts[(payload.get("receipt_reference") or {}).get("sha256")] = receipt
    found = []
    for record in records:
        if record["record_kind"] != "historical_review_decision":
            continue
        review = _claim_version_review(record["payload"])
        reference = record["payload"].get("receipt_reference") or {}
        receipt = receipts.get(reference.get("sha256"))
        if not review or receipt is None or review[0] not in (receipt.get("decisions") or []):
            continue
        reviewed_at = _time(review[0].get("reviewed_at"))
        if reviewed_at and reviewed_at > since:
            found.append((review[0], review[1], reference["sha256"]))
    return found


def review_track(ledger: Path, evidence_store: Path, campaign_id: str, track_id: str, *,
                 apply: bool = False) -> dict:
    """Preview, or with `apply` reopen the track in one transaction with its checkpoint."""
    base = {"campaign_id": campaign_id, "track_id": track_id, "dispatch_allowed": False,
            "claim_promotion": False, "canonical_write_allowed": False}

    def blocked(reason: str, **extra) -> dict:
        return {**base, "status": "BLOCKED", "blockers": [reason], **extra}

    state = research_state.resume_campaign(ledger, campaign_id)
    checkpoint = state.get("checkpoint")
    if checkpoint and checkpoint["payload"].get("stop_condition"):
        return blocked("campaign_stopped")
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT status FROM rcp_tracks WHERE campaign_id=? AND track_id=?",
                         (campaign_id, track_id)).fetchone()
    if not row:
        return blocked("track_not_in_campaign")
    if row[0] != "awaiting_review":
        return blocked("track_not_awaiting_review", track_status=row[0])
    since, read_ids, unnamed, proposed = _waiting(ledger, campaign_id, track_id)
    document_ids = sorted({*read_ids, *proposed})
    if since is None or unnamed or not document_ids:
        return blocked("no_reviewable_object")

    records = _fetch_records(db_path=Path(evidence_store), source_run_ids=[])
    reviews = _reviews(records, since)
    documents, decisions, receipts = [], [], set()
    for document_id in document_ids:
        # A read document waits for all its claims. A proposed claim is found by its ID wherever the
        # store linked its document.
        wanted = proposed.get(document_id, set())
        claims = [record["payload"] for record in records if record["record_kind"] == "candidate_evidence_claim"
                  and (document_id in read_ids and record["payload"].get("source_document_id") == document_id
                       or (record["payload"].get("claim_id") or record["payload"].get("@id")) in wanted)]
        # A proposed claim that is not in the store cannot have been reviewed.
        missing = wanted - {claim.get("claim_id") or claim.get("@id") for claim in claims}
        for claim in claims:
            claim_id = claim.get("claim_id") or claim.get("@id")
            version = {**claim, "claim_id": claim_id}
            matching = [(decision, digest) for decision, source, digest in reviews
                        if str(decision["claim_id"]) == str(claim_id)
                        and all(str(source.get(key)) == str(version.get(key)) for key in _VERSION[1:])
                        and all(key not in source or str(source[key]) == str(claim.get(key)) for key in _SHOWN)]
            if not matching:
                missing.add(str(claim_id))
            for decision, digest in matching:
                item = {"claim_id": claim_id, "decision": decision["decision"],
                        "reviewed_at": decision["reviewed_at"], "receipt_sha256": digest}
                if item not in decisions:
                    decisions.append(item)
                receipts.add(digest)
        documents.append({"source_document_id": document_id, "claim_count": len(claims),
                          "claims_without_new_review": sorted(missing)})
    summary = {"waiting_since": since.isoformat(), "documents": documents}
    if any(not item["claim_count"] for item in documents):
        return blocked("document_without_claims", **summary)
    if any(item["claims_without_new_review"] for item in documents):
        return blocked("claim_review_missing", **summary)
    if not apply:
        return {**base, "status": "PREVIEW", "writes": False, **summary}
    persisted = research_state.reopen_reviewed_track(
        ledger, campaign_id, track_id,
        {"increment_kind": INCREMENT, "track_id": track_id, **summary, "decisions": decisions,
         "receipt_sha256": sorted(receipts), "claim_promotion": False, "canonical_write_allowed": False},
        expected_version=checkpoint["version"],
    )
    return {**base, "status": "REOPENED", "writes": True, "track_status": "open", **summary,
            "checkpoint_version": persisted["version"]}
