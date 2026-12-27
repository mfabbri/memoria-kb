"""Deterministic, fail-closed orchestration over persistent Research State."""
from __future__ import annotations

import hashlib
import importlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import yaml

from . import research_state
from .bibliographic_discovery import bounded_runner_cost

RUNNER_SOURCES = {
    "campaign-run": ("open_library", "bibliographic_campaign", "run_campaign"),
    "google-books-search": ("google_books", "bibliographic_title_search", "run_title_search"),
    "archive-title-search": ("internet_archive", "bibliographic_title_search", "run_title_search"),
    "bnf-search": ("bnf_catalogue", "bibliographic_bnf", "run_bnf_search"),
}
_LOCAL_RUNNER = "local-deduplicate"
_LOCAL_DOCUMENT_RUNNER = "local-evidence-document"


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _registry(path: Path) -> dict[str, dict[str, Any]]:
    try:
        value = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError("Source registry unavailable or invalid") from exc
    rows = value.get("sources") if isinstance(value, dict) else None
    if not isinstance(rows, list):
        raise ValueError("Source registry sources list is required")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("Source registry contains an invalid entry")
        source_id = row["id"]
        if source_id in result:
            raise ValueError("Source registry contains duplicate IDs")
        result[source_id] = row
    return result


class CapabilityResolver:
    """Resolve existing code, registry capability, mandate scope and runtime."""

    def __init__(self, source_registry: Path):
        self.sources = _registry(source_registry)

    @staticmethod
    def _runtime_available(runner: str) -> bool:
        item = RUNNER_SOURCES.get(runner)
        if not item:
            return False
        _, module_name, callable_name = item
        try:
            module = importlib.import_module("." + module_name, __package__)
        except (ImportError, OSError):
            return False
        return callable(getattr(module, callable_name, None))

    def resolve(self, proposal: dict[str, Any], mandate_scope: dict[str, Any], *,
                runtime_verified: bool = False) -> dict[str, Any]:
        runner = proposal.get("runner")
        capability = proposal.get("capability")
        payload = proposal.get("payload")
        if not isinstance(payload, dict) or not isinstance(runner, str) or not isinstance(capability, str):
            return {"status": "BLOCKED", "blockers": ["invalid_action"]}
        allowed_runners = mandate_scope.get("allowed_runners", [])
        allowed_sources = mandate_scope.get("allowed_sources", [])
        if runner == _LOCAL_RUNNER:
            if capability != _LOCAL_RUNNER or not isinstance(payload.get("items"), list):
                return {"status": "BLOCKED", "blockers": ["invalid_local_action"]}
            if runner not in allowed_runners or payload.get("source_id"):
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            return {"status": "READY", "runner": runner, "source_id": None,
                    "network": False, "max_cost": 0, "blockers": []}

        if runner == _LOCAL_DOCUMENT_RUNNER:
            document_id = payload.get("source_document_id")
            if (capability != _LOCAL_DOCUMENT_RUNNER or set(payload) != {"source_document_id"}
                    or not isinstance(document_id, str) or not document_id.strip()
                    or document_id != document_id.strip() or len(document_id) > 512
                    or "://" in document_id or "/" in document_id or "\\" in document_id):
                return {"status": "BLOCKED", "blockers": ["invalid_local_document_action"]}
            if runner not in allowed_runners:
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            return {"status": "READY", "runner": runner, "source_id": None,
                    "network": False, "max_cost": 0, "blockers": []}

        native = RUNNER_SOURCES.get(runner)
        if native is None:
            return {"status": "BLOCKED", "blockers": ["unsupported_runner"]}
        expected_source, _, _ = native
        if capability != "search":
            return {"status": "BLOCKED", "blockers": ["unsupported_capability"]}
        source_id = payload.get("source_id")
        if source_id != expected_source:
            return {"status": "BLOCKED", "blockers": ["runner_source_mismatch"]}
        source = self.sources.get(source_id)
        if source is None:
            return {"status": "BLOCKED", "blockers": ["source_not_registered"]}
        caps = source.get("bibliographic_capabilities", {})
        if not isinstance(caps, dict) or caps.get("search") is not True:
            return {"status": "BLOCKED", "blockers": ["source_capability_unavailable"]}
        if runner not in allowed_runners or source_id not in allowed_sources:
            return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
        if not self._runtime_available(runner):
            return {"status": "BLOCKED", "blockers": ["runner_runtime_unavailable"]}
        if not runtime_verified:
            return {"status": "BLOCKED", "blockers": ["runtime_not_verified"]}
        try:
            cost = bounded_runner_cost(runner, payload)
        except (ValueError, KeyError, TypeError):
            return {"status": "BLOCKED", "blockers": ["cost_bound_unverified"]}
        if cost < 1:
            return {"status": "BLOCKED", "blockers": ["cost_bound_unverified"]}
        return {"status": "READY", "runner": runner, "source_id": source_id,
                "network": True, "max_cost": cost, "blockers": []}


