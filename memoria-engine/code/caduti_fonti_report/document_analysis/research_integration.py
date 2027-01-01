"""Read-only scientific context and exact source-resource integration helpers."""
from __future__ import annotations

import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import yaml

from . import research_state
from .research_orchestrator import CapabilityResolver, _digest


def outcome_reference_tokens(value: object) -> set[str]:
    tokens: set[str] = set()
    prefixes = {
        "action_id": "action", "source_document_id": "source-document", "document_id": "source-document",
        "candidate_id": "candidate", "record_id": "record", "source_record_id": "record", "identifier": "record",
        "resource_id": "resource", "url": "url",
    }

    def visit(item: object) -> None:
        if isinstance(item, dict):
            for key, child in item.items():
                prefix = prefixes.get(key)
                if prefix and isinstance(child, str) and child.strip():
                    tokens.add(prefix + ":" + child.strip())
                if key in {"resource_ref", "evidence_ref"} and isinstance(child, str) and child.strip():
                    tokens.add(child.strip())
                visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)

    visit(value)
    return tokens


def outcome_status(outcome: dict) -> str:
    """A replayed action counts as what it actually returned."""
    status = str(outcome.get("status", ""))
    if status == "ALREADY_TERMINAL" and outcome.get("action_state"):
        status = str(outcome["action_state"])
    return status.upper()


def _earlier_outcomes(ledger: Path, campaign_id: str, version: int) -> list[dict]:
    """What each action of the previous checkpoints returned: state and references, never the text."""
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT payload_json FROM rcp_checkpoints WHERE campaign_id=? AND version<? "
                          "ORDER BY version", (campaign_id, version)).fetchall()
    found: dict[tuple, set[str]] = {}
    for (payload_json,) in rows:
        for outcome in json.loads(payload_json).get("outcomes") or []:
            if not isinstance(outcome, dict) or not isinstance(outcome.get("track_id"), str):
                continue
            key = (outcome["track_id"], outcome.get("action_id"), outcome.get("runner"), outcome_status(outcome))
            found.setdefault(key, set()).update(outcome_reference_tokens(outcome))
    return [{"track_id": track_id, "action_id": action_id, "runner": runner, "status": status,
             "refs": sorted(refs)} for (track_id, action_id, runner, status), refs in found.items()]


