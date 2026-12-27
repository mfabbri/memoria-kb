"""Deterministic, fail-closed orchestration over persistent Research State."""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import sqlite3
import sys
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
        repository_root = Path(__file__).resolve().parents[4]
        module_path = Path(getattr(module, "__file__", "")).resolve()
        return (Path(sys.executable).is_file() and module_path.is_relative_to(repository_root)
                and callable(getattr(module, callable_name, None)))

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
        try:
            _validate_native_payload(runner, payload)
        except (ValueError, KeyError, TypeError):
            return {"status": "BLOCKED", "blockers": ["invalid_runner_payload"]}
        if source.get("query_mode") == "manual_only" and not _manual_query_authorized(
                source_id, payload, mandate_scope):
            return {"status": "BLOCKED", "blockers": ["manual_query_authorization_required"]}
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
                "network": True, "max_cost": cost, "resource_policy_verified": True, "blockers": []}


def _validate_native_payload(runner: str, payload: dict[str, Any]) -> None:
    """Run the existing native runner's offline input validation before any reservation."""
    if runner == "campaign-run":
        from .bibliographic_campaign import validate_config
        validate_config(payload)
    elif runner in {"google-books-search", "archive-title-search"}:
        from .bibliographic_title_search import _validate
        _validate(payload)
    elif runner == "bnf-search":
        from .bibliographic_bnf import _validate
        _validate(payload)
    else:
        raise ValueError("No native payload validator")


def _manual_query_authorized(source_id: str, payload: dict[str, Any], scope: dict[str, Any]) -> bool:
    """Require exact query text to be present in persisted, source-specific consent."""
    if source_id == "bnf_catalogue":
        return (scope.get("authorization_id") is not None
                and scope.get("authorization_manifest_sha256") is not None
                and payload.get("query") == scope.get("authorized_query")
                and scope.get("max_requests") == 1)
    bindings = scope.get("manual_queries")
    if not isinstance(bindings, dict) or not isinstance(bindings.get(source_id), list):
        return False
    allowed = bindings[source_id]
    if any(not isinstance(item, str) or not item or item != item.strip() for item in allowed):
        return False
    queries = payload.get("queries")
    if queries is None:
        titles = payload.get("titles")
        queries = titles if isinstance(titles, list) else [payload.get("query")]
    return (isinstance(queries, list) and bool(queries)
            and all(isinstance(item, str) and item in allowed for item in queries))