def feedback_plan_candidates(plan: dict[str, Any], *, track_by_action: dict[str, str]) -> list[dict[str, Any]]:
    """Adapt existing feedback previews while retaining their mandatory review stop."""
    if not isinstance(plan, dict) or plan.get("@type") != "FeedbackSearchPlanSet":
        raise ValueError("FeedbackSearchPlanSet required")
    plan_id = str(plan.get("feedback_search_plan_id") or plan.get("actions_sha256") or "")
    if not plan_id or not isinstance(track_by_action, dict):
        raise ValueError("Feedback plan identity and track bindings required")
    raw_plans = plan.get("plans", [])
    if not isinstance(raw_plans, list):
        raise ValueError("Feedback plan entries must be a list")
    candidates = []
    for item in raw_plans:
        if not isinstance(item, dict):
            continue
        action_id = str(item.get("action_id") or "")
        track_id = track_by_action.get(action_id)
        if not track_id:
            continue
        for source_plan in item.get("source_plans", []):
            if not isinstance(source_plan, dict) or source_plan.get("status") != "planned":
                continue
            source_id = source_plan.get("source_id")
            attempts = source_plan.get("planned_attempts", [])
            for attempt in attempts if isinstance(attempts, list) else []:
                if not isinstance(attempt, dict):
                    continue
                mapped_runner = next((runner for runner, value in RUNNER_SOURCES.items()
                                      if value[0] == source_id), "unsupported")
                query = attempt.get("query_text") or " ".join(
                    str(value) for _, value in sorted((attempt.get("query_fields") or {}).items()))
                candidates.append({
                    "track_id": track_id,
                    "capability": "search",
                    "runner": mapped_runner,
                    "payload": {"source_id": source_id, "query": query, "max_requests": 1,
                                "feedback_search_plan_id": plan_id,
                                "planned_attempt_id": attempt.get("attempt_id")},
                    "reason": "existing feedback search plan; human review required",
                    "review_status": "pending",
                    "priority": attempt.get("priority", 0),
                })
    return candidates


def _local_deduplicate(items: list[Any]) -> list[Any]:
    unique = []
    seen = set()
    for item in items:
        digest = _digest(item)
        if digest not in seen:
            seen.add(digest)
            unique.append(item)
    return unique


def _local_document_context(evidence_store: Path | None, payload: dict[str, Any]) -> dict[str, Any]:
    """Retrieve an exact registered document and retain only compact provenance metadata."""
    if evidence_store is None or not Path(evidence_store).is_file():
        return {"status": "BLOCKED", "blockers": ["bound_evidence_store_unavailable"],
                "claim_promotion": False, "execution_allowed": False}
    # research_integration imports this module for its shared digest helper; defer the import
    # until dispatch to keep the module graph acyclic.
    from .research_integration import retrieve_document_context

    retrieved = retrieve_document_context(Path(evidence_store), payload["source_document_id"])
    if retrieved.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": retrieved.get("blockers", ["source_document_unavailable"]),
                "source_document_id": payload["source_document_id"],
                "claim_promotion": False, "execution_allowed": False}
    document = retrieved.get("source_document", {})
    document_payload = document.get("payload", {})
    metadata = document_payload.get("metadata", {}) if isinstance(document_payload, dict) else {}
    records = retrieved.get("linked_records", [])
    return {
        "status": "READY",
        "source_document_id": retrieved["source_document_id"],
        "content_hash": document.get("content_hash"),
        "source_document_review_status": metadata.get("review_status", "unavailable"),
        "linked_evidence_refs": [
            {key: record.get(key) for key in ("record_id", "record_kind", "subject_id", "review_status", "payload_hash")}
            for record in records
        ],
        "linked_record_count": retrieved.get("linked_record_count", 0),
        "claim_promotion": False,
        "canonical_write_allowed": False,
    }


