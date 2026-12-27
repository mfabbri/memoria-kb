"""One explicitly authorized BnF search through the Research Control Plane."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import yaml

from . import research_state
from .bibliographic_bnf import _validate as validate_bnf_config
from .bibliographic_bnf import audit_bnf_run, run_bnf_search
from .research_orchestrator import dispatch_ready_action

QUERY = 'bib.title all "I partigiani in casa"'
SOURCE_ID = "bnf_catalogue"
CONSENT_REF = "T176.2 user authorization: one bnf-search request for the exact query"
MAX_RECORDS = 10
TIMEOUT_SECONDS = 20
MAX_REQUESTS = 1


def _digest(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _ids(ledger: Path) -> dict[str, str]:
    key = hashlib.sha256(str(ledger.resolve()).encode("utf-8")).hexdigest()[:16]
    return {name: f"t1762-bnf-{name}-{key}" for name in ("workspace", "mandate", "campaign", "track")}


def _payload() -> dict[str, Any]:
    return {"source_id": SOURCE_ID, "authorized": True, "query": QUERY,
            "max_requests": MAX_REQUESTS, "max_records": MAX_RECORDS,
            "timeout_seconds": TIMEOUT_SECONDS}


def _source_policy(source_registry: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(Path(source_registry).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError("Source registry unavailable or invalid") from exc
    rows = value.get("sources") if isinstance(value, dict) else None
    if not isinstance(rows, list):
        raise ValueError("Source registry sources list is required")
    source = next((row for row in rows if isinstance(row, dict) and row.get("id") == SOURCE_ID), None)
    caps = source.get("bibliographic_capabilities", {}) if isinstance(source, dict) else {}
    if (source is None or not isinstance(caps, dict) or source.get("query_mode") != "manual_only"
            or caps.get("search") is not True
            or caps.get("endpoint") != "https://catalogue.bnf.fr/api/SRU"):
        raise ValueError("BnF manual-only policy or endpoint is unavailable")
    return source


def _query_history(data_root: Path) -> dict[str, Any]:
    """Use stored BnF receipts to reject an already completed or uncertain exact query."""
    matches = []
    runs_root = Path(data_root).expanduser().resolve() / "risultati"
    if not runs_root.is_dir():
        return {"status": "clear", "checked": 0, "matches": []}
    configs = list(runs_root.rglob("bnf-config.json"))
    for config_path in configs:
        run_dir = config_path.parent
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(config, dict) or config.get("source_id") != SOURCE_ID or config.get("query") != QUERY:
            continue
        try:
            audit = audit_bnf_run({"run_dir": str(run_dir)})
        except (OSError, ValueError, KeyError, TypeError):
            ledger_path = run_dir / "bnf-ledger.json"
            try:
                ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else {}
            except (OSError, ValueError):
                ledger = {}
            attempted = isinstance(ledger.get("attempts"), list) and bool(ledger["attempts"])
            if attempted or (run_dir / "bnf-report.json").exists():
                matches.append({"run": str(run_dir), "status": "indeterminate"})
            continue
        matches.append({"run": str(run_dir), "status": audit["search_status"]})
    return {"status": "blocked" if matches else "clear", "checked": len(configs), "matches": matches}


def prepare(ledger: Path, run_dir: Path, source_registry: Path, *, consent_ref: str,
            data_root: Path) -> dict[str, Any]:
    """Create the isolated authorized ledger and fixed campaign without network access."""
    if consent_ref != CONSENT_REF:
        raise ValueError("Explicit T176.2 consent reference is required")
    _source_policy(source_registry)
    validate_bnf_config(_payload())
    history = _query_history(data_root)
    if history["status"] != "clear":
        return {"status": "BLOCKED", "blockers": ["query_already_attempted_or_indeterminate"],
                "query_history": history, "execution_allowed": False}
    ledger, run_dir = Path(ledger).expanduser().resolve(), Path(run_dir).expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[4]
    if ledger.is_relative_to(repository_root) or run_dir.is_relative_to(repository_root):
        raise ValueError("T176.2 operational ledger and BnF receipt must stay outside the repository")
    if ledger == run_dir or ledger.is_relative_to(run_dir):
        raise ValueError("RCP ledger must be outside the BnF receipt directory")
    ledger.parent.mkdir(parents=True, exist_ok=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    identifiers = _ids(ledger)
    workspace_ref = str(run_dir)
    binding = {"research_state_database": str(ledger), "bnf_run_directory": str(run_dir)}
    research_state.initialize(ledger, create=True)
    workspace = research_state.register_workspace(
        ledger, provider="local", workspace_ref=workspace_ref, binding=binding)
    scope = {"allowed_runners": ["bnf-search"], "allowed_sources": [SOURCE_ID],
             "query_mode": "manual_only", "authorized_query": QUERY,
             "max_requests": MAX_REQUESTS, "max_records": MAX_RECORDS,
             "timeout_seconds": TIMEOUT_SECONDS, "retry": 0}
    mandate = research_state.create_mandate(
        ledger, mandate_id=identifiers["mandate"], workspace_id=workspace["workspace_id"],
        objective_ref="T176.2: one BnF catalogue consultation via RCP",
        consent_ref=CONSENT_REF, scope=scope, budget_limit=MAX_REQUESTS, actor="user")
    research_state.create_campaign(
        ledger, campaign_id=identifiers["campaign"], mandate_id=identifiers["mandate"],
        parent_campaign_id=None,
        config={"source_id": SOURCE_ID, "query": QUERY, "payload_sha256": _digest(_payload()),
                "max_requests": MAX_REQUESTS, "max_records": MAX_RECORDS,
                "timeout_seconds": TIMEOUT_SECONDS, "retry": 0}, max_attempts=MAX_REQUESTS)
    research_state.create_track(
        ledger, track_id=identifiers["track"], campaign_id=identifiers["campaign"],
        question=QUERY, scope={"source_id": SOURCE_ID, "query": QUERY},
        gaps=["BnF catalogue response not yet retrieved"], priority=1)
    return {"status": "PREPARED", "mode": "offline", "mandate_id": identifiers["mandate"],
            "campaign_id": identifiers["campaign"], "track_id": identifiers["track"],
            "query": QUERY, "source_id": SOURCE_ID, "query_mode": "manual_only",
            "max_requests": MAX_REQUESTS, "max_records": MAX_RECORDS,
            "timeout_seconds": TIMEOUT_SECONDS, "retry": 0,
            "payload_sha256": _digest(_payload()), "mandate_status": mandate["status"],
            "query_history": history, "execution_allowed": False,
            "ledger": str(ledger), "run_dir": str(run_dir)}


def _campaign_ids(ledger: Path, campaign_id: str) -> tuple[str, str]:
    state = research_state.resume_campaign(ledger, campaign_id)
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        tracks = [row[0] for row in db.execute(
            "SELECT track_id FROM rcp_tracks WHERE campaign_id=?", (campaign_id,))]
    if len(tracks) != 1:
        raise ValueError("T176.2 campaign must contain exactly one bound track")
    return state["mandate_id"], tracks[0]


def apply(ledger: Path, campaign_id: str, run_dir: Path, source_registry: Path, *,
          consent_ref: str, runtime_verified: bool, data_root: Path) -> dict[str, Any]:
    """Reserve exactly once through RCP, invoke the native BnF runner, and checkpoint metadata."""
    if consent_ref != CONSENT_REF:
        return {"status": "BLOCKED", "blockers": ["persisted_authorization_required"],
                "dispatch_allowed": False}
    if not runtime_verified:
        return {"status": "BLOCKED", "blockers": ["runtime_not_verified"], "dispatch_allowed": False}
    _source_policy(source_registry)
    validate_bnf_config(_payload())
    ledger, run_dir = Path(ledger).expanduser().resolve(), Path(run_dir).expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[4]
    if ledger.is_relative_to(repository_root) or run_dir.is_relative_to(repository_root):
        return {"status": "BLOCKED", "blockers": ["operational_state_inside_repository"],
                "dispatch_allowed": False}
    state = research_state.resume_campaign(ledger, campaign_id)
    expected_hash = _digest(_payload())
    checkpoint = state.get("checkpoint")
    if checkpoint:
        saved = checkpoint["payload"]
        if saved.get("query") == QUERY and saved.get("payload_sha256") == expected_hash:
            return {"status": "REPLAYED", "idempotent": True, "dispatch_allowed": False,
                    "checkpoint": saved, "checkpoint_sha256": checkpoint["digest"]}
        return {"status": "BLOCKED", "blockers": ["existing_checkpoint_scope_mismatch"],
                "dispatch_allowed": False}
    history = _query_history(data_root)
    if history["status"] != "clear":
        return {"status": "BLOCKED", "blockers": ["query_already_attempted_or_indeterminate"],
                "query_history": history, "dispatch_allowed": False}
    if state.get("pending_reconciliation"):
        return {"status": "BLOCKED", "blockers": ["pending_reservation_not_replayed"],
                "pending_reconciliation": state["pending_reconciliation"], "dispatch_allowed": False}
    audit = research_state.audit(ledger, state["mandate_id"])
    mandates = audit.get("mandates", [])
    if audit.get("status") != "GO" or len(mandates) != 1 or mandates[0].get("status") != "active":
        return {"status": "BLOCKED", "blockers": ["mandate_audit_or_status_failed"],
                "audit_status": audit.get("status"), "dispatch_allowed": False}
    mandate_id, track_id = _campaign_ids(ledger, campaign_id)
    if mandate_id != state["mandate_id"]:
        return {"status": "BLOCKED", "blockers": ["campaign_mandate_mismatch"], "dispatch_allowed": False}
    binding = {"research_state_database": str(ledger), "bnf_run_directory": str(run_dir)}
    if not research_state.workspace_binding_matches(
            ledger, provider="local", workspace_ref=str(run_dir), binding=binding):
        return {"status": "BLOCKED", "blockers": ["workspace_binding_mismatch"], "dispatch_allowed": False}
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
        mandate_row = db.execute("SELECT payload_json,status FROM rcp_mandates WHERE mandate_id=?",
                                 (mandate_id,)).fetchone()
    if not mandate_row or mandate_row[1] != "active":
        return {"status": "BLOCKED", "blockers": ["mandate_not_active"], "dispatch_allowed": False}
    persisted_scope = json.loads(mandate_row[0]).get("scope", {})
    if (persisted_scope.get("allowed_runners") != ["bnf-search"]
            or persisted_scope.get("allowed_sources") != [SOURCE_ID]
            or persisted_scope.get("query_mode") != "manual_only"
            or persisted_scope.get("authorized_query") != QUERY
            or persisted_scope.get("max_requests") != MAX_REQUESTS
            or persisted_scope.get("max_records") != MAX_RECORDS
            or persisted_scope.get("timeout_seconds") != TIMEOUT_SECONDS
            or persisted_scope.get("retry") != 0):
        return {"status": "BLOCKED", "blockers": ["persisted_scope_mismatch"], "dispatch_allowed": False}
    proposal = {"track_id": track_id, "capability": "search", "runner": "bnf-search",
                "payload": _payload(), "reason": "T176.2 user-authorized exact BnF query"}

    def execute(payload: dict[str, Any]) -> dict[str, Any]:
        report = run_bnf_search(payload, run_dir)
        audit_report = audit_bnf_run({"run_dir": str(run_dir)})
        search_status = audit_report["search_status"]
        ids = [row["source_record_id"] for row in audit_report["records"]]
        status = ("no_result" if search_status == "completed" and not ids else
                  "completed" if search_status == "completed" else "failed")
        return {"status": status, "search_status": search_status, "query": QUERY,
                "record_count": audit_report["record_count"], "records_read": audit_report["records_read"],
                "bibliographic_ids": ids, "review_status": audit_report["review_status"],
                "claim_promotion": False, "artifact_paths": {
                    name: str(run_dir / name) for name in audit_report["artifact_sha256"]},
                "artifact_sha256": audit_report["artifact_sha256"],
                "audit_sha256": audit_report["audit_sha256"],
                "response_sha256": report.get("response_sha256"),
                "error_type": report.get("error_type")}

    dispatched = dispatch_ready_action(
        ledger, campaign_id, proposal, source_registry=source_registry,
        authorization_ref=consent_ref, runtime_verified=runtime_verified,
        resource_policy_verified=True, executor=execute)
    if not dispatched.get("dispatch_allowed"):
        return dispatched
    compact = dispatched.get("result", {})
    checkpoint_payload = {
        "type": "T176.2BnFDispatchCheckpoint", "query": QUERY, "source_id": SOURCE_ID,
        "query_mode": "manual_only", "payload_sha256": expected_hash,
        "mandate_id": mandate_id, "campaign_id": campaign_id, "track_id": track_id,
        "action_id": dispatched.get("action_id"), "reservation_id": dispatched.get("reservation_id"),
        "requests_accounted": dispatched.get("max_cost_charged"),
        "outcome": dispatched.get("status"), "search_status": compact.get("search_status"),
        "record_count": compact.get("record_count"), "records_read": compact.get("records_read"),
        "bibliographic_ids": compact.get("bibliographic_ids", []),
        "artifact_paths": compact.get("artifact_paths", {}),
        "artifact_sha256": compact.get("artifact_sha256", {}),
        "response_sha256": compact.get("response_sha256"), "audit_sha256": compact.get("audit_sha256"),
        "error_type": compact.get("error_type"), "review_status": "unreviewed",
        "claim_promotion": False, "canonical_write_allowed": False,
    }
    persisted = research_state.append_checkpoint(
        ledger, campaign_id, checkpoint_payload,
        expected_version=state["checkpoint"]["version"] if state.get("checkpoint") else 0)
    return {"status": dispatched["status"], "dispatch_allowed": True,
            "action_id": dispatched["action_id"], "reservation_id": dispatched["reservation_id"],
            "requests_accounted": dispatched["max_cost_charged"], "result": compact,
            "checkpoint": persisted, "checkpoint_payload": checkpoint_payload}
