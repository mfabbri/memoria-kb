"""Persistent, additive Research Control Plane state (T174).

This module stores scientific control state beside the existing campaign ledger.
It never opens or changes the Evidence Store and never dispatches a runner.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
_ACTION_STATES = {"PROPOSED", "VALIDATED", "READY", "RESERVED", "EXECUTING", "RECONCILING",
                  "SUCCEEDED", "NO_RESULT", "FAILED", "DENIED", "INDETERMINATE", "SKIPPED"}
_ATTEMPT_STATES = {"RESERVED", "SUCCEEDED", "NO_RESULT", "FAILED", "DENIED", "INDETERMINATE", "SKIPPED"}
_TERMINAL_ATTEMPT_STATES = _ATTEMPT_STATES - {"RESERVED"}
_LOCAL_CORPUS_ACTION = "local-corpus-research"
_CORPUS_READ_ACTION = "local-corpus-read"
_CLAIM_ACTION = "local-claim-propose"
_LOCAL_ACTIONS = {"local-deduplicate", "local-evidence-document", _LOCAL_CORPUS_ACTION, _CORPUS_READ_ACTION,
                  _CLAIM_ACTION}


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _digest(value: object) -> str:
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _timestamp() -> str:
    return datetime.now(UTC).isoformat()


def _required_id(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ValueError(f"{field} is required")
    return value.strip()


def stable_workspace_id(provider: str, workspace_ref: str) -> str:
    """Return a worktree-independent ID from a stable external workspace reference."""
    provider = _required_id(provider, "provider").lower()
    workspace_ref = _required_id(workspace_ref, "workspace_ref")
    normalized = workspace_ref.casefold() if provider == "local" else workspace_ref
    return "workspace:" + hashlib.sha256(_json([provider, normalized]).encode("utf-8")).hexdigest()[:32]


def read_workspace_binding(binding_path: Path, *, provider: str, workspace_ref: str) -> dict[str, Any] | None:
    """Read an external workspace binding only when identity and digest match."""
    binding_path = Path(binding_path).expanduser().resolve()
    if not binding_path.is_file():
        return None
    record = json.loads(binding_path.read_text(encoding="utf-8"))
    expected_id = stable_workspace_id(provider, workspace_ref)
    binding = record.get("binding") if isinstance(record, dict) else None
    stored_ref = record.get("workspace_ref", "") if isinstance(record, dict) else ""
    refs_match = (stored_ref.casefold() == workspace_ref.strip().casefold()
                  if provider.lower() == "local" and isinstance(stored_ref, str)
                  else stored_ref == workspace_ref.strip())
    if (not isinstance(record, dict) or record.get("workspace_id") != expected_id
            or record.get("provider") != provider.lower()
            or not refs_match or not isinstance(binding, dict)
            or hashlib.sha256(_json(binding).encode("utf-8")).hexdigest() != record.get("binding_sha256")):
        raise ValueError("Workspace binding identity or digest mismatch")
    return binding


def workspace_binding_matches(path: Path, *, provider: str, workspace_ref: str,
                              binding: dict[str, Any]) -> bool:
    """Verify the external binding against the immutable workspace registration in this ledger."""
    if not isinstance(binding, dict) or not binding:
        return False
    workspace_id = stable_workspace_id(provider, workspace_ref)
    binding_sha256 = hashlib.sha256(_json(binding).encode("utf-8")).hexdigest()
    with closing(_database(path, read_only=True)) as db:
        _initialized(db)
        row = db.execute(
            "SELECT provider,workspace_ref,binding_sha256 FROM rcp_workspaces WHERE workspace_id=?",
            (workspace_id,),
        ).fetchone()
    if not row:
        return False
    refs_match = (row[1].casefold() == workspace_ref.strip().casefold()
                  if provider.lower() == "local" else row[1] == workspace_ref.strip())
    return row[0] == provider.lower() and refs_match and row[2] == binding_sha256


def _database(path: Path, *, read_only: bool = False, create: bool = False) -> sqlite3.Connection:
    path = Path(path).expanduser().resolve()
    if not path.is_file() and not create:
        raise ValueError("Research state ledger does not exist")
    if not path.parent.is_dir():
        raise ValueError("Research state parent directory does not exist")
    if read_only:
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30, isolation_level=None)
    else:
        db = sqlite3.connect(path, timeout=30, isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=30000")
    return db


def _initialized(db: sqlite3.Connection) -> None:
    row = db.execute("SELECT schema_version FROM rcp_meta WHERE id=1").fetchone()
    if not row:
        raise ValueError("Research state schema is not initialized")
    if row[0] != SCHEMA_VERSION:
        raise ValueError("Unsupported Research Control Plane schema version")


def _holds_ledger(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                              "AND name IN ('campaigns','rcp_meta')").fetchone() is not None
    except sqlite3.Error:
        return False


def refuse_second_ledger(path: Path) -> None:
    """A workspace keeps one research ledger: do not create another one inside it."""
    path = Path(path).expanduser().resolve()
    if _holds_ledger(path):
        return
    for root in path.parents:
        binding_file = root / ".memoria-workspace-binding.json"
        if not binding_file.is_file():
            continue
        binding = read_workspace_binding(binding_file, provider="local", workspace_ref=str(root))
        bound = binding.get("research_state_database")
        if bound and Path(bound).expanduser().resolve() != path:
            raise ValueError(f"Workspace already has a research ledger, use it instead of a new one: {bound}")
        return


def initialize(path: Path, *, create: bool = False) -> dict[str, Any]:
    """Install the additive RCP schema. Creation requires an explicit caller choice."""
    path = Path(path).expanduser().resolve()
    if not path.is_file() and not create:
        raise ValueError("Research state ledger does not exist; explicit creation required")
    refuse_second_ledger(path)
    with closing(_database(path, create=create)) as db:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "source_documents" in tables or "evidence_records" in tables:
            raise ValueError("Evidence Store cannot be used as Research State")
        db.execute("BEGIN IMMEDIATE")
        schema = """
        CREATE TABLE IF NOT EXISTS rcp_meta (
            id INTEGER PRIMARY KEY CHECK(id=1), schema_version INTEGER NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rcp_workspaces (
            workspace_id TEXT PRIMARY KEY, provider TEXT NOT NULL, workspace_ref TEXT NOT NULL,
            binding_json TEXT NOT NULL, binding_sha256 TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rcp_mandates (
            mandate_id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL REFERENCES rcp_workspaces(workspace_id),
            current_revision INTEGER NOT NULL, payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
            budget_limit INTEGER NOT NULL CHECK(budget_limit >= 0), status TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rcp_mandate_revisions (
            mandate_id TEXT NOT NULL REFERENCES rcp_mandates(mandate_id), revision INTEGER NOT NULL,
            payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL, actor TEXT NOT NULL,
            consent_ref TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(mandate_id, revision)
        );
        CREATE TABLE IF NOT EXISTS rcp_campaigns (
            campaign_id TEXT PRIMARY KEY, mandate_id TEXT NOT NULL REFERENCES rcp_mandates(mandate_id),
            parent_campaign_id TEXT REFERENCES rcp_campaigns(campaign_id), status TEXT NOT NULL,
            scientific_outcome TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rcp_tracks (
            track_id TEXT PRIMARY KEY, campaign_id TEXT NOT NULL REFERENCES rcp_campaigns(campaign_id),
            question TEXT NOT NULL, scope_json TEXT NOT NULL, gaps_json TEXT NOT NULL,
            priority INTEGER NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rcp_actions (
            action_id TEXT PRIMARY KEY, track_id TEXT NOT NULL REFERENCES rcp_tracks(track_id),
            capability TEXT NOT NULL, runner TEXT NOT NULL, payload_json TEXT NOT NULL,
            payload_sha256 TEXT NOT NULL, dedup_key TEXT NOT NULL, max_cost INTEGER NOT NULL CHECK(max_cost >= 0),
            state TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            UNIQUE(track_id, dedup_key)
        );
        CREATE TABLE IF NOT EXISTS rcp_budget_reservations (
            reservation_id TEXT PRIMARY KEY, mandate_id TEXT NOT NULL REFERENCES rcp_mandates(mandate_id),
            campaign_id TEXT NOT NULL REFERENCES rcp_campaigns(campaign_id),
            action_id TEXT NOT NULL REFERENCES rcp_actions(action_id), attempt_id TEXT NOT NULL,
            runner TEXT NOT NULL, payload_sha256 TEXT NOT NULL, cost_requested INTEGER NOT NULL,
            cost_charged INTEGER NOT NULL CHECK(cost_charged >= 0), status TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(mandate_id, attempt_id)
        );
        CREATE TABLE IF NOT EXISTS rcp_legacy_adoptions (
            campaign_id TEXT PRIMARY KEY REFERENCES rcp_campaigns(campaign_id),
            mandate_id TEXT NOT NULL REFERENCES rcp_mandates(mandate_id), charged_cost INTEGER NOT NULL,
            audit_sha256 TEXT NOT NULL, actor TEXT NOT NULL, consent_ref TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rcp_checkpoints (
            campaign_id TEXT NOT NULL REFERENCES rcp_campaigns(campaign_id), version INTEGER NOT NULL,
            predecessor_sha256 TEXT, digest TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL,
            PRIMARY KEY(campaign_id, version), UNIQUE(campaign_id, digest)
        );
        CREATE TABLE IF NOT EXISTS rcp_decisions (
            decision_id TEXT PRIMARY KEY, mandate_id TEXT NOT NULL REFERENCES rcp_mandates(mandate_id),
            campaign_id TEXT REFERENCES rcp_campaigns(campaign_id), actor TEXT NOT NULL, decision TEXT NOT NULL,
            rationale TEXT NOT NULL, evidence_refs_json TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rcp_request_authorizations (
            campaign_id TEXT NOT NULL, attempt_id TEXT NOT NULL, request_id TEXT NOT NULL,
            PRIMARY KEY(campaign_id, attempt_id, request_id)
        );
        CREATE INDEX IF NOT EXISTS rcp_campaigns_mandate_idx ON rcp_campaigns(mandate_id);
        CREATE INDEX IF NOT EXISTS rcp_reservations_mandate_idx ON rcp_budget_reservations(mandate_id);
        CREATE INDEX IF NOT EXISTS rcp_actions_track_idx ON rcp_actions(track_id);
        """
        for statement in schema.split(";"):
            if statement.strip():
                db.execute(statement)
        # Refuse to silently adopt an incompatible schema rather than replacing it.
        columns = {row[1] for row in db.execute("PRAGMA table_info(rcp_meta)")}
        if not {"id", "schema_version", "created_at"}.issubset(columns):
            raise ValueError("Existing RCP schema is incompatible")
        row = db.execute("SELECT schema_version FROM rcp_meta WHERE id=1").fetchone()
        if row and row[0] != SCHEMA_VERSION:
            raise ValueError("Unsupported Research Control Plane schema version")
        db.execute("INSERT OR IGNORE INTO rcp_meta VALUES (1,?,?)", (SCHEMA_VERSION, _timestamp()))
        db.commit()
        return {"schema_version": SCHEMA_VERSION, "ledger": str(path), "created": not bool(tables)}


def register_workspace(path: Path, *, provider: str, workspace_ref: str,
                       binding: dict[str, Any]) -> dict[str, Any]:
    """Bind one persistent workspace identity to non-secret resource references."""
    if not isinstance(binding, dict) or not binding:
        raise ValueError("Workspace binding is required")
    if any(any(word in str(key).casefold() for word in ("token", "secret", "password", "credential"))
           for key in binding):
        raise ValueError("Credentials cannot be stored in a workspace binding")
    try:
        binding_json = _json(binding)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid workspace binding") from exc
    workspace_id = stable_workspace_id(provider, workspace_ref)
    digest = hashlib.sha256(binding_json.encode("utf-8")).hexdigest()
    workspace_path = Path(workspace_ref).expanduser().resolve() if provider.lower() == "local" else None
    if workspace_path is not None and not workspace_path.is_dir():
        workspace_path = None
    binding_path = ((workspace_path / ".memoria-workspace-binding.json") if workspace_path else
                    Path(path).expanduser().resolve().with_suffix(".workspace.json"))
    binding_record = {"workspace_id": workspace_id, "provider": provider.lower(),
                      "workspace_ref": workspace_ref.strip(), "binding": binding,
                      "binding_sha256": digest}
    binding_ref = _json({"binding_file": binding_path.name})
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        existing = db.execute("SELECT provider,workspace_ref,binding_sha256 FROM rcp_workspaces WHERE workspace_id=?",
                              (workspace_id,)).fetchone()
        if existing:
            if existing != (provider.lower(), workspace_ref.strip(), digest):
                raise ValueError("Workspace binding changed; explicit rebind required")
            if binding_path.exists():
                existing_binding = json.loads(binding_path.read_text(encoding="utf-8"))
                if existing_binding != binding_record:
                    raise ValueError("Workspace binding changed; explicit rebind required")
            else:
                binding_path.write_text(json.dumps(binding_record, ensure_ascii=False, indent=2), encoding="utf-8")
            db.execute("UPDATE rcp_workspaces SET binding_json=? WHERE workspace_id=?", (binding_ref, workspace_id))
            db.commit()
            return {"workspace_id": workspace_id, "status": "already_registered", "binding_sha256": digest}
        if binding_path.exists():
            existing_binding = json.loads(binding_path.read_text(encoding="utf-8"))
            if existing_binding != binding_record:
                raise ValueError("Workspace binding changed; explicit rebind required")
        else:
            binding_path.write_text(json.dumps(binding_record, ensure_ascii=False, indent=2), encoding="utf-8")
        db.execute("INSERT INTO rcp_workspaces VALUES (?,?,?,?,?,?)",
                   (workspace_id, provider.lower(), workspace_ref.strip(), binding_ref, digest, _timestamp()))
        db.commit()
    return {"workspace_id": workspace_id, "status": "registered", "binding_sha256": digest}


def import_legacy_mandate_offline(path: Path, *, mandate_id: str, workspace_id: str,
                                  objective_ref: str, consent_ref: str,
                                  consent_provenance: dict[str, Any], scope: dict[str, Any],
                                  budget_limit: int, actor: str) -> dict[str, Any]:
    """Import persisted legacy authorization as paused RCP state; never authorize dispatch."""
    mandate_id = _required_id(mandate_id, "mandate_id")
    workspace_id = _required_id(workspace_id, "workspace_id")
    objective_ref = _required_id(objective_ref, "objective_ref")
    consent_ref = _required_id(consent_ref, "consent_ref")
    actor = _required_id(actor, "actor")
    if not isinstance(consent_provenance, dict) or not consent_provenance:
        raise ValueError("Persisted consent provenance is required")
    if not isinstance(scope, dict) or type(budget_limit) is not int or budget_limit < 0:
        raise ValueError("Invalid imported mandate scope or budget")
    payload = {"objective_ref": objective_ref, "consent_ref": consent_ref, "scope": scope,
               "budget_limit": budget_limit, "imported_offline": True,
               "consent_provenance": consent_provenance, "new_requests_authorized": False}
    payload_json, digest, timestamp = _json(payload), _digest(payload), _timestamp()
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        if not db.execute("SELECT 1 FROM rcp_workspaces WHERE workspace_id=?", (workspace_id,)).fetchone():
            raise ValueError("Unknown workspace")
        existing = db.execute("SELECT payload_sha256,status FROM rcp_mandates WHERE mandate_id=?",
                              (mandate_id,)).fetchone()
        if existing:
            if existing[0] != digest:
                raise ValueError("Imported mandate ID already bound to different persisted authorization")
            if existing[1] != "paused":
                raise ValueError("Imported legacy mandate must remain paused")
            db.commit()
            return {"mandate_id": mandate_id, "status": "already_imported_offline",
                    "budget_limit": budget_limit, "new_requests_authorized": False}
        db.execute("INSERT INTO rcp_mandates VALUES (?,?,1,?,?,?,'paused',?,?)",
                   (mandate_id, workspace_id, payload_json, digest, budget_limit, timestamp, timestamp))
        db.execute("INSERT INTO rcp_mandate_revisions VALUES (?,1,?,?,?,?,?)",
                   (mandate_id, payload_json, digest, actor, consent_ref, timestamp))
        db.commit()
    return {"mandate_id": mandate_id, "status": "imported_offline", "budget_limit": budget_limit,
            "new_requests_authorized": False, "payload_sha256": digest}


def create_mandate(path: Path, *, mandate_id: str, workspace_id: str, objective_ref: str,
                   consent_ref: str, scope: dict[str, Any], budget_limit: int, actor: str,
                   host_contract: dict[str, Any] | None = None) -> dict[str, Any]:
    mandate_id = _required_id(mandate_id, "mandate_id")
    workspace_id = _required_id(workspace_id, "workspace_id")
    objective_ref = _required_id(objective_ref, "objective_ref")
    consent_ref = _required_id(consent_ref, "consent_ref")
    actor = _required_id(actor, "actor")
    if type(budget_limit) is not int or budget_limit < 0 or not isinstance(scope, dict):
        raise ValueError("Invalid mandate budget or scope")
    payload = {"objective_ref": objective_ref, "consent_ref": consent_ref,
               "scope": scope, "budget_limit": budget_limit}
    if host_contract is not None:
        if (not isinstance(host_contract, dict) or type(host_contract.get("schema_version")) is not int
                or host_contract.get("schema_version") != 1
                or not isinstance(host_contract.get("original_mandate"), str)
                or not isinstance(host_contract.get("authorization_ref"), str)
                or not isinstance(host_contract.get("interpretation"), dict)):
            raise ValueError("Invalid provider-neutral host mandate contract")
        original_digest = hashlib.sha256(host_contract["original_mandate"].encode("utf-8")).hexdigest()
        if host_contract["authorization_ref"] != "sha256:" + original_digest:
            raise ValueError("Host mandate does not match its original authorization reference")
        payload["host_contract"] = host_contract
    payload_json, digest = _json(payload), _digest(payload)
    timestamp = _timestamp()
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        if not db.execute("SELECT 1 FROM rcp_workspaces WHERE workspace_id=?", (workspace_id,)).fetchone():
            raise ValueError("Unknown workspace")
        row = db.execute("SELECT payload_sha256 FROM rcp_mandates WHERE mandate_id=?", (mandate_id,)).fetchone()
        if row:
            if row[0] != digest:
                raise ValueError("Mandate ID already bound to different authorization")
            db.commit()
            return {"mandate_id": mandate_id, "revision": 1, "status": "already_registered",
                    "payload_sha256": digest}
        db.execute("INSERT INTO rcp_mandates VALUES (?,?,1,?,?,?,'active',?,?)",
                   (mandate_id, workspace_id, payload_json, digest, budget_limit, timestamp, timestamp))
        db.execute("INSERT INTO rcp_mandate_revisions VALUES (?,1,?,?,?,?,?)",
                   (mandate_id, payload_json, digest, actor, consent_ref, timestamp))
        db.commit()
    return {"mandate_id": mandate_id, "revision": 1, "status": "created", "payload_sha256": digest}


def revise_mandate(path: Path, mandate_id: str, *, expected_revision: int, objective_ref: str,
                   consent_ref: str, scope: dict[str, Any], budget_limit: int, actor: str) -> dict[str, Any]:
    mandate_id = _required_id(mandate_id, "mandate_id")
    consent_ref, actor = _required_id(consent_ref, "consent_ref"), _required_id(actor, "actor")
    objective_ref = _required_id(objective_ref, "objective_ref")
    if type(expected_revision) is not int or expected_revision < 1 or type(budget_limit) is not int or budget_limit < 0 or not isinstance(scope, dict):
        raise ValueError("Invalid mandate revision")
    payload = {"objective_ref": objective_ref, "consent_ref": consent_ref,
               "scope": scope, "budget_limit": budget_limit}
    payload_json, digest = _json(payload), _digest(payload)
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT current_revision,budget_limit,status FROM rcp_mandates WHERE mandate_id=?",
                         (mandate_id,)).fetchone()
        if not row:
            raise ValueError("Unknown mandate")
        revision, old_limit, status = row
        if revision != expected_revision:
            raise ValueError("Mandate revision changed")
        if status != "active":
            raise ValueError("Only an active mandate can be revised")
        charged = db.execute("SELECT COALESCE(SUM(cost_charged),0) FROM rcp_budget_reservations WHERE mandate_id=?",
                             (mandate_id,)).fetchone()[0]
        legacy = db.execute("SELECT COALESCE(SUM(charged_cost),0) FROM rcp_legacy_adoptions WHERE mandate_id=?",
                            (mandate_id,)).fetchone()[0]
        used = charged + legacy
        if budget_limit < used:
            raise ValueError("Revised budget is below already charged cost")
        if budget_limit > old_limit and not consent_ref:
            raise ValueError("Budget increase requires new consent")
        next_revision = revision + 1
        timestamp = _timestamp()
        db.execute("UPDATE rcp_mandates SET current_revision=?,payload_json=?,payload_sha256=?,budget_limit=?,updated_at=? WHERE mandate_id=?",
                   (next_revision, payload_json, digest, budget_limit, timestamp, mandate_id))
        db.execute("INSERT INTO rcp_mandate_revisions VALUES (?,?,?,?,?,?,?)",
                   (mandate_id, next_revision, payload_json, digest, actor, consent_ref, timestamp))
        db.commit()
    return {"mandate_id": mandate_id, "revision": next_revision, "budget_used": used,
            "budget_limit": budget_limit, "payload_sha256": digest}


def _ensure_legacy_schema(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE IF NOT EXISTS campaigns (id TEXT PRIMARY KEY, config_hash TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS attempts (campaign_id TEXT, attempt_id TEXT, status TEXT, created_at TEXT, PRIMARY KEY(campaign_id,attempt_id))")
    db.execute("CREATE TABLE IF NOT EXISTS campaign_mandates (campaign_id TEXT PRIMARY KEY, payload TEXT NOT NULL, max_attempts INTEGER NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS requests (campaign_id TEXT, request_id TEXT, attempt_id TEXT, PRIMARY KEY(campaign_id,request_id))")
    db.execute("CREATE TABLE IF NOT EXISTS dispatch_keys (campaign_id TEXT, resource_key TEXT, attempt_id TEXT, PRIMARY KEY(campaign_id,resource_key))")
    columns = {row[1] for row in db.execute("PRAGMA table_info(campaign_mandates)")}
    if not {"campaign_id", "payload", "max_attempts"}.issubset(columns):
        raise ValueError("Legacy campaign schema is incompatible")


def _install_legacy_guard(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE IF NOT EXISTS rcp_request_authorizations (campaign_id TEXT NOT NULL, attempt_id TEXT NOT NULL, request_id TEXT NOT NULL, PRIMARY KEY(campaign_id,attempt_id,request_id))")
    db.execute("""
    CREATE TRIGGER IF NOT EXISTS rcp_guard_legacy_request_insert
    BEFORE INSERT ON requests
    WHEN EXISTS (SELECT 1 FROM rcp_campaigns WHERE campaign_id=NEW.campaign_id)
     AND NOT EXISTS (SELECT 1 FROM rcp_request_authorizations
                     WHERE campaign_id=NEW.campaign_id AND attempt_id=NEW.attempt_id AND request_id=NEW.request_id)
    BEGIN SELECT RAISE(ABORT, 'RCP mandate reservation required'); END;
    """)
    db.execute("""
    CREATE TRIGGER IF NOT EXISTS rcp_consume_request_authorization
    AFTER INSERT ON requests
    WHEN EXISTS (SELECT 1 FROM rcp_campaigns WHERE campaign_id=NEW.campaign_id)
    BEGIN DELETE FROM rcp_request_authorizations
          WHERE campaign_id=NEW.campaign_id AND attempt_id=NEW.attempt_id AND request_id=NEW.request_id; END;
    """)


def create_campaign(path: Path, *, campaign_id: str, mandate_id: str, parent_campaign_id: str | None,
                    config: dict[str, Any], max_attempts: int) -> dict[str, Any]:
    campaign_id = _required_id(campaign_id, "campaign_id")
    mandate_id = _required_id(mandate_id, "mandate_id")
    if parent_campaign_id is not None:
        parent_campaign_id = _required_id(parent_campaign_id, "parent_campaign_id")
    if not isinstance(config, dict) or type(max_attempts) is not int or max_attempts < 0:
        raise ValueError("Invalid campaign configuration")
    timestamp = _timestamp()
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        mandate = db.execute("SELECT budget_limit,status,workspace_id FROM rcp_mandates WHERE mandate_id=?",
                             (mandate_id,)).fetchone()
        if not mandate or mandate[1] != "active":
            raise ValueError("Active mandate required")
        if type(config.get("max_requests")) is not int or config["max_requests"] != mandate[0]:
            raise ValueError("Campaign limit must equal the cumulative mandate limit")
        if parent_campaign_id:
            parent = db.execute(
                "SELECT m.workspace_id FROM rcp_campaigns c JOIN rcp_mandates m "
                "ON m.mandate_id=c.mandate_id WHERE c.campaign_id=?", (parent_campaign_id,),
            ).fetchone()
            if not parent or parent[0] != mandate[2]:
                raise ValueError("Parent campaign must belong to the same workspace")
        _ensure_legacy_schema(db)
        if db.execute("SELECT 1 FROM campaigns WHERE id=?", (campaign_id,)).fetchone():
            raise ValueError("Existing legacy campaign requires explicit adoption")
        from .bibliographic_discovery import _digest as legacy_digest
        config_json = json.dumps(config, sort_keys=True)
        db.execute("INSERT INTO campaigns VALUES (?,?)", (campaign_id, legacy_digest(config)))
        db.execute("INSERT INTO campaign_mandates VALUES (?,?,?)", (campaign_id, config_json, max_attempts))
        db.execute("INSERT INTO rcp_campaigns VALUES (?,?,?,'CREATED',NULL,?,?)",
                   (campaign_id, mandate_id, parent_campaign_id, timestamp, timestamp))
        _install_legacy_guard(db)
        db.commit()
    return {"campaign_id": campaign_id, "mandate_id": mandate_id,
            "parent_campaign_id": parent_campaign_id, "status": "CREATED"}


def create_track(path: Path, *, track_id: str, campaign_id: str, question: str,
                 scope: dict[str, Any], gaps: list[str], priority: int = 0) -> dict[str, Any]:
    track_id, campaign_id = _required_id(track_id, "track_id"), _required_id(campaign_id, "campaign_id")
    if not isinstance(question, str) or not question.strip() or not isinstance(scope, dict) or not isinstance(gaps, list) or type(priority) is not int:
        raise ValueError("Invalid research track")
    scope_json, gaps_json = _json(scope), _json(gaps)
    timestamp = _timestamp()
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        existing = db.execute("SELECT campaign_id,question,scope_json,gaps_json,priority FROM rcp_tracks WHERE track_id=?",
                              (track_id,)).fetchone()
        candidate = (campaign_id, question.strip(), scope_json, gaps_json, priority)
        if existing:
            if existing != candidate:
                raise ValueError("Track ID already bound to different content")
            db.commit()
            return {"track_id": track_id, "status": "already_registered"}
        db.execute("INSERT INTO rcp_tracks VALUES (?,?,?,?,?,?,'open',?,?)",
                   (track_id, campaign_id, question.strip(), scope_json, gaps_json, priority, timestamp, timestamp))
        db.commit()
    return {"track_id": track_id, "status": "open"}


def create_tracks_checkpoint(path: Path, campaign_id: str, tracks: list[dict[str, Any]],
                             payload: dict[str, Any], *, expected_version: int) -> dict[str, Any]:
    """Atomically persist host-proposed tracks and their checkpoint at one state version."""
    campaign_id = _required_id(campaign_id, "campaign_id")
    if (not isinstance(tracks, list) or not tracks or not isinstance(payload, dict)
            or type(expected_version) is not int or expected_version < 0):
        raise ValueError("Invalid track batch or checkpoint version")
    normalized = []
    for item in tracks:
        if not isinstance(item, dict):
            raise ValueError("Invalid research track")
        track_id = _required_id(item.get("track_id"), "track_id")
        question, scope, gaps, priority = (item.get("question"), item.get("scope"),
                                            item.get("gaps"), item.get("priority"))
        if (not isinstance(question, str) or not question.strip() or not isinstance(scope, dict)
                or not isinstance(gaps, list) or type(priority) is not int):
            raise ValueError("Invalid research track")
        normalized.append((track_id, question.strip(), _json(scope), _json(gaps), priority))
    payload_json, digest = _json(payload), _digest(payload)
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        if not db.execute("SELECT 1 FROM rcp_campaigns WHERE campaign_id=?", (campaign_id,)).fetchone():
            raise ValueError("Unknown campaign")
        row = db.execute("SELECT version,digest FROM rcp_checkpoints WHERE campaign_id=? "
                         "ORDER BY version DESC LIMIT 1", (campaign_id,)).fetchone()
        version, predecessor = (row[0], row[1]) if row else (0, None)
        if expected_version != version:
            raise ValueError("Checkpoint version is stale")
        created = []
        for track_id, question, scope_json, gaps_json, priority in normalized:
            existing = db.execute("SELECT campaign_id,question,scope_json,gaps_json,priority "
                                  "FROM rcp_tracks WHERE track_id=?", (track_id,)).fetchone()
            candidate = (campaign_id, question, scope_json, gaps_json, priority)
            if existing:
                if existing != candidate:
                    raise ValueError("Track ID already bound to different content")
                created.append({"track_id": track_id, "status": "already_registered"})
            else:
                db.execute("INSERT INTO rcp_tracks VALUES (?,?,?,?,?,?,'open',?,?)",
                           (track_id, campaign_id, question, scope_json, gaps_json, priority,
                            _timestamp(), _timestamp()))
                created.append({"track_id": track_id, "status": "open"})
        if any(item["status"] == "open" for item in created):
            next_version = version + 1
            db.execute("INSERT INTO rcp_checkpoints VALUES (?,?,?,?,?,?)",
                       (campaign_id, next_version, predecessor, digest, payload_json, _timestamp()))
            db.execute("UPDATE rcp_campaigns SET status='CHECKPOINTED',updated_at=? WHERE campaign_id=?",
                       (_timestamp(), campaign_id))
            db.commit()
            checkpoint_status = "checkpointed"
        else:
            db.commit()
            next_version = version
            checkpoint_status = "already_registered"
    return {"tracks": created, "checkpoint_version": next_version,
            "checkpoint_status": checkpoint_status}


def reopen_reviewed_track(path: Path, campaign_id: str, track_id: str, payload: dict[str, Any], *,
                          expected_version: int) -> dict[str, Any]:
    """Reopen a track awaiting review and record why, in one transaction."""
    payload_json, digest = _json(payload), _digest(payload)
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT version,digest FROM rcp_checkpoints WHERE campaign_id=? "
                         "ORDER BY version DESC LIMIT 1", (campaign_id,)).fetchone()
        version, predecessor = (row[0], row[1]) if row else (0, None)
        if expected_version != version:
            raise ValueError("Checkpoint version is stale")
        changed = db.execute("UPDATE rcp_tracks SET status='open',updated_at=? WHERE campaign_id=? AND track_id=? "
                             "AND status='awaiting_review'", (_timestamp(), campaign_id, track_id)).rowcount
        if changed != 1:
            raise ValueError("Track is not awaiting review")
        db.execute("INSERT INTO rcp_checkpoints VALUES (?,?,?,?,?,?)",
                   (campaign_id, version + 1, predecessor, digest, payload_json, _timestamp()))
        db.execute("UPDATE rcp_campaigns SET status='CHECKPOINTED',updated_at=? WHERE campaign_id=?",
                   (_timestamp(), campaign_id))
        db.commit()
    return {"campaign_id": campaign_id, "track_id": track_id, "version": version + 1, "digest": digest}


def set_track_status(path: Path, track_id: str, *, status: str) -> dict[str, Any]:
    """Persist a conservative piste status without changing mandate or budget."""
    allowed = {"open", "ready", "running", "awaiting_review", "blocked", "exhausted", "resolved"}
    if status not in allowed:
        raise ValueError("Invalid research track status")
    track_id = _required_id(track_id, "track_id")
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT status FROM rcp_tracks WHERE track_id=?", (track_id,)).fetchone()
        if not row:
            raise ValueError("Unknown research track")
        db.execute("UPDATE rcp_tracks SET status=?,updated_at=? WHERE track_id=?",
                   (status, _timestamp(), track_id))
        db.commit()
    return {"track_id": track_id, "previous_status": row[0], "status": status}


def create_action(path: Path, *, track_id: str, capability: str, runner: str,
                  payload: dict[str, Any], reason: str) -> dict[str, Any]:
    track_id, capability, runner = (_required_id(track_id, "track_id"), _required_id(capability, "capability"),
                                    _required_id(runner, "runner"))
    if not isinstance(payload, dict) or not isinstance(reason, str) or not reason.strip():
        raise ValueError("Action payload and rationale are required")
    if runner in _LOCAL_ACTIONS:
        if runner == "local-deduplicate":
            if capability != runner or not isinstance(payload.get("items"), list) or payload.get("source_id"):
                raise ValueError("Invalid deterministic local action")
        elif runner == "local-evidence-document":
            document_id = payload.get("source_document_id")
            if (capability != runner or set(payload) != {"source_document_id"}
                    or not isinstance(document_id, str) or not document_id.strip()
                    or document_id != document_id.strip() or len(document_id) > 512
                    or "://" in document_id or "/" in document_id or "\\" in document_id):
                raise ValueError("Invalid local document action")
        elif runner == _CORPUS_READ_ACTION:
            from .rcp_reading import valid_read_payload
            if capability != runner or not valid_read_payload(payload):
                raise ValueError("Invalid local corpus read action")
        elif runner == _CLAIM_ACTION:
            from .rcp_claim_proposals import valid_claim_payload
            if capability != runner or not valid_claim_payload(payload):
                raise ValueError("Invalid claim proposal action")
        else:
            goal, variants, limit = payload.get("goal"), payload.get("variants"), payload.get("limit", 10)
            fingerprint = payload.get("index_fingerprint")
            if (capability != runner or not {"goal", "variants"}.issubset(payload)
                    or not set(payload).issubset({"goal", "variants", "limit", "index_fingerprint"})
                    or not isinstance(goal, str) or not goal or goal != goal.strip() or len(goal) > 500
                    or "\x00" in goal or not isinstance(variants, list) or len(variants) > 4
                    or any(not isinstance(item, str) or not item or item != item.strip()
                           or len(item) > 500 or "\x00" in item for item in variants)
                    or len(set(variants)) != len(variants)
                    or type(limit) is not int or not 1 <= limit <= 20
                    or (fingerprint is not None and
                        (not isinstance(fingerprint, str) or len(fingerprint) != 64
                         or any(char not in "0123456789abcdef" for char in fingerprint)))):
                raise ValueError("Invalid local corpus research action")
        cost = 0
    else:
        from .bibliographic_discovery import bounded_runner_cost
        cost = bounded_runner_cost(runner, payload)
    payload_json, payload_sha = _json(payload), _digest(payload)
    dedup_key = _digest([capability, runner, payload])
    action_id = "action:" + _digest([track_id, dedup_key])[:32]
    timestamp = _timestamp()
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT track_id,capability,runner,payload_sha256,max_cost,state FROM rcp_actions WHERE action_id=?",
                         (action_id,)).fetchone()
        candidate = (track_id, capability, runner, payload_sha, cost)
        if row:
            if row[:5] != candidate:
                raise ValueError("Action identity collision")
            db.commit()
            return {"action_id": action_id, "status": "already_registered", "state": row[5],
                    "max_cost": cost, "payload_sha256": payload_sha, "execution_allowed": False}
        track = db.execute("SELECT status FROM rcp_tracks WHERE track_id=?", (track_id,)).fetchone()
        # A track waiting for review still lets the host read and propose claims: without them an
        # acquired document could never be reviewed. Neither action reaches the network or lifts the wait.
        open_states = {"open", "ready"}
        if runner in {_CORPUS_READ_ACTION, _CLAIM_ACTION}:
            open_states.add("awaiting_review")
        if not track or track[0] not in open_states:
            raise ValueError("Open research track required")
        db.execute("INSERT INTO rcp_actions VALUES (?,?,?,?,?,?,?,?, 'PROPOSED',?,?,?)",
                   (action_id, track_id, capability, runner, payload_json, payload_sha, dedup_key,
                    cost, reason.strip(), timestamp, timestamp))
        db.commit()
    return {"action_id": action_id, "status": "PROPOSED", "max_cost": cost,
            "payload_sha256": payload_sha, "execution_allowed": False}


def mark_action_ready(path: Path, action_id: str, *, expected_payload_sha256: str,
                      validated_scope: dict[str, Any]) -> dict[str, Any]:
    action_id = _required_id(action_id, "action_id")
    if not isinstance(validated_scope, dict) or not validated_scope:
        raise ValueError("Capability, source and policy validation required")
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT a.payload_sha256,a.state,a.runner,a.payload_json,m.payload_json,cm.payload "
                         "FROM rcp_actions a JOIN rcp_tracks t ON t.track_id=a.track_id "
                         "JOIN rcp_campaigns c ON c.campaign_id=t.campaign_id "
                         "JOIN campaign_mandates cm ON cm.campaign_id=c.campaign_id "
                         "JOIN rcp_mandates m ON m.mandate_id=c.mandate_id WHERE a.action_id=?", (action_id,)).fetchone()
        if not row:
            raise ValueError("Unknown action")
        payload_sha, state, runner, payload_json, mandate_json, campaign_config_json = row
        if payload_sha != expected_payload_sha256:
            raise ValueError("Action payload changed after validation")
        mandate = json.loads(mandate_json)
        scope = mandate.get("scope", {})
        allowed_runners = scope.get("allowed_runners", [])
        allowed_sources = scope.get("allowed_sources", [])
        payload = json.loads(payload_json)
        source_id = payload.get("source_id")
        if runner == "local-deduplicate":
            if runner not in allowed_runners or source_id:
                raise ValueError("Local action is outside persisted mandate scope")
        elif runner == "local-evidence-document":
            document_id = payload.get("source_document_id")
            if (runner not in allowed_runners or source_id or set(payload) != {"source_document_id"}
                    or not isinstance(document_id, str) or not document_id.strip()
                    or document_id != document_id.strip() or "://" in document_id
                    or "/" in document_id or "\\" in document_id):
                raise ValueError("Local document action is outside persisted mandate scope")
        elif runner in {_LOCAL_CORPUS_ACTION, _CORPUS_READ_ACTION, _CLAIM_ACTION}:
            memory = scope.get("memory")
            try:
                campaign_memory = json.loads(campaign_config_json).get("memory", {})
            except (TypeError, ValueError, json.JSONDecodeError):
                campaign_memory = {}
            index_ref = memory.get("local_corpus_index") if isinstance(memory, dict) else None
            database_ref = memory.get("database") if isinstance(memory, dict) else None
            workspace_ref = memory.get("workspace_root") if isinstance(memory, dict) else None
            configured_index = (campaign_memory.get("local_corpus_index")
                                if isinstance(campaign_memory, dict) else None)
            configured_database = campaign_memory.get("database") if isinstance(campaign_memory, dict) else None
            configured_workspace = campaign_memory.get("workspace_root") if isinstance(campaign_memory, dict) else None
            binding_matches = False
            if all(isinstance(item, str) and item.strip() for item in
                   (index_ref, database_ref, workspace_ref, configured_index, configured_database, configured_workspace)):
                try:
                    paths = [Path(item).expanduser() for item in
                             (index_ref, database_ref, workspace_ref, configured_index,
                              configured_database, configured_workspace)]
                    binding_matches = (all(path.is_absolute() for path in paths)
                                       and paths[0].resolve() == paths[3].resolve()
                                       and paths[1].resolve() == paths[4].resolve()
                                       and paths[2].resolve() == paths[5].resolve())
                except (OSError, ValueError):
                    binding_matches = False
            if runner not in allowed_runners or not isinstance(memory, dict) or not binding_matches:
                raise ValueError("Local corpus action is outside persisted mandate scope")
        elif runner not in allowed_runners or not source_id or source_id not in allowed_sources:
            raise ValueError("Action is outside persisted mandate scope")
        if state == "READY":
            db.commit()
            return {"action_id": action_id, "status": "READY", "idempotent": True}
        if state not in {"PROPOSED", "VALIDATED"}:
            raise ValueError("Action cannot become ready from current state")
        db.execute("UPDATE rcp_actions SET state='READY',updated_at=? WHERE action_id=?", (_timestamp(), action_id))
        db.commit()
    return {"action_id": action_id, "status": "READY", "execution_allowed": False}


def finish_local_action(path: Path, action_id: str, *, outcome: str) -> dict[str, Any]:
    """Record a deterministic local action without creating a network reservation."""
    action_id = _required_id(action_id, "action_id")
    if outcome not in {"SUCCEEDED", "NO_RESULT", "FAILED", "SKIPPED"}:
        raise ValueError("Invalid local action outcome")
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT runner,state FROM rcp_actions WHERE action_id=?", (action_id,)).fetchone()
        if not row:
            raise ValueError("Unknown action")
        runner, state = row
        if runner not in _LOCAL_ACTIONS:
            raise ValueError("Only deterministic local actions can use this transition")
        if state == outcome:
            db.commit()
            return {"action_id": action_id, "status": outcome, "idempotent": True, "budget_charged": 0}
        if state != "READY":
            raise ValueError("Local action must be ready before completion")
        db.execute("UPDATE rcp_actions SET state=?,updated_at=? WHERE action_id=?",
                   (outcome, _timestamp(), action_id))
        db.commit()
    return {"action_id": action_id, "status": outcome, "budget_charged": 0}


def _budget_used(db: sqlite3.Connection, mandate_id: str) -> int:
    reservations = db.execute("SELECT COALESCE(SUM(cost_charged),0) FROM rcp_budget_reservations WHERE mandate_id=?",
                              (mandate_id,)).fetchone()[0]
    adoptions = db.execute("SELECT COALESCE(SUM(charged_cost),0) FROM rcp_legacy_adoptions WHERE mandate_id=?",
                           (mandate_id,)).fetchone()[0]
    return int(reservations + adoptions)


def reserve_action(path: Path, *, mandate_id: str, campaign_id: str, action_id: str,
                   attempt_id: str) -> dict[str, Any]:
    mandate_id, campaign_id, action_id, attempt_id = (
        _required_id(mandate_id, "mandate_id"), _required_id(campaign_id, "campaign_id"),
        _required_id(action_id, "action_id"), _required_id(attempt_id, "attempt_id"))
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT m.budget_limit,m.status,c.mandate_id,a.track_id,a.runner,a.payload_json,"
                         "a.payload_sha256,a.max_cost,a.state,t.campaign_id "
                         "FROM rcp_mandates m JOIN rcp_campaigns c ON c.mandate_id=m.mandate_id "
                         "JOIN rcp_tracks t ON t.campaign_id=c.campaign_id "
                         "JOIN rcp_actions a ON a.track_id=t.track_id "
                         "WHERE m.mandate_id=? AND c.campaign_id=? AND a.action_id=?",
                         (mandate_id, campaign_id, action_id)).fetchone()
        if not row:
            raise ValueError("Action, campaign and mandate binding mismatch")
        limit, mandate_status, bound_mandate, _, runner, payload_json, payload_sha, cost, action_state, _ = row
        payload = json.loads(payload_json)
        from .bibliographic_discovery import bounded_runner_cost
        if bounded_runner_cost(runner, payload) != cost or cost < 1:
            raise ValueError("Action cost is not a verified positive runner bound")
        existing = db.execute("SELECT reservation_id,action_id,payload_sha256,cost_requested,cost_charged,status "
                              "FROM rcp_budget_reservations WHERE mandate_id=? AND attempt_id=?",
                              (mandate_id, attempt_id)).fetchone()
        if existing:
            if existing[1] != action_id or existing[2] != payload_sha or existing[3] != cost:
                raise ValueError("Attempt ID replay differs from persisted action")
            used = _budget_used(db, mandate_id)
            db.commit()
            return {"reservation_id": existing[0], "status": "already_" + existing[5],
                    "cost_charged": existing[4], "budget_used": used, "budget_limit": limit,
                    "execution_allowed": False}
        if mandate_status != "active" or action_state != "READY":
            raise ValueError("Active mandate and ready action required")
        used = _budget_used(db, mandate_id)
        reservation_id = "reservation:" + _digest([mandate_id, action_id, attempt_id])[:32]
        if used + cost > limit:
            db.execute("INSERT INTO rcp_budget_reservations VALUES (?,?,?,?,?,?,?,?,0,'budget_exhausted',?,?)",
                       (reservation_id, mandate_id, campaign_id, action_id, attempt_id, runner,
                        payload_sha, cost, _timestamp(), _timestamp()))
            db.commit()
            return {"reservation_id": reservation_id, "status": "budget_exhausted", "cost_charged": 0,
                    "budget_used": used, "budget_limit": limit, "execution_allowed": False}
        timestamp = _timestamp()
        db.execute("INSERT INTO rcp_budget_reservations VALUES (?,?,?,?,?,?,?,?,?,'reserved',?,?)",
                   (reservation_id, mandate_id, campaign_id, action_id, attempt_id, runner,
                    payload_sha, cost, cost, timestamp, timestamp))
        db.execute("UPDATE rcp_actions SET state='RESERVED',updated_at=? WHERE action_id=?", (timestamp, action_id))
        db.commit()
    return {"reservation_id": reservation_id, "status": "reserved", "cost_charged": cost,
            "budget_used": used + cost, "budget_limit": limit, "execution_allowed": True}


def finish_attempt(path: Path, reservation_id: str, *, outcome: str) -> dict[str, Any]:
    reservation_id = _required_id(reservation_id, "reservation_id")
    if outcome not in _TERMINAL_ATTEMPT_STATES:
        raise ValueError("Invalid terminal attempt outcome")
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        row = db.execute("SELECT mandate_id,campaign_id,action_id,status FROM rcp_budget_reservations WHERE reservation_id=?",
                         (reservation_id,)).fetchone()
        if not row:
            raise ValueError("Unknown reservation")
        if row[3] != "reserved":
            if row[3] == outcome.lower():
                db.commit()
                return {"reservation_id": reservation_id, "status": outcome.lower(), "idempotent": True}
            raise ValueError("Reservation already reconciled")
        timestamp = _timestamp()
        db.execute("UPDATE rcp_budget_reservations SET status=?,updated_at=? WHERE reservation_id=?",
                   (outcome.lower(), timestamp, reservation_id))
        db.execute("UPDATE rcp_actions SET state=?,updated_at=? WHERE action_id=?",
                   (outcome, timestamp, row[2]))
        db.commit()
    return {"reservation_id": reservation_id, "status": outcome.lower(), "cost_refunded": 0}


def append_checkpoint(path: Path, campaign_id: str, payload: dict[str, Any], *,
                      expected_version: int) -> dict[str, Any]:
    campaign_id = _required_id(campaign_id, "campaign_id")
    if not isinstance(payload, dict) or type(expected_version) is not int or expected_version < 0:
        raise ValueError("Invalid checkpoint payload or version")
    payload_json, digest = _json(payload), _digest(payload)
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        if not db.execute("SELECT 1 FROM rcp_campaigns WHERE campaign_id=?", (campaign_id,)).fetchone():
            raise ValueError("Unknown campaign")
        row = db.execute("SELECT version,digest FROM rcp_checkpoints WHERE campaign_id=? ORDER BY version DESC LIMIT 1",
                         (campaign_id,)).fetchone()
        version, predecessor = (row[0], row[1]) if row else (0, None)
        if row and row[1] == digest and expected_version == row[0]:
            db.commit()
            return {"campaign_id": campaign_id, "version": row[0], "digest": digest, "status": "already_checkpointed"}
        if expected_version != version:
            raise ValueError("Checkpoint version is stale")
        next_version = version + 1
        db.execute("INSERT INTO rcp_checkpoints VALUES (?,?,?,?,?,?)",
                   (campaign_id, next_version, predecessor, digest, payload_json, _timestamp()))
        db.execute("UPDATE rcp_campaigns SET status='CHECKPOINTED',updated_at=? WHERE campaign_id=?",
                   (_timestamp(), campaign_id))
        db.commit()
    return {"campaign_id": campaign_id, "version": next_version, "predecessor_sha256": predecessor,
            "digest": digest, "status": "checkpointed"}


def resume_campaign(path: Path, campaign_id: str) -> dict[str, Any]:
    """Read the latest state. Pending reservations are reported, never replayed."""
    campaign_id = _required_id(campaign_id, "campaign_id")
    with closing(_database(path, read_only=True)) as db:
        _initialized(db)
        campaign = db.execute("SELECT mandate_id,parent_campaign_id,status,scientific_outcome FROM rcp_campaigns WHERE campaign_id=?",
                              (campaign_id,)).fetchone()
        if not campaign:
            raise ValueError("Unknown campaign")
        checkpoint = db.execute("SELECT version,digest,payload_json FROM rcp_checkpoints WHERE campaign_id=? ORDER BY version DESC LIMIT 1",
                                (campaign_id,)).fetchone()
        if checkpoint and _digest(json.loads(checkpoint[2])) != checkpoint[1]:
            raise ValueError("Checkpoint digest mismatch")
        pending = [dict(reservation_id=row[0], action_id=row[1], attempt_id=row[2], cost_charged=row[3],
                        status="pending_reconciliation") for row in db.execute(
                            "SELECT reservation_id,action_id,attempt_id,cost_charged FROM rcp_budget_reservations "
                            "WHERE campaign_id=? AND status='reserved' ORDER BY created_at", (campaign_id,))]
        legacy_pending = []
        if db.execute("SELECT 1 FROM rcp_legacy_adoptions WHERE campaign_id=?", (campaign_id,)).fetchone():
            legacy_pending = [dict(reservation_id=None, action_id=None, attempt_id=row[0], cost_charged=0,
                                   status="legacy_uncertain_no_replay") for row in db.execute(
                                       "SELECT attempt_id FROM attempts WHERE campaign_id=? AND status='reserved' "
                                       "ORDER BY attempt_id", (campaign_id,))]
        pending.extend(legacy_pending)
        scientific_outcome = json.loads(campaign[3]) if campaign[3] and campaign[3].startswith("{") else campaign[3]
    return {"campaign_id": campaign_id, "mandate_id": campaign[0], "parent_campaign_id": campaign[1],
            "status": campaign[2], "scientific_outcome": scientific_outcome,
            "checkpoint": ({"version": checkpoint[0], "digest": checkpoint[1],
                            "payload": json.loads(checkpoint[2])} if checkpoint else None),
            "pending_reconciliation": pending, "dispatch_allowed": False}


def resume_latest_campaign(path: Path) -> dict[str, Any]:
    """Resume the most recently checkpointed campaign in a resolved workspace."""
    with closing(_database(path, read_only=True)) as db:
        _initialized(db)
        row = db.execute("SELECT campaign_id FROM rcp_campaigns ORDER BY updated_at DESC,campaign_id LIMIT 1").fetchone()
    if not row:
        return {"status": "BLOCKED", "blockers": ["research_campaign_missing"],
                "dispatch_allowed": False}
    return resume_campaign(path, row[0])


def preflight(path: Path, *, workspace_id: str | None = None) -> dict[str, Any]:
    """Fail-closed, read-only validation. Missing files are never created."""
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        return {"status": "BLOCKED", "blockers": ["research_state_missing"], "created": False}
    with closing(_database(path, read_only=True)) as db:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "source_documents" in tables or "evidence_records" in tables:
            return {"status": "BLOCKED", "blockers": ["evidence_store_is_not_research_state"], "created": False}
        if "rcp_meta" not in tables:
            return {"status": "BLOCKED", "blockers": ["research_state_schema_missing"], "created": False}
        try:
            _initialized(db)
        except ValueError as exc:
            return {"status": "BLOCKED", "blockers": [str(exc)], "created": False}
        integrity = [row[0] for row in db.execute("PRAGMA integrity_check")]
        foreign_keys = [list(row) for row in db.execute("PRAGMA foreign_key_check")]
        blockers = []
        if integrity != ["ok"]:
            blockers.append("sqlite_integrity_failed")
        if foreign_keys:
            blockers.append("foreign_key_integrity_failed")
        if workspace_id and not db.execute("SELECT 1 FROM rcp_workspaces WHERE workspace_id=?", (workspace_id,)).fetchone():
            blockers.append("workspace_binding_missing")
    return {"status": "BLOCKED" if blockers else "READY", "blockers": blockers,
            "integrity": integrity, "foreign_key_errors": foreign_keys, "created": False}


def audit(path: Path, mandate_id: str | None = None) -> dict[str, Any]:
    """Read-only ledger, budget and checkpoint integrity audit."""
    check = preflight(path)
    if check["status"] != "READY":
        return {**check, "mandates": [], "execution_allowed": False}
    with closing(_database(path, read_only=True)) as db:
        params: tuple[str, ...] = (mandate_id,) if mandate_id else ()
        where = "WHERE mandate_id=?" if mandate_id else ""
        rows = db.execute(f"SELECT mandate_id,budget_limit,status,payload_sha256,current_revision FROM rcp_mandates {where}", params).fetchall()
        mandates = []
        issues = []
        offline_imports = []
        for mid, limit, status, payload_sha, revision in rows:
            used = _budget_used(db, mid)
            revisions = db.execute("SELECT revision,payload_json,payload_sha256 FROM rcp_mandate_revisions WHERE mandate_id=? ORDER BY revision", (mid,)).fetchall()
            if (not revisions or [item[0] for item in revisions] != list(range(1, revision + 1))
                    or revisions[-1][0] != revision or revisions[-1][2] != payload_sha
                    or _digest(json.loads(revisions[-1][1])) != revisions[-1][2]):
                issues.append("mandate_revision_integrity:" + mid)
            checkpoints = db.execute("SELECT campaign_id,version,digest,payload_json FROM rcp_checkpoints JOIN rcp_campaigns USING(campaign_id) WHERE mandate_id=? ORDER BY campaign_id,version", (mid,)).fetchall()
            prior_by_campaign = {}
            for campaign, version, digest, payload in checkpoints:
                previous = prior_by_campaign.get(campaign)
                if (version != (previous[0] + 1 if previous else 1)
                        or _digest(json.loads(payload)) != digest
                        or db.execute("SELECT predecessor_sha256 FROM rcp_checkpoints WHERE campaign_id=? AND version=?",
                                      (campaign, version)).fetchone()[0] != (previous[1] if previous else None)):
                    issues.append(f"checkpoint_integrity:{campaign}:{version}")
                prior_by_campaign[campaign] = (version, digest)
            if used > limit:
                issues.append("budget_overrun:" + mid)
            mandates.append({"mandate_id": mid, "status": status, "revision": revision,
                             "budget_used": used, "budget_limit": limit, "budget_remaining": limit - used,
                             "new_requests_authorized": status == "active" and used < limit})
            imported = db.execute("SELECT campaign_id,scientific_outcome FROM rcp_campaigns WHERE mandate_id=? "
                                  "AND scientific_outcome IS NOT NULL ORDER BY campaign_id", (mid,)).fetchall()
            for campaign_id, outcome in imported:
                try:
                    payload = json.loads(outcome)
                except (TypeError, ValueError):
                    continue
                if payload.get("source") == "legacy-offline-import":
                    offline_imports.append({"campaign_id": campaign_id,
                                            "unresolved_attempts": payload.get("unresolved_attempts", []),
                                            "recovery_findings": payload.get("recovery_findings", [])})
    status = ("NO-GO" if issues else "READY_OFFLINE" if offline_imports else "GO")
    return {"status": status, "integrity": check["integrity"],
            "foreign_key_errors": check["foreign_key_errors"], "mandates": mandates,
            "offline_imports": offline_imports, "issues": issues, "execution_allowed": False}


def adopt_legacy_campaign(path: Path, *, campaign_id: str, mandate_id: str,
                          parent_campaign_id: str | None, actor: str, consent_ref: str,
                          confirm_quiescent: bool, recovery_findings: list[str] | None = None) -> dict[str, Any]:
    """Adopt a same-ledger legacy campaign only after a clean audit and explicit quiescence."""
    campaign_id, mandate_id = _required_id(campaign_id, "campaign_id"), _required_id(mandate_id, "mandate_id")
    actor, consent_ref = _required_id(actor, "actor"), _required_id(consent_ref, "consent_ref")
    if not confirm_quiescent:
        raise ValueError("Legacy adoption requires explicit quiescent confirmation")
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise ValueError("Existing legacy ledger required")
    from .campaign_recovery import inspect_campaign
    legacy = inspect_campaign(path, campaign_id)
    if legacy.get("status") != "INSPECTED":
        raise ValueError("Legacy campaign audit is not clean")
    with closing(_database(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        _initialized(db)
        mandate = db.execute("SELECT budget_limit,status FROM rcp_mandates WHERE mandate_id=?", (mandate_id,)).fetchone()
        campaign = db.execute("SELECT config_hash FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
        mandate_row = db.execute("SELECT payload FROM campaign_mandates WHERE campaign_id=?", (campaign_id,)).fetchone()
        if not mandate or mandate[1] not in {"active", "paused"} or not campaign or not mandate_row:
            raise ValueError("Persisted active/paused RCP mandate and existing campaign required")
        existing_adoption = db.execute("SELECT mandate_id,charged_cost,audit_sha256 FROM rcp_legacy_adoptions "
                                       "WHERE campaign_id=?", (campaign_id,)).fetchone()
        existing_rcp_campaign = db.execute("SELECT 1 FROM rcp_campaigns WHERE campaign_id=?",
                                           (campaign_id,)).fetchone()
        if existing_rcp_campaign and not existing_adoption:
            raise ValueError("RCP campaign exists without a matching legacy adoption record")
        config = json.loads(mandate_row[0])
        attempts = db.execute("SELECT attempt_id,status FROM attempts WHERE campaign_id=? ORDER BY attempt_id", (campaign_id,)).fetchall()
        requests = db.execute("SELECT request_id,attempt_id FROM requests WHERE campaign_id=? ORDER BY request_id", (campaign_id,)).fetchall()
        dispatches = db.execute("SELECT attempt_id,payload FROM campaign_dispatches WHERE campaign_id=? ORDER BY attempt_id", (campaign_id,)).fetchall() if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='campaign_dispatches'").fetchone() else []
        keys = db.execute("SELECT resource_key,attempt_id FROM dispatch_keys WHERE campaign_id=? ORDER BY resource_key", (campaign_id,)).fetchall()
        reserved_attempts = sorted(attempt_id for attempt_id, state in attempts if state == "reserved")
        attempts_with_requests = {attempt_id for _, attempt_id in requests}
        attempts_with_keys = {attempt_id for _, attempt_id in keys}
        if any(attempt_id in attempts_with_requests or attempt_id in attempts_with_keys
               for attempt_id in reserved_attempts):
            raise ValueError("Reserved legacy attempt has dispatch evidence; recovery must resolve it before adoption")
        used = _budget_used(db, mandate_id)
        campaign_limit = config.get("max_requests")
        charged = len(requests)
        recovery_findings = recovery_findings or []
        scientific_outcome = _json({"source": "legacy-offline-import", "unresolved_attempts": reserved_attempts,
                                    "legacy_checkpoint_sha256": None,
                                    "recovery_findings": recovery_findings, "dispatch_allowed": False})
        current_checkpoint = db.execute("SELECT digest,payload FROM campaign_memory WHERE campaign_id=?",
                                        (campaign_id,)).fetchone()
        checkpoint_versions = db.execute("SELECT digest,payload FROM campaign_memory_versions WHERE campaign_id=? "
                                         "ORDER BY rowid", (campaign_id,)).fetchall()
        if not current_checkpoint or not checkpoint_versions:
            raise ValueError("Verified scientific checkpoint is required for offline adoption")
        audit_payload = {"campaign_id": campaign_id, "campaign_config_sha256": campaign[0],
                         "attempts": attempts, "requests": requests, "dispatches": dispatches,
                         "dispatch_keys": keys, "checkpoint_sha256": current_checkpoint[0],
                         "recovery_findings": recovery_findings}
        audit_sha = _digest(audit_payload)
        if existing_adoption:
            if existing_adoption != (mandate_id, charged, audit_sha):
                raise ValueError("Existing legacy adoption no longer matches source evidence")
            db.commit()
            return {"campaign_id": campaign_id, "mandate_id": mandate_id, "charged_cost": charged,
                    "audit_sha256": audit_sha, "status": "already_adopted_offline",
                    "legacy_dispatch_blocked": True, "unresolved_attempts": reserved_attempts,
                    "recovery_findings": recovery_findings}
        if type(campaign_limit) is not int or campaign_limit < 0 or used + campaign_limit != mandate[0]:
            raise ValueError("Legacy campaign limit does not match cumulative mandate remainder")
        if used + charged > mandate[0]:
            raise ValueError("Legacy reservations exceed remaining mandate budget")
        parent_id = parent_campaign_id
        if parent_id:
            parent = db.execute("SELECT mandate_id FROM rcp_campaigns WHERE campaign_id=?", (parent_id,)).fetchone()
            if not parent or parent[0] != mandate_id:
                raise ValueError("Parent campaign must belong to the same mandate")
        timestamp = _timestamp()
        db.execute("INSERT INTO rcp_campaigns VALUES (?,?,?,'CHECKPOINTED',?,?,?)",
                   (campaign_id, mandate_id, parent_id, scientific_outcome, timestamp, timestamp))
        from .bibliographic_discovery import _digest as legacy_digest
        previous = None
        previous_legacy = None
        for version, (digest, payload_json) in enumerate(checkpoint_versions, start=1):
            checkpoint_payload = json.loads(payload_json)
            if legacy_digest(checkpoint_payload) != digest:
                raise ValueError("Legacy checkpoint digest cannot be imported")
            rcp_digest = _digest(checkpoint_payload)
            db.execute("INSERT INTO rcp_checkpoints VALUES (?,?,?,?,?,?)",
                       (campaign_id, version, previous, rcp_digest, _json(checkpoint_payload), timestamp))
            previous, previous_legacy = rcp_digest, digest
        if current_checkpoint[0] != previous_legacy:
            raise ValueError("Current legacy checkpoint is not the final verified checkpoint")
        scientific_outcome_payload = json.loads(scientific_outcome)
        scientific_outcome_payload["legacy_checkpoint_sha256"] = current_checkpoint[0]
        scientific_outcome = _json(scientific_outcome_payload)
        db.execute("UPDATE rcp_campaigns SET scientific_outcome=? WHERE campaign_id=?",
                   (scientific_outcome, campaign_id))
        db.execute("INSERT INTO rcp_legacy_adoptions VALUES (?,?,?,?,?,?,?)",
                   (campaign_id, mandate_id, charged, audit_sha, actor, consent_ref, timestamp))
        _install_legacy_guard(db)
        db.commit()
    return {"campaign_id": campaign_id, "mandate_id": mandate_id, "charged_cost": charged,
            "audit_sha256": audit_sha, "status": "adopted_offline", "legacy_dispatch_blocked": True,
            "unresolved_attempts": reserved_attempts, "recovery_findings": recovery_findings}


def adopt_discovered_legacy_campaign(path: Path, *, actor: str,
                                     confirm_quiescent: bool,
                                     recovery_findings: list[str] | None = None) -> dict[str, Any]:
    """Adopt the next campaign under one persisted active or paused mandate."""
    with closing(_database(path, read_only=True)) as db:
        _initialized(db)
        mandates = db.execute("SELECT mandate_id FROM rcp_mandates WHERE status IN ('active','paused') "
                              "ORDER BY mandate_id").fetchall()
        if len(mandates) != 1:
            raise ValueError("Exactly one active research mandate is required for automatic adoption")
        mandate_id = mandates[0][0]
        candidates = db.execute(
            "SELECT c.id,m.payload FROM campaigns c JOIN campaign_mandates m ON m.campaign_id=c.id "
            "LEFT JOIN rcp_campaigns r ON r.campaign_id=c.id WHERE r.campaign_id IS NULL ORDER BY c.id"
        ).fetchall()
        if not candidates:
            raise ValueError("No unadopted legacy campaign is available")
        if len(candidates) > 1:
            roots = [row for row in candidates if not json.loads(row[1]).get("parent_campaign_id")]
            if len(roots) == 1:
                candidates = roots
            else:
                raise ValueError("Legacy campaign selection is ambiguous")
        campaign_id, payload = candidates[0]
        config = json.loads(payload)
        parent_campaign_id = config.get("parent_campaign_id")
        consent = db.execute(
            "SELECT consent_ref FROM rcp_mandate_revisions WHERE mandate_id=? ORDER BY revision DESC LIMIT 1",
            (mandate_id,),
        ).fetchone()
        if not consent:
            raise ValueError("Persisted mandate consent reference is missing")
    return adopt_legacy_campaign(path, campaign_id=campaign_id, mandate_id=mandate_id,
                                 parent_campaign_id=parent_campaign_id, actor=actor,
                                 consent_ref=consent[0], confirm_quiescent=confirm_quiescent,
                                 recovery_findings=recovery_findings)


def transition_legacy_workspace(root: Path, *, actor: str,
                                confirm_quiescent: bool) -> dict[str, Any]:
    """Import one linked legacy R23/R24 pair offline from persisted consent only."""
    if not confirm_quiescent:
        raise ValueError("Offline legacy transition requires explicit quiescent confirmation")
    root = Path(root).expanduser().resolve()
    runs = root / "risultati" / "runs"
    manifests = sorted(runs.glob("*/campaign-start.json"))
    candidates = []
    for manifest in manifests:
        try:
            start = json.loads(manifest.read_text(encoding="utf-8"))
            config = start.get("config", {})
            cumulative = config.get("cumulative_budget", {})
            if (start.get("campaign_id") and config.get("parent_campaign_id")
                    and isinstance(cumulative, dict) and config.get("authorization")):
                candidates.append((manifest, start, config, cumulative))
        except (OSError, ValueError, TypeError):
            continue
    if len(candidates) != 1:
        raise ValueError("Exactly one linked legacy campaign-start with persisted authorization is required")
    manifest, start, config, cumulative = candidates[0]
    child_id = _required_id(start["campaign_id"], "campaign_id")
    parent_id = _required_id(config.get("parent_campaign_id"), "parent_campaign_id")
    total, parent_used, successor_limit = (cumulative.get("total_requests"),
                                           cumulative.get("parent_requests_consumed"),
                                           cumulative.get("successor_limit"))
    if (type(total) is not int or type(parent_used) is not int or type(successor_limit) is not int
            or total != parent_used + successor_limit or config.get("max_requests") != successor_limit):
        raise ValueError("Persisted cumulative mandate relationship is invalid")
    ledger_by_campaign = {}
    from .campaign_recovery import inspect_campaigns, recover_campaign
    for marker in sorted(runs.glob("*/campaign-id.json")):
        ledger = marker.parent / "campaign-ledger.sqlite"
        if not ledger.is_file():
            continue
        marker_value = json.loads(marker.read_text(encoding="utf-8"))
        for campaign in inspect_campaigns(ledger):
            if marker_value.get("campaign_id") == campaign.get("campaign_id") or campaign.get("campaign_id") in {parent_id, child_id}:
                ledger_by_campaign[campaign["campaign_id"]] = ledger
    parent_ledger, child_ledger = ledger_by_campaign.get(parent_id), ledger_by_campaign.get(child_id)
    if not parent_ledger or not child_ledger or parent_ledger != child_ledger:
        raise ValueError("Linked parent and child must share the inspected legacy campaign ledger")
    parent_audit = next(item for item in inspect_campaigns(parent_ledger) if item["campaign_id"] == parent_id)
    child_audit = next(item for item in inspect_campaigns(child_ledger) if item["campaign_id"] == child_id)
    if parent_audit.get("status") != "INSPECTED" or child_audit.get("status") != "INSPECTED":
        raise ValueError("Legacy campaign integrity audit failed")
    if parent_audit.get("requests_consumed") != parent_used or child_audit.get("max_requests") != successor_limit:
        raise ValueError("Persisted cumulative mandate does not match campaign ledgers")
    evidence_path = root / "database" / "evidence.sqlite"
    if not evidence_path.is_file():
        raise ValueError("Existing Evidence Store copy is required for workspace transition")
    from .database_safety import integrity_check
    evidence_integrity = integrity_check(evidence_path)
    if not evidence_integrity.get("ok"):
        raise ValueError("Evidence Store integrity audit failed")

    manifest_sha = hashlib.sha256(manifest.read_bytes()).hexdigest()
    consent_ref = str(manifest.resolve()) + "#sha256=" + manifest_sha
    workspace_id = stable_workspace_id("local", str(root))
    database = parent_ledger
    initialized = initialize(database, create=True)
    binding = register_workspace(database, provider="local", workspace_ref=str(root),
                                 binding={"research_state_database": str(database.resolve()),
                                          "evidence_store_database": str(evidence_path.resolve())})
    mandate_id = "legacy-mandate:" + hashlib.sha256((parent_id + "\n" + child_id + "\n" + manifest_sha).encode()).hexdigest()[:32]
    imported_mandate = import_legacy_mandate_offline(
        database, mandate_id=mandate_id, workspace_id=workspace_id,
        objective_ref=str(config.get("research_objective") or "Legacy scientific campaign continuation"),
        consent_ref=consent_ref,
        consent_provenance={"source_file": str(manifest.resolve()), "sha256": manifest_sha,
                            "authorization_text": config["authorization"],
                            "campaign_id": child_id, "parent_campaign_id": parent_id},
        scope={"allowed_sources": config.get("allowed_sources", []),
               "allowed_runners": config.get("allowed_runners", []),
               "campaign_configs_preserved": True,
               "dispatch_policy": "disabled_until_separately_authorized"},
        budget_limit=total, actor=actor,
    )
    recovery_findings = {}
    for campaign_id, ledger in ((parent_id, parent_ledger), (child_id, child_ledger)):
        run_root = (manifest.parent if campaign_id == child_id else ledger.parent)
        plan = recover_campaign(ledger, campaign_id, run_root, apply=False)
        recovery_findings[campaign_id] = [str(item) for item in plan.get("issues", [])]
        if plan.get("status") != "GO" and not recovery_findings[campaign_id]:
            recovery_findings[campaign_id] = ["Recovery proof incomplete; no legacy state changed"]
    parent_adoption = adopt_legacy_campaign(
        database, campaign_id=parent_id, mandate_id=mandate_id, parent_campaign_id=None,
        actor=actor, consent_ref=consent_ref, confirm_quiescent=True,
        recovery_findings=recovery_findings[parent_id],
    )
    child_adoption = adopt_legacy_campaign(
        database, campaign_id=child_id, mandate_id=mandate_id, parent_campaign_id=parent_id,
        actor=actor, consent_ref=consent_ref, confirm_quiescent=True,
        recovery_findings=recovery_findings[child_id],
    )
    return {"status": "IMPORTED_OFFLINE", "workspace_binding": binding,
            "research_state_schema": initialized, "mandate": imported_mandate,
            "campaigns": [parent_adoption, child_adoption],
            "budget": {"total": total, "parent_consumed": parent_adoption.get("charged_cost", parent_used),
                       "child_consumed": child_adoption.get("charged_cost", child_audit["requests_consumed"]),
                       "used": parent_used + child_audit["requests_consumed"],
                       "accounting_remaining": total - parent_used - child_audit["requests_consumed"],
                       "new_requests_authorized": False},
            "evidence_store": evidence_integrity, "recovery_findings": recovery_findings,
            "dispatch_allowed": False, "new_requests_authorized": False}