def build_context_page(ledger: Path, campaign_id: str, *, offset: int = 0, limit: int = 20) -> dict[str, Any]:
    """Build a model-independent, paginated context bound to the latest state digest."""
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Invalid context pagination")
    state = research_state.resume_campaign(ledger, campaign_id)
    audit = research_state.audit(ledger, state["mandate_id"])
    if audit.get("status") not in {"GO", "READY_OFFLINE"} or not audit.get("mandates"):
        return {"status": "BLOCKED", "blockers": ["research_state_audit_failed"],
                "execution_allowed": False}
    mandate = audit["mandates"][0]
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        tracks = db.execute(
            "SELECT track_id,question,gaps_json,priority,status,scope_json FROM rcp_tracks "
            "WHERE campaign_id=? ORDER BY priority DESC,track_id", (campaign_id,),
        ).fetchall()
        actions = db.execute(
            "SELECT a.action_id,a.track_id,a.capability,a.runner,a.payload_sha256,a.max_cost,a.state,a.reason "
            "FROM rcp_actions a JOIN rcp_tracks t ON t.track_id=a.track_id "
            "WHERE t.campaign_id=? ORDER BY t.priority DESC,a.created_at,a.action_id", (campaign_id,),
        ).fetchall()
    track_items = []
    for row in tracks:
        scope = json.loads(row[5]) if isinstance(row[5], str) else {}
        track_items.append({"kind": "track", "track_id": row[0], "question": row[1],
                            "gaps": json.loads(row[2]), "priority": row[3], "status": row[4],
                            "rationale": scope.get("host_rationale"),
                            "evidence_refs": scope.get("evidence_refs", [])})
    action_items = [{"kind": "action", "action_id": row[0], "track_id": row[1], "capability": row[2], "runner": row[3],
                     "payload_sha256": row[4], "max_cost": row[5], "status": row[6], "reason": row[7]}
                    for row in actions]
    checkpoint = state.get("checkpoint")
    context_state = {"campaign_id": campaign_id, "mandate_id": state["mandate_id"],
                     "mandate_revision": mandate["revision"], "budget_used": mandate["budget_used"],
                     "budget_remaining": mandate["budget_remaining"], "campaign_status": state["status"],
                     "scientific_outcome": state["scientific_outcome"],
                     "checkpoint_sha256": checkpoint["digest"] if checkpoint else None,
                     "pending_reconciliation": state["pending_reconciliation"],
                     "tracks": track_items, "actions": action_items}
    checkpoint_payload = checkpoint.get("payload", {}) if isinstance(checkpoint, dict) else {}
    prior_outcomes = checkpoint_payload.get("outcomes", []) if isinstance(checkpoint_payload, dict) else []
    context_state["previous_increment"] = {
        "checkpoint_version": checkpoint.get("version") if isinstance(checkpoint, dict) else None,
        "outcomes": prior_outcomes,
        "budget_remaining": checkpoint_payload.get("budget_remaining") if isinstance(checkpoint_payload, dict) else None,
        "next_action": checkpoint_payload.get("next_action") if isinstance(checkpoint_payload, dict) else None,
        "suspension_condition": checkpoint_payload.get("suspension_condition")
        if isinstance(checkpoint_payload, dict) else None,
    }
    earlier = _earlier_outcomes(ledger, campaign_id, checkpoint["version"]) if checkpoint else []
    if earlier:
        context_state["earlier_outcomes"] = earlier
    state_digest = _digest(context_state)
    combined = [*track_items, *action_items]
    page = combined[offset:offset + limit]
    return {"status": "READY", "context_schema_version": 1, "context_sha256": state_digest,
            "campaign_id": campaign_id, "mandate_id": state["mandate_id"],
            "mandate_revision": mandate["revision"], "checkpoint_sha256": context_state["checkpoint_sha256"],
            "offset": offset, "limit": limit, "total_items": len(combined),
            "next_offset": offset + len(page) if offset + len(page) < len(combined) else None,
            "items": page, "previous_increment": context_state["previous_increment"],
            "earlier_outcomes": earlier,
            "pending_reconciliation": context_state["pending_reconciliation"],
            "execution_allowed": False, "claim_promotion": False}


def validate_context_proposal(ledger: Path, campaign_id: str, proposal: dict[str, Any], *,
                              evidence_store: Path | None = None) -> dict[str, Any]:
    """Reject proposals based on stale context; approval and dispatch remain separate."""
    if not isinstance(proposal, dict):
        return {"status": "BLOCKED", "blockers": ["proposal_must_be_object"], "execution_allowed": False}
    current = build_context_page(ledger, campaign_id, offset=0, limit=100)
    if current.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": current.get("blockers", ["context_unavailable"]),
                "execution_allowed": False}
    if proposal.get("base_context_sha256") != current["context_sha256"]:
        return {"status": "STALE", "blockers": ["context_digest_changed"], "execution_allowed": False}
    proposed_actions = proposal.get("actions", [])
    if not isinstance(proposed_actions, list) or any(not isinstance(item, dict) for item in proposed_actions):
        return {"status": "BLOCKED", "blockers": ["proposal_actions_invalid"], "execution_allowed": False}
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        known_tracks = {row[0] for row in db.execute(
            "SELECT track_id FROM rcp_tracks WHERE campaign_id=?", (campaign_id,))}
        mandate_id = db.execute("SELECT mandate_id FROM rcp_campaigns WHERE campaign_id=?", (campaign_id,)).fetchone()[0]
        mandate_json = db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id=?", (mandate_id,)).fetchone()[0]
        config_row = db.execute("SELECT payload FROM campaign_mandates WHERE campaign_id=?", (campaign_id,)).fetchone()
    if any(item.get("track_id") not in known_tracks for item in proposed_actions):
        return {"status": "STALE", "blockers": ["proposal_track_missing"], "execution_allowed": False}
    scope = json.loads(mandate_json).get("scope", {})
    try:
        campaign_config = json.loads(config_row[0]) if config_row and isinstance(config_row[0], str) else {}
    except (TypeError, ValueError, json.JSONDecodeError):
        campaign_config = {}
    resolver = CapabilityResolver(Path(__file__).resolve().parents[4] / "memoria-sources/registry/camalanca_fonti.yaml")
    validated = []
    seen = set()
    for action in proposed_actions:
        key = _digest({name: action.get(name) for name in ("track_id", "capability", "runner", "payload")})
        if key in seen:
            continue
        seen.add(key)
        reason = action.get("reason")
        gain = action.get("expected_gain", 0.0)
        priority = action.get("priority", 0)
        malformed = (not all(isinstance(action.get(name), str) and action.get(name).strip()
                             for name in ("track_id", "capability", "runner"))
                     or not isinstance(action.get("payload"), dict)
                     or not isinstance(reason, str) or not reason.strip()
                     or type(priority) is not int
                     or type(gain) not in {int, float} or not math.isfinite(gain) or not 0 <= gain <= 1)
        if malformed:
            validated.append({"track_id": action.get("track_id"), "status": "BLOCKED",
                              "blockers": ["structured_proposal_invalid"], "max_cost": 0,
                              "priority": priority if type(priority) is int else 0,
                              "expected_gain": gain if type(gain) in {int, float} and math.isfinite(gain) else 0,
                              "rationale": reason if isinstance(reason, str) else "",
                              "dedup_key": key})
            continue
        resolution = resolver.resolve(
            action, scope,
            runtime_verified=CapabilityResolver._runtime_available(str(action.get("runner", ""))),
            campaign_config=campaign_config,
            evidence_store=evidence_store,
        )
        validated.append({"track_id": action.get("track_id"), "status": resolution["status"],
                          "blockers": resolution.get("blockers", []),
                          "max_cost": resolution.get("max_cost", 0), "dedup_key": key,
                          "index_reference": resolution.get("index_reference"),
                          "index_fingerprint": resolution.get("index_fingerprint"),
                          "priority": priority, "expected_gain": gain, "rationale": reason,
                          "hypothesis": action.get("hypothesis") if isinstance(action.get("hypothesis"), str) else None})
    return {"status": "VALIDATED_FOR_REVIEW", "context_sha256": current["context_sha256"],
            "action_count": len(validated), "actions": validated,
            "execution_allowed": False, "claim_promotion": False}