def dispatch_ready_action(ledger: Path, campaign_id: str, proposal: dict[str, Any], *,
                          source_registry: Path, authorization_ref: str,
                          runtime_verified: bool, resource_policy_verified: bool,
                          executor) -> dict[str, Any]:
    """Dispatch one action only after persisted consent and the explicit runtime gates."""
    if proposal.get("review_status", "not_required") in {"pending", "unreviewed"}:
        return {"status": "BLOCKED", "blockers": ["review_pending"], "dispatch_allowed": False}
    if not callable(executor):
        return {"status": "BLOCKED", "blockers": ["runner_unavailable"], "dispatch_allowed": False}
    if not runtime_verified:
        return {"status": "BLOCKED", "blockers": ["runtime_not_verified"], "dispatch_allowed": False}
    if not resource_policy_verified:
        return {"status": "BLOCKED", "blockers": ["resource_policy_not_verified"], "dispatch_allowed": False}
    if not isinstance(authorization_ref, str) or not authorization_ref.strip():
        return {"status": "BLOCKED", "blockers": ["persisted_authorization_required"], "dispatch_allowed": False}
    state = research_state.resume_campaign(ledger, campaign_id)
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        mandate = db.execute("SELECT payload_json,status FROM rcp_mandates WHERE mandate_id=?",
                             (state["mandate_id"],)).fetchone()
    if not mandate or mandate[1] != "active" or json.loads(mandate[0]).get("consent_ref") != authorization_ref:
        return {"status": "BLOCKED", "blockers": ["authorization_binding_mismatch"], "dispatch_allowed": False}
    scope = json.loads(mandate[0]).get("scope", {})
    resolver = CapabilityResolver(source_registry)
    resolution = resolver.resolve(proposal, scope, runtime_verified=True)
    if resolution["status"] != "READY" or not resolution["network"]:
        return {"status": "BLOCKED", "blockers": resolution.get("blockers", ["network_runner_required"]),
                "dispatch_allowed": False}
    action = research_state.create_action(
        ledger, track_id=proposal["track_id"], capability=proposal["capability"], runner=proposal["runner"],
        payload=proposal["payload"], reason=proposal.get("reason", "authorized dispatch"),
    )
    prior_state = action.get("state", "PROPOSED")
    if prior_state not in {"PROPOSED", "VALIDATED", "READY"}:
        return {"status": "BLOCKED", "blockers": ["action_not_dispatchable"],
                "action_state": prior_state, "dispatch_allowed": False}
    research_state.mark_action_ready(
        ledger, action["action_id"], expected_payload_sha256=action["payload_sha256"],
        validated_scope={"capability": True, "source": True, "policy": True},
    )
    attempt_id = str(proposal.get("attempt_id") or ("attempt:" + _digest([campaign_id, action["action_id"]])[:32]))
    reservation = research_state.reserve_action(
        ledger, mandate_id=state["mandate_id"], campaign_id=campaign_id,
        action_id=action["action_id"], attempt_id=attempt_id,
    )
    if reservation["status"] != "reserved" or not reservation["execution_allowed"]:
        return {"status": reservation["status"].upper(), "reservation": reservation,
                "dispatch_allowed": False, "replayed": reservation["status"].startswith("already_")}
    try:
        result = executor(proposal["payload"])
        if not isinstance(result, dict):
            outcome = "INDETERMINATE"
        else:
            outcome = {"completed": "SUCCEEDED", "succeeded": "SUCCEEDED", "no_result": "NO_RESULT",
                       "failed": "FAILED", "denied": "DENIED", "indeterminate": "INDETERMINATE"}.get(
                           str(result.get("status", "")).casefold(), "INDETERMINATE")
    except Exception as exc:
        result = {"error_type": type(exc).__name__}
        outcome = "INDETERMINATE"
    finished = research_state.finish_attempt(ledger, reservation["reservation_id"], outcome=outcome)
    return {"status": finished["status"].upper(), "action_id": action["action_id"],
            "reservation_id": reservation["reservation_id"], "max_cost_charged": reservation["cost_charged"],
            "result": result, "claim_promotion": False, "dispatch_allowed": True}