def native_runner_executors(data_root: Path, *, fetch_by_runner: dict[str, Any] | None = None) -> dict[str, Any]:
    """Bind only the existing bounded bibliographic runners to stable receipt paths."""
    root = Path(data_root).expanduser().resolve()
    fetch_by_runner = fetch_by_runner or {}

    def run_campaign(payload: dict[str, Any]) -> dict[str, Any]:
        from .bibliographic_campaign import run_campaign as native
        from .bibliographic_discovery import _digest as native_digest
        action_key = _digest(payload)[:24]
        target = root / "risultati" / "runs" / "rcp-open-library" / action_key
        options = {"fetch": fetch_by_runner["campaign-run"]} if "campaign-run" in fetch_by_runner else {}
        report = native(payload, target, **options)
        outcomes = report.get("outcomes", [])
        receipt_ok = (report.get("source_id") == payload.get("source_id")
                      and report.get("config_sha256") == native_digest(payload)
                      and type(report.get("metrics", {}).get("requests")) is int
                      and report["metrics"]["requests"] <= payload.get("max_requests", 0)
                      and (target / "report.json").is_file() and (target / "catalog.json").is_file())
        status = ("indeterminate" if not receipt_ok else
                  "failed" if any(item.get("status") != "completed" for item in outcomes)
                  else "no_result" if outcomes and all(not item.get("records") for item in outcomes)
                  else "completed")
        return {"status": status, "native_report": report, "receipt_directory": str(target),
                "artifact_sha256": {name: hashlib.sha256((target / name).read_bytes()).hexdigest()
                                    for name in ("report.json", "catalog.json") if (target / name).is_file()}}

    def run_title_search(payload: dict[str, Any]) -> dict[str, Any]:
        from .bibliographic_discovery import _digest as native_digest
        from .bibliographic_title_search import run_title_search as native
        action_key = _digest(payload)[:24]
        target = root / "risultati" / "runs" / "rcp-title-search" / action_key
        options = {"fetch": fetch_by_runner[payload["runner"]]} if payload.get("runner") in fetch_by_runner else {}
        # Native title search keys connector identity in its payload, so only the
        # explicitly selected source's existing transport is passed through.
        if not options and payload.get("source_id") in fetch_by_runner:
            options = {"fetch": fetch_by_runner[payload["source_id"]]}
        report = native(payload, target, **options)
        searches = report.get("search_outcomes", [])
        receipt_ok = (report.get("source_id") == payload.get("source_id")
                      and report.get("config_sha256") == native_digest(payload)
                      and type(report.get("metrics", {}).get("requests")) is int
                      and report["metrics"]["requests"] <= payload.get("max_requests", 0)
                      and (target / "title-search-report.json").is_file())
        status = ("indeterminate" if not receipt_ok else
                  "failed" if report.get("status") != "completed" else
                  "no_result" if searches and all(item.get("outcome_classification") == "no_results"
                                                   for item in searches) else "completed")
        return {"status": status, "native_report": report, "receipt_directory": str(target),
                "artifact_sha256": {"title-search-report.json": hashlib.sha256(
                    (target / "title-search-report.json").read_bytes()).hexdigest()}}

    return {"campaign-run": run_campaign, "google-books-search": run_title_search,
            "archive-title-search": run_title_search}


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

    try:
        retrieved = retrieve_document_context(Path(evidence_store), payload["source_document_id"])
    except (OSError, ValueError, sqlite3.Error) as exc:
        return {"status": "BLOCKED", "blockers": ["local_document_retrieval_failed"],
                "error_type": type(exc).__name__, "claim_promotion": False, "execution_allowed": False}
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
                          runtime_verified: bool, checkpoint_increment: bool = False,
                          executor) -> dict[str, Any]:
    """Dispatch one action only after persisted consent and the explicit runtime gates."""
    if proposal.get("review_status", "not_required") in {"pending", "unreviewed"}:
        return {"status": "BLOCKED", "blockers": ["review_pending"], "dispatch_allowed": False}
    if not callable(executor):
        return {"status": "BLOCKED", "blockers": ["runner_unavailable"], "dispatch_allowed": False}
    if not runtime_verified:
        return {"status": "BLOCKED", "blockers": ["runtime_not_verified"], "dispatch_allowed": False}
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
    if resolution.get("resource_policy_verified") is not True:
        return {"status": "BLOCKED", "blockers": ["resource_policy_not_verified"], "dispatch_allowed": False}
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
    result_payload = {"status": finished["status"].upper(), "action_id": action["action_id"],
            "reservation_id": reservation["reservation_id"], "max_cost_charged": reservation["cost_charged"],
            "result": result, "claim_promotion": False, "dispatch_allowed": True}
    if checkpoint_increment:
        if result_payload["status"] == "SUCCEEDED":
            research_state.set_track_status(ledger, proposal["track_id"], status="awaiting_review")
        state_after = research_state.resume_campaign(ledger, campaign_id)
        budget = research_state.audit(ledger, state["mandate_id"])["mandates"][0]
        version = state_after["checkpoint"]["version"] if state_after.get("checkpoint") else 0
        research_state.append_checkpoint(
            ledger, campaign_id,
            {"increment_kind": "network_attempt", "action_id": action["action_id"],
             "reservation_id": reservation["reservation_id"], "attempt_status": result_payload["status"],
             "result": result, "budget_used": budget["budget_used"],
             "budget_remaining": budget["budget_remaining"], "claim_promotion": False},
            expected_version=version,
        )
    return result_payload