def resolve_registered_resource(source_registry: Path, source_id: str, url: str) -> dict[str, Any]:
    """Check only registry-declared exact URLs, prefixes, and bibliographic endpoints."""
    try:
        value = yaml.safe_load(Path(source_registry).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {"status": "BLOCKED", "reason": "source_registry_unavailable", "network_started": False}
    if not isinstance(source_id, str) or not isinstance(url, str):
        return {"status": "BLOCKED", "reason": "invalid_resource_binding", "network_started": False}
    sources = value.get("sources", []) if isinstance(value, dict) else []
    source = next((item for item in sources if isinstance(item, dict) and item.get("id") == source_id), None)
    if source is None:
        return {"status": "BLOCKED", "reason": "source_not_registered", "network_started": False}
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        return {"status": "BLOCKED", "reason": "unsafe_or_non_https_url", "network_started": False}
    rules = []
    consultation = source.get("public_consultation", {})
    if isinstance(consultation, dict):
        rules.extend(("exact", item) for item in consultation.get("exact_urls", []) if isinstance(item, str))
        rules.extend(("prefix", item) for item in consultation.get("url_prefixes", []) if isinstance(item, str))
    caps = source.get("bibliographic_capabilities", {})
    if isinstance(caps, dict):
        rules.extend(("endpoint", item) for key, item in caps.items()
                     if key.endswith("endpoint") and isinstance(item, str))
    for kind, rule in rules:
        registered = urlparse(rule)
        if kind == "exact" and url == rule:
            return {"status": "AUTHORIZED_RESOURCE", "source_id": source_id,
                    "rule": kind, "registered_url": rule, "network_started": False}
        if kind == "prefix" and parsed.netloc == registered.netloc:
            target_path, prefix_path = unquote(parsed.path), unquote(registered.path)
            target_segments = target_path.split("/")
            if ("\\" not in target_path and ".." not in target_segments
                    and (target_path == prefix_path.rstrip("/")
                         or target_path.startswith(prefix_path.rstrip("/") + "/"))):
                return {"status": "AUTHORIZED_RESOURCE", "source_id": source_id,
                        "rule": kind, "registered_url": rule, "network_started": False}
        if (kind == "endpoint" and parsed.scheme == registered.scheme == "https"
                and parsed.netloc == registered.netloc and parsed.path == registered.path):
            return {"status": "AUTHORIZED_RESOURCE", "source_id": source_id,
                    "rule": kind, "registered_url": rule, "network_started": False}
    return {"status": "BLOCKED", "reason": "url_not_registered_by_exact_policy", "network_started": False}


def retrieve_profile_context(database: Path, profile_id: str, *, offset: int = 0, limit: int = 20) -> dict[str, Any]:
    """Use the existing read-only Evidence Store retrieval API; never create claims."""
    if (not Path(database).is_file() or not isinstance(profile_id, str) or not profile_id.strip()
            or type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 100):
        return {"status": "BLOCKED", "blockers": ["existing_store_and_profile_required"],
                "claim_promotion": False}
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"source_documents", "evidence_records"}.issubset(tables):
        return {"status": "BLOCKED", "blockers": ["evidence_store_schema_required"],
                "claim_promotion": False}
    from .research_import import retrieve_research
    result = retrieve_research(database=Path(database), profile_id=profile_id)
    records = result.get("stored_records", [])
    page = records[offset:offset + limit]
    result = {"@type": result.get("@type"), "source_mode": result.get("source_mode"),
              "profile_ids": result.get("profile_ids", []), "record_count": len(records),
              "stored_records": page, "offset": offset, "limit": limit,
              "next_offset": offset + len(page) if offset + len(page) < len(records) else None,
              "context_sha256": _digest({"profile_id": profile_id,
                                         "records": [{"record_id": item.get("record_id"),
                                                      "record_kind": item.get("record_kind"),
                                                      "payload": item.get("payload")} for item in records]}),
              "claim_promotion_allowed": False, "canonical_write_allowed": False}
    return {"status": "READY", "profile_id": profile_id, "result": result,
            "claim_promotion": False, "execution_allowed": False}


