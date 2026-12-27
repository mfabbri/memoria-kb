"""Authorization-bound, one-request BnF dispatch through the Research Control Plane."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import yaml

from . import bibliographic_bnf, bibliographic_discovery, local_corpus, research_state
from .research_orchestrator import dispatch_ready_action

RUNNER = "bnf-search"
SOURCE_ID = "bnf_catalogue"
AUTH_DIR = Path("risultati/authorizations")
RUNS_DIR = Path("risultati/runs")
# The fixed T176.2 consent has already been consumed. Keep it revoked for dispatch.
REVOKED_LEGACY_AUTHORIZATION_REF = "T176.2 user authorization: one bnf-search request for the exact query"


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: object) -> str:
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _under(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _canonical_paths(root: Path, authorization_id: str) -> tuple[Path, Path, Path]:
    if not authorization_id or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in authorization_id):
        raise ValueError("Invalid authorization identity")
    run = (root / RUNS_DIR / ("bnf-rcp-" + hashlib.sha256(authorization_id.encode()).hexdigest()[:20])).resolve()
    if not _under(run, root):
        raise ValueError("Canonical receipt path escapes data root")
    return run, run / "research-state.sqlite", run / "bnf-receipt"


def _manifest(path: Path, data_root: Path) -> tuple[dict[str, Any], str, Path, Path, Path]:
    root = data_root.expanduser().resolve()
    expected_parent = (root / AUTH_DIR).resolve()
    resolved = path.expanduser().resolve()
    if resolved.parent != expected_parent or not resolved.is_file():
        raise ValueError("Authorization manifest must be persisted in the canonical data-root authorization directory")
    repository_root = Path(__file__).resolve().parents[4]
    if _under(resolved, repository_root):
        raise ValueError("Authorization manifest must remain outside the repository")
    value = json.loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Authorization manifest must be a JSON object")
    required = {"type", "schema_version", "authorization_id", "status", "authorization_ref", "source_id",
                "query", "budget", "max_records", "timeout_seconds", "retry", "data_root",
                "payload_sha256", "mandate_id", "campaign_id", "track_id", "scientific_campaign_id",
                "scientific_track_id", "campaign_config_sha256", "campaign_ledger_database",
                "evidence_store_database", "corpus_index"}
    if set(value) != required:
        raise ValueError("Authorization manifest fields do not match the persisted authorization contract")
    if (value["type"] != "BnFDispatchAuthorization" or value["schema_version"] != 1
            or value["status"] != "authorized" or value["source_id"] != SOURCE_ID
            or value["authorization_ref"] == REVOKED_LEGACY_AUTHORIZATION_REF
            or value["budget"] != 1 or value["retry"] != 0
            or type(value["max_records"]) is not int or not 1 <= value["max_records"] <= 10
            or type(value["timeout_seconds"]) is not int or not 1 <= value["timeout_seconds"] <= 20
            or value["data_root"] != str(root)):
        raise ValueError("Authorization manifest scope is invalid or does not match the resolved data root")
    if resolved.stem != value["authorization_id"]:
        raise ValueError("Authorization identity does not match manifest filename")
    payload = {"authorized": True, "source_id": SOURCE_ID, "query": value["query"], "max_requests": 1,
               "max_records": value["max_records"], "timeout_seconds": value["timeout_seconds"]}
    if value["payload_sha256"] != _digest(payload):
        raise ValueError("Authorization payload digest mismatch")
    run, ledger, receipt = _canonical_paths(root, value["authorization_id"])
    if not _under(Path(value["campaign_ledger_database"]), root) or not _under(Path(value["evidence_store_database"]), root) or not _under(Path(value["corpus_index"]), root):
        raise ValueError("Scientific data references must resolve beneath the authorized data root")
    return value, _file_sha(resolved), run, ledger, receipt


def _scope(value: dict[str, Any], manifest_sha: str, receipt: Path) -> dict[str, Any]:
    return {"authorization_id": value["authorization_id"], "authorization_manifest_sha256": manifest_sha,
            "authorization_ref": value["authorization_ref"], "allowed_runners": [RUNNER],
            "allowed_sources": [SOURCE_ID], "source_id": SOURCE_ID, "authorized_query": value["query"],
            "payload_sha256": value["payload_sha256"], "max_requests": 1,
            "max_records": value["max_records"], "timeout_seconds": value["timeout_seconds"],
            "data_root": value["data_root"], "receipt_directory": str(receipt.resolve())}


def _validate_rcp(ledger: Path, value: dict[str, Any], manifest_sha: str,
                  run: Path, receipt: Path) -> dict[str, Any]:
    campaign_id = value["campaign_id"]
    state = research_state.resume_campaign(ledger, campaign_id)
    audit = research_state.audit(ledger, state["mandate_id"])
    expected = _scope(value, manifest_sha, receipt)
    if (audit.get("status") != "GO" or len(audit.get("mandates", [])) != 1
            or audit["mandates"][0].get("status") != "active"):
        raise ValueError("RCP audit or active mandate gate failed")
    if state["mandate_id"] != value["mandate_id"]:
        raise ValueError("RCP campaign is not associated with the authorized mandate")
    mandate = audit["mandates"][0]
    if mandate.get("budget_limit") != 1 or mandate.get("budget_remaining") != 1:
        raise ValueError("Authorization budget is unavailable or already consumed")
    with closing(sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id=?", (value["mandate_id"],)).fetchone()
        tracks = {r[0] for r in db.execute("SELECT track_id FROM rcp_tracks WHERE campaign_id=?", (campaign_id,))}
    if value["track_id"] not in tracks:
        raise ValueError("Authorized track does not belong to the RCP campaign")
    payload = json.loads(row[0]) if row else {}
    if payload.get("consent_ref") != value["authorization_ref"] or payload.get("scope") != expected:
        raise ValueError("Persisted consent or RCP scope does not match the authorization manifest")
    binding = {"research_state_database": str(ledger.resolve()), "bnf_run_directory": str(receipt.resolve())}
    if not research_state.workspace_binding_matches(ledger, provider="local", workspace_ref=str(run.resolve()), binding=binding):
        raise ValueError("Canonical RCP and receipt workspace binding mismatch")
    return state


def _scientific_gate(value: dict[str, Any]) -> dict[str, Any]:
    database = Path(value["campaign_ledger_database"]).resolve()
    evidence = Path(value["evidence_store_database"]).resolve()
    index = Path(value["corpus_index"]).resolve()
    campaign = value["scientific_campaign_id"]
    config = bibliographic_discovery.campaign_configuration(database, campaign)
    status = bibliographic_discovery.campaign_status(database, campaign)
    config_sha = bibliographic_discovery._digest(config)
    if config_sha != value["campaign_config_sha256"] or status.get("config_sha256") != config_sha:
        raise ValueError("Scientific campaign configuration is missing or stale")
    memory_spec = config.get("memory", {})
    if (Path(memory_spec.get("database", "")).resolve() != evidence
            or Path(memory_spec.get("local_corpus_index", "")).resolve() != index
            or value["scientific_track_id"] not in memory_spec.get("tracks", {})):
        raise ValueError("Scientific campaign, track, Evidence Store or index association mismatch")
    memory = bibliographic_discovery.campaign_memory(database, campaign)
    if memory.get("config_sha256") != config_sha or value["scientific_track_id"] not in memory.get("tracks", {}):
        raise ValueError("Scientific memory retrieval is missing or stale")
    local_corpus.check_checkpoint(index, campaign, evidence)
    return {"campaign_id": campaign, "track_id": value["scientific_track_id"],
            "config_sha256": config_sha, "memory_checkpoint_sha256": memory["checkpoint_sha256"],
            "index": str(index), "evidence_store": str(evidence)}


def _history(data_root: Path, query: str, target: Path) -> dict[str, Any]:
    matches = []
    runs = data_root / RUNS_DIR
    if runs.exists():
        for config_path in runs.rglob("bnf-config.json"):
            if config_path.parent.resolve() == target.resolve():
                continue
            try:
                config = json.loads(config_path.read_text(encoding="utf-8"))
                if config.get("query") != query:
                    continue
                audit = bibliographic_bnf.audit_bnf_run({"run_dir": str(config_path.parent)})
                matches.append({"run_dir": str(config_path.parent), "status": audit["search_status"]})
            except (OSError, ValueError, KeyError, TypeError):
                matches.append({"run_dir": str(config_path.parent), "status": "indeterminate"})
    if matches:
        raise ValueError("Exact query already attempted or has an indeterminate prior receipt")
    return {"matches": [], "verified": True}


def _require_manual_source(source_registry: Path) -> None:
    try:
        value = yaml.safe_load(Path(source_registry).read_text(encoding="utf-8")) or {}
        sources = value.get("sources", [])
    except (OSError, yaml.YAMLError, AttributeError) as exc:
        raise ValueError("Source registry unavailable or invalid") from exc
    source = next((row for row in sources if isinstance(row, dict) and row.get("id") == SOURCE_ID), None)
    if not source or source.get("query_mode") != "manual_only":
        raise ValueError("BnF dispatch requires the registry manual_only policy")


def prepare(manifest_path: Path, data_root: Path, source_registry: Path) -> dict[str, Any]:
    value, manifest_sha, run, ledger, receipt = _manifest(manifest_path, data_root)
    config = {"authorized": True, "source_id": SOURCE_ID, "query": value["query"], "max_requests": 1,
              "max_records": value["max_records"], "timeout_seconds": value["timeout_seconds"]}
    bibliographic_bnf._validate(config)
    _require_manual_source(source_registry)
    _history(Path(value["data_root"]), value["query"], receipt)
    if not ledger.is_file():
        raise ValueError("Persisted RCP mandate and campaign are required; prepare cannot create authorization")
    state = _validate_rcp(ledger, value, manifest_sha, run, receipt)
    return {"status": "READY", "campaign_id": value["campaign_id"], "mandate_id": state["mandate_id"],
            "authorization_id": value["authorization_id"], "payload_sha256": value["payload_sha256"],
            "ledger": str(ledger), "receipt_directory": str(receipt), "execution_allowed": False}


def recover(ledger: Path, campaign_id: str, run_dir: Path, source_registry: Path | None = None) -> dict[str, Any]:
    """Verify a prior RCP checkpoint and native BnF receipt without writing or replaying."""
    state = research_state.resume_campaign(ledger, campaign_id)
    audit = research_state.audit(ledger, state["mandate_id"])
    checkpoint = state.get("checkpoint")
    if audit.get("status") != "GO" or not checkpoint or state["pending_reconciliation"]:
        raise ValueError("Read-only recovery requires a clean RCP audit, checkpoint and no pending reservation")
    native = bibliographic_bnf.audit_bnf_run({"run_dir": str(run_dir)})
    payload = checkpoint["payload"]
    if (payload.get("query") != native.get("query") or payload.get("source_id") != native.get("source_id")
            or payload.get("search_status") != native.get("search_status")
            or payload.get("audit_sha256") != native.get("audit_sha256")
            or payload.get("artifact_sha256") != native.get("artifact_sha256")
            or payload.get("bibliographic_ids") != [row["source_record_id"] for row in native["records"]]
            or payload.get("requests_accounted") != 1):
        raise ValueError("Checkpoint does not match the native BnF receipt")
    mandate = audit["mandates"][0]
    if mandate.get("budget_used") != 1 or mandate.get("budget_limit") != 1:
        raise ValueError("Historical RCP budget does not show the single completed request")
    return {"status": "READ_ONLY_REPLAY", "read_only": True, "checkpoint": checkpoint,
            "native_audit": native, "budget_used": mandate["budget_used"], "budget_limit": mandate["budget_limit"],
            "dispatch_allowed": False}


def apply(manifest_path: Path, data_root: Path, source_registry: Path, *, runtime_verified: bool,
          fetch=None) -> dict[str, Any]:
    value, manifest_sha, run, ledger, receipt = _manifest(manifest_path, data_root)
    config = {"authorized": True, "source_id": SOURCE_ID, "query": value["query"], "max_requests": 1,
              "max_records": value["max_records"], "timeout_seconds": value["timeout_seconds"]}
    bibliographic_bnf._validate(config)
    _require_manual_source(source_registry)
    if ledger.is_file():
        prior = research_state.resume_campaign(ledger, value["campaign_id"])
        if prior.get("checkpoint"):
            return recover(ledger, value["campaign_id"], receipt, source_registry)
    if not runtime_verified:
        raise ValueError("BnF runtime is not available")
    _history(Path(value["data_root"]), value["query"], receipt)
    _validate_rcp(ledger, value, manifest_sha, run, receipt)
    scientific = _scientific_gate(value)
    proposal = {"track_id": value["track_id"], "capability": "search", "runner": RUNNER,
                "payload": config, "reason": "Persisted BnF authorization manifest",
                "attempt_id": "bnf:" + value["authorization_id"]}
    def execute(payload: dict[str, Any]) -> dict[str, Any]:
        receipt.mkdir(parents=True, exist_ok=True)
        result = bibliographic_bnf.run_bnf_search(payload, receipt, **({"fetch": fetch} if fetch else {}))
        return result
    dispatched = dispatch_ready_action(ledger, value["campaign_id"], proposal,
        source_registry=source_registry, authorization_ref=value["authorization_ref"],
        runtime_verified=runtime_verified, resource_policy_verified=True, executor=execute)
    if not dispatched.get("dispatch_allowed"):
        return dispatched
    native = bibliographic_bnf.audit_bnf_run({"run_dir": str(receipt)})
    outcome = dispatched["result"]
    payload = {"authorization_id": value["authorization_id"], "authorization_manifest_sha256": manifest_sha,
        "source_id": SOURCE_ID, "query": value["query"], "payload_sha256": value["payload_sha256"],
        "search_status": native["search_status"], "bibliographic_ids": [r["source_record_id"] for r in native["records"]],
        "record_count": native["record_count"], "records_read": native["records_read"],
        "artifact_refs": {name: str(receipt / name) for name in native["artifact_sha256"]},
        "artifact_sha256": native["artifact_sha256"], "audit_sha256": native["audit_sha256"],
        "response_sha256": outcome.get("response_sha256"), "requests_accounted": 1,
        "review_status": "unreviewed", "scientific_memory": scientific,
        "claim_promotion": False, "canonical_write_allowed": False}
    checkpoint = research_state.append_checkpoint(ledger, value["campaign_id"], payload, expected_version=0)
    return {**dispatched, "status": "SUCCEEDED" if native["search_status"] == "completed" else "FAILED",
            "requests_accounted": 1, "checkpoint": checkpoint, "checkpoint_payload": payload,
            "execution_allowed": False}