def run_campaign_cycle(ledger: Path, campaign_id: str, proposals: list[dict[str, Any]], *,
                       source_registry: Path, runtime_verified: bool = False,
                       apply: bool = False, evidence_store: Path | None = None,
                       authorization_ref: str | None = None,
                       runner_executors: dict[str, Any] | None = None,
                       proposal_validation: dict[str, Any] | None = None,
                       stop_condition: dict[str, str] | None = None) -> dict[str, Any]:
    """Validate and run one persisted multi-track increment, isolating action failures."""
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
                        "mandate_revision": mandate["revision"],
                        "stop_condition": stop_condition,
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
    def rank(item: dict[str, Any]) -> tuple[int, float, str, str]:
        value = item.get("priority", 0)
        priority_value = value if type(value) is int else 0
        gain = item.get("expected_gain", 0.0)
        gain_value = gain if type(gain) in {int, float} and math.isfinite(gain) and 0 <= gain <= 1 else 0.0
        return (-priority_value, -float(gain_value), str(item.get("track_id", "")), _digest(item))

    unique_proposals = {}
    for item in sorted(proposals, key=rank):
        action_key = _digest({name: item.get(name) for name in ("track_id", "capability", "runner", "payload")})
        unique_proposals.setdefault(action_key, item)
    ordered = list(unique_proposals.values())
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
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BLOCKED",
                             "blockers": ["track_not_in_campaign"]})
            continue
        review = proposal.get("review_status", "not_required")
        if review in {"pending", "unreviewed"}:
            blockers.append({"code": "review_pending", "track_id": track_id})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "AWAITING_REVIEW"})
            continue
        resolution = resolver.resolve(proposal, mandate_scope, runtime_verified=runtime_verified)
        if resolution["status"] != "READY":
            blockers.extend({"code": code, "track_id": track_id} for code in resolution["blockers"])
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BLOCKED",
                             "blockers": resolution["blockers"]})
            continue
        if audit_status == "READY_OFFLINE" and resolution["network"]:
            blockers.append({"code": "offline_mandate_blocks_external_action", "track_id": track_id})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BLOCKED",
                             "blockers": ["offline_mandate_blocks_external_action"]})
            continue
        if resolution["network"] and planned_cost + resolution["max_cost"] > remaining:
            blockers.append({"code": "budget_exhausted", "track_id": track_id,
                             "max_cost": resolution["max_cost"], "budget_remaining": remaining - planned_cost})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BUDGET_EXHAUSTED",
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
            outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                             "status": "PREVIEW", "network": resolution["network"],
                             "max_cost": resolution["max_cost"],
                             "items": result if proposal["runner"] == _LOCAL_RUNNER else None,
                             "result": result if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER else None,
                             "execution_allowed": False})
            continue
        try:
            created = research_state.create_action(
                ledger, track_id=track_id, capability=proposal["capability"], runner=proposal["runner"],
                payload=proposal["payload"], reason=proposal.get("reason", "deterministic orchestration"),
            )
        except (ValueError, KeyError, TypeError) as exc:
            blockers.append({"code": "invalid_action_payload", "track_id": track_id,
                             "error_type": type(exc).__name__})
            outcomes.append({"track_id": track_id, "status": "BLOCKED",
                             "blockers": ["invalid_action_payload"]})
            continue
        if created.get("state") in {"SUCCEEDED", "NO_RESULT", "FAILED", "SKIPPED"}:
            outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                             "action_id": created["action_id"],
                             "status": "ALREADY_TERMINAL", "action_state": created["state"]})
            continue
        research_state.mark_action_ready(
            ledger, created["action_id"], expected_payload_sha256=created["payload_sha256"],
            validated_scope={"capability": True, "source": True, "policy": True},
        )
        if resolution["network"]:
            planned_cost += resolution["max_cost"]
            executor = (runner_executors or {}).get(proposal["runner"])
            if not executor or not authorization_ref:
                outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                                 "action_id": created["action_id"],
                                 "status": "READY", "max_cost": resolution["max_cost"],
                                 "dispatch_allowed": False})
                continue
            dispatched = dispatch_ready_action(
                ledger, campaign_id, proposal, source_registry=source_registry,
                authorization_ref=authorization_ref, runtime_verified=runtime_verified,
                checkpoint_increment=True,
                executor=executor,
            )
            outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                             "action_id": dispatched.get("action_id", created["action_id"]),
                             **dispatched, "network": True, "max_cost": resolution["max_cost"]})
            if not dispatched.get("dispatch_allowed"):
                blockers.append({"code": "dispatch_blocked", "track_id": track_id,
                                 "details": dispatched.get("blockers", [])})
            continue
        result = (_local_deduplicate(proposal["payload"]["items"])
                  if proposal["runner"] == _LOCAL_RUNNER else local_document_result)
        finished = research_state.finish_local_action(ledger, created["action_id"], outcome="SUCCEEDED")
        if apply:
            if (proposal["runner"] == _LOCAL_DOCUMENT_RUNNER and
                    local_document_result.get("source_document_review_status") in {"unreviewed", "pending"}):
                research_state.set_track_status(ledger, track_id, status="awaiting_review")
            state_after = research_state.resume_campaign(ledger, campaign_id)
            current_budget = research_state.audit(ledger, state["mandate_id"])["mandates"][0]
            version = state_after["checkpoint"]["version"] if state_after.get("checkpoint") else 0
            research_state.append_checkpoint(
                ledger, campaign_id,
                {"increment_kind": "offline_action", "action_id": created["action_id"],
                 "attempt_status": finished["status"], "result": result,
                 "budget_used": current_budget["budget_used"],
                 "budget_remaining": current_budget["budget_remaining"],
                 "claim_promotion": False, "canonical_write_allowed": False},
                expected_version=version,
            )
        outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                         "action_id": created["action_id"],
                         "status": finished["status"],
                         "items": result if proposal["runner"] == _LOCAL_RUNNER else None,
                         "result": result if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER else None,
                         "budget_charged": 0})

    status_by_track: dict[str, list[str]] = {}
    review_tracks = set()
    for outcome in outcomes:
        track_id = outcome.get("track_id")
        if isinstance(track_id, str) and track_id in campaign_tracks:
            status_by_track.setdefault(track_id, []).append(str(outcome.get("status", "BLOCKED")))
            document_result = outcome.get("result")
            if (outcome.get("network") is True or
                    (isinstance(document_result, dict) and document_result.get("source_document_review_status")
                     in {"unreviewed", "pending"})) and outcome.get("status") == "SUCCEEDED":
                review_tracks.add(track_id)
    if apply:
        for track_id, statuses in status_by_track.items():
            if statuses and all(status == "ALREADY_TERMINAL" for status in statuses):
                continue
            if "AWAITING_REVIEW" in statuses or track_id in review_tracks:
                research_state.set_track_status(ledger, track_id, status="awaiting_review")
            elif "BUDGET_EXHAUSTED" in statuses:
                research_state.set_track_status(ledger, track_id, status="ready")
            elif statuses and all(status in {"SUCCEEDED", "ALREADY_TERMINAL"} for status in statuses):
                research_state.set_track_status(ledger, track_id, status="resolved")
            else:
                research_state.set_track_status(ledger, track_id, status="open")

    awaiting_review = sorted(track_id for track_id, statuses in status_by_track.items()
                              if "AWAITING_REVIEW" in statuses or track_id in review_tracks)
    if stop_condition:
        next_action = "campaign stopped by persisted scientific assessment: " + stop_condition["reason"]
    elif awaiting_review:
        next_action = "human review remains pending on " + ", ".join(awaiting_review) + "; continue other eligible tracks"
    elif mandate["budget_remaining"] - planned_cost <= 0:
        next_action = "continue eligible offline work; external budget is exhausted"
    elif blockers:
        next_action = "persisted blockers are isolated; resume other eligible tracks"
    else:
        next_action = "resume with the next deduplicated scientific proposals"
    payload = {"cycle_id": cycle_id, "campaign_id": campaign_id, "mandate_id": state["mandate_id"],
               "outcomes": outcomes, "blockers": blockers,
               "proposal_validation": proposal_validation,
               "budget_remaining": remaining, "planned_network_cost": planned_cost,
               "stop_condition": stop_condition,
               "stop_reason": stop_condition["reason"] if stop_condition else None,
               "status": "STOPPED" if stop_condition else "COMPLETED",
               "next_action": next_action,
               "dispatch_allowed": False}
    if apply:
        updated_audit = research_state.audit(ledger, state["mandate_id"])
        if updated_audit.get("mandates"):
            payload["budget_remaining"] = updated_audit["mandates"][0]["budget_remaining"]
            payload["budget_used"] = updated_audit["mandates"][0]["budget_used"]
        latest = research_state.resume_campaign(ledger, campaign_id).get("checkpoint")
        research_state.append_checkpoint(ledger, campaign_id, payload,
                                         expected_version=latest["version"] if latest else 0)
    else:
        payload["persisted"] = False
    status = "STOPPED" if stop_condition else "PARTIAL" if blockers else "READY"
    return {**payload, "status": status, "idempotent": False}