def retrieve_document_context(database: Path, source_document_id: str | None = None, *,
                              title_query: str | None = None) -> dict[str, Any]:
    """Retrieve one registered SourceDocument and its linked records read-only."""
    has_id = isinstance(source_document_id, str) and bool(source_document_id.strip())
    has_title = isinstance(title_query, str) and bool(title_query.strip())
    if not Path(database).is_file() or has_id == has_title:
        return {"status": "BLOCKED", "blockers": ["existing_store_and_source_document_required"],
                "claim_promotion": False, "execution_allowed": False}
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"source_documents", "evidence_records"}.issubset(tables):
            return {"status": "BLOCKED", "blockers": ["evidence_store_schema_required"],
                    "claim_promotion": False, "execution_allowed": False}
        document_query = ("SELECT document_id,run_id,source_id,title,url,access_date,content_hash,payload_json "
                          "FROM source_documents WHERE document_id=?")
        if has_id:
            row = db.execute(document_query, (source_document_id.strip(),)).fetchone()
        else:
            matches = db.execute(document_query.replace("document_id=?", "title LIKE ? COLLATE NOCASE ORDER BY title,document_id LIMIT 2"),
                                 ("%" + title_query.strip() + "%",)).fetchall()
            if len(matches) > 1:
                return {"status": "BLOCKED", "blockers": ["source_document_title_ambiguous"],
                        "matches": [{"document_id": item[0], "title": item[3]} for item in matches],
                        "claim_promotion": False, "execution_allowed": False}
            row = matches[0] if matches else None
        if row is None:
            return {"status": "BLOCKED", "blockers": ["source_document_not_registered"],
                    "source_document_id": source_document_id.strip() if has_id else None,
                    "title_query": title_query.strip() if has_title else None,
                    "claim_promotion": False, "execution_allowed": False}
        source_document_id = row[0]
        records = [dict(item) for item in db.execute(
            "SELECT record_id,record_kind,subject_id,review_status,payload_hash "
            "FROM evidence_records WHERE source_document_id=? ORDER BY record_id", (source_document_id.strip(),)
        )]
        document = {key: row[key] for key in row.keys() if key != "payload_json"}
        document["payload"] = json.loads(row["payload_json"])
    return {"status": "READY", "source_document_id": source_document_id.strip(),
            "source_document": document, "linked_record_count": len(records),
            "linked_records": records, "claim_promotion": False,
            "canonical_write_allowed": False, "execution_allowed": False}