def run_campaign_cycle(ledger: Path, campaign_id: str, proposals: list[dict[str, Any]], *,
                       source_registry: Path, runtime_verified: bool = False,
                       apply: bool = False, evidence_store: Path | None = None) -> dict[str, Any]:
    """Plan a deterministic multi-track cycle; only local deterministic work executes here."""
    if not isinstance(proposals, list) or any(not isinstance(item, dict) for item in proposals):
        raise ValueError("Action proposals must be objects")
    state = research_state.resume_campaign(ledger, campaign_id)
    audit = research_state.audit(ledger, state["mandate_id"])
    audit_status = audit.get("status")
    if audit_status not in {"GO", "READY_OFFLINE"} or not audit.get("mandates"):
        return {"status": "BLOCKED", "blockers": [{"code": "mandate_audit_failed"}],
                "outcomes": [], "dispatch_allowed": False}
    mandate = audit["mandates"][0]
    expected_mandate_status = "paused" if audit_status == "READY_OFFLINE" else "active"
    if mandate.get("status") != expected_mandate_status:
        return {"status": "BLOCKED", "blockers": [{"code": "mandate_status_mismatch"}],
                "outcomes": [], "dispatch_allowed": False}
    remaining = mandate["budget_remaining"]
    prior_checkpoint = state.get("checkpoint")
    registry_sha = hashlib.sha256(Path(source_registry).read_bytes()).hexdigest()
    cycle_id = _digest({"campaign_id": campaign_id, "proposals": proposals,
                        "runtime_verified": runtime_verified, "registry_sha256": registry_sha,
                        "mandate_revision": mandate["revision"], "budget_remaining": remaining,
                        "apply": apply})
    if prior_checkpoint and prior_checkpoint["payload"].get("cycle_id") == cycle_id:
        return {**prior_checkpoint["payload"], "status": "REPLAYED", "idempotent": True,
                "dispatch_allowed": False}

    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id=?", (state["mandate_id"],)).fetchone()
        campaign_tracks = {item[0] for item in db.execute(
            "SELECT track_id FROM rcp_tracks WHERE campaign_id=?", (campaign_id,))}
    if row is None:
        raise ValueError("Mandate state disappeared")
    mandate_scope = json.loads(row[0]).get("scope", {})
    resolver = CapabilityResolver(source_registry)
    def priority(item: dict[str, Any]) -> int:
        value = item.get("priority", 0)
        return value if type(value) is int else 0

    ordered = sorted(proposals, key=lambda item: (-priority(item),
                                                  str(item.get("track_id", "")),
                                                  _digest(item)))
    outcomes: list[dict[str, Any]] = []
    blockers: list[dict[str, Any]] = []
    planned_cost = 0
    for proposal in ordered:
        track_id = proposal.get("track_id")
        if not isinstance(track_id, str) or not track_id.strip():
            blockers.append({"code": "invalid_track", "action_id": proposal.get("action_id")})
            continue
        if track_id not in campaign_tracks:
            blockers.append({"code": "track_not_in_campaign", "track_id": track_id})
            outcomes.append({"track_id": track_id, "status": "BLOCKED",
                             "blockers": ["track_not_in_campaign"]})
            continue
        review = proposal.get("review_status", "not_required")
        if review in {"pending", "unreviewed"}:
            blockers.append({"code": "review_pending", "track_id": track_id})
            outcomes.append({"track_id": track_id, "status": "AWAITING_REVIEW"})
            continue
        resolution = resolver.resolve(proposal, mandate_scope, runtime_verified=runtime_verified)
        if resolution["status"] != "READY":
            blockers.extend({"code": code, "track_id": track_id} for code in resolution["blockers"])
            outcomes.append({"track_id": track_id, "status": "BLOCKED",
                             "blockers": resolution["blockers"]})
            continue
        if audit_status == "READY_OFFLINE" and resolution["network"]:
            blockers.append({"code": "offline_mandate_blocks_external_action", "track_id": track_id})
            outcomes.append({"track_id": track_id, "status": "BLOCKED",
                             "blockers": ["offline_mandate_blocks_external_action"]})
            continue
        if resolution["network"] and planned_cost + resolution["max_cost"] > remaining:
            blockers.append({"code": "budget_exhausted", "track_id": track_id,
                             "max_cost": resolution["max_cost"], "budget_remaining": remaining - planned_cost})
            outcomes.append({"track_id": track_id, "status": "BUDGET_EXHAUSTED",
                             "network_blocked": True})
            continue
        local_document_result = None
        if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER:
            local_document_result = _local_document_context(evidence_store, proposal["payload"])
            if local_document_result["status"] != "READY":
                blockers.append({"code": "local_document_unavailable", "track_id": track_id})
                outcomes.append({"track_id": track_id, "status": "BLOCKED",
                                 "blockers": local_document_result.get("blockers", ["source_document_unavailable"])})
                continue
        if not apply:
            if resolution["network"]:
                planned_cost += resolution["max_cost"]
            result = (_local_deduplicate(proposal["payload"]["items"])
                      if proposal["runner"] == _LOCAL_RUNNER else local_document_result
                      if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER else None)
            outcomes.append({"track_id": track_id, "status": "PREVIEW", "network": resolution["network"],
                             "max_cost": resolution["max_cost"],
                             "items": result if proposal["runner"] == _LOCAL_RUNNER else None,
                             "result": result if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER else None,
                             "execution_allowed": False})
            continue
        created = research_state.create_action(
            ledger, track_id=track_id, capability=proposal["capability"], runner=proposal["runner"],
            payload=proposal["payload"], reason=proposal.get("reason", "deterministic orchestration"),
        )
        if created.get("state") in {"SUCCEEDED", "NO_RESULT", "FAILED", "SKIPPED"}:
            outcomes.append({"track_id": track_id, "action_id": created["action_id"],
                             "status": "ALREADY_TERMINAL", "action_state": created["state"]})
            continue
        research_state.mark_action_ready(
            ledger, created["action_id"], expected_payload_sha256=created["payload_sha256"],
            validated_scope={"capability": True, "source": True, "policy": True},
        )
        if resolution["network"]:
            planned_cost += resolution["max_cost"]
            outcomes.append({"track_id": track_id, "action_id": created["action_id"],
                             "status": "READY", "max_cost": resolution["max_cost"],
                             "dispatch_allowed": False})
            continue
        result = (_local_deduplicate(proposal["payload"]["items"])
                  if proposal["runner"] == _LOCAL_RUNNER else local_document_result)
        finished = research_state.finish_local_action(ledger, created["action_id"], outcome="SUCCEEDED")
        outcomes.append({"track_id": track_id, "action_id": created["action_id"],
                         "status": finished["status"],
                         "items": result if proposal["runner"] == _LOCAL_RUNNER else None,
                         "result": result if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER else None,
                         "budget_charged": 0})

    payload = {"cycle_id": cycle_id, "campaign_id": campaign_id, "mandate_id": state["mandate_id"],
               "outcomes": outcomes, "blockers": blockers,
               "budget_remaining": remaining, "planned_network_cost": planned_cost,
               "next_action": ("resolve action blockers or continue offline work" if blockers else "review outcomes"),
               "dispatch_allowed": False}
    if apply:
        research_state.append_checkpoint(ledger, campaign_id, payload,
                                         expected_version=prior_checkpoint["version"] if prior_checkpoint else 0)
    else:
        payload["persisted"] = False
    return {**payload, "status": "PARTIAL" if blockers else "READY", "idempotent": False}
