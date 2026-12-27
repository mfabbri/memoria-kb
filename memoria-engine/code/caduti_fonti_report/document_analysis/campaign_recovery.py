"""Offline inspection and conservative recovery of cumulative campaign ledgers."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from .bibliographic_discovery import _digest, _dispatch_keys, bounded_runner_cost


def _read_connection(path: Path):
    if not path.is_file():
        raise ValueError("Existing campaign ledger required")
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)


def _rows(db, table: str, columns: str, campaign_id: str):
    # Table/column names are fixed by the callers, never supplied by CLI input.
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
        return []
    return list(db.execute(f"SELECT {columns} FROM {table} WHERE campaign_id=?", (campaign_id,)))


def inspect_campaign(path: Path, campaign_id: str | None = None) -> dict:
    """Read one SQLite snapshot. Never create or modify a ledger."""
    issues = []
    with closing(_read_connection(path)) as db:
        db.execute("BEGIN")
        integrity = [row[0] for row in db.execute("PRAGMA integrity_check")]
        foreign_keys = [list(row) for row in db.execute("PRAGMA foreign_key_check")]
        if integrity != ["ok"] or foreign_keys:
            return {"campaign_id": campaign_id, "integrity": integrity,
                    "foreign_key_errors": foreign_keys, "issues": ["SQLite integrity failed"],
                    "status": "NO-GO", "execution_allowed": False}
        if campaign_id is None:
            candidates = [item[0] for item in db.execute("SELECT id FROM campaigns ORDER BY id")]
            if len(candidates) != 1:
                raise ValueError("Campaign ID is ambiguous or missing")
            campaign_id = candidates[0]
        row = db.execute(
            "SELECT c.config_hash,m.payload,m.max_attempts FROM campaigns c "
            "JOIN campaign_mandates m ON m.campaign_id=c.id WHERE c.id=?", (campaign_id,)
        ).fetchone()
        if row is None:
            raise ValueError("Unknown campaign or missing mandate")
        config = json.loads(row[1])
        if _digest(config) != row[0]:
            issues.append("Mandate digest mismatch")
        limit = config.get("max_requests")
        if type(limit) is not int or limit < 0:
            issues.append("Invalid request limit")
        attempts = dict(db.execute("SELECT attempt_id,status FROM attempts WHERE campaign_id=?", (campaign_id,)))
        requests = _rows(db, "requests", "request_id,attempt_id", campaign_id)
        keys = _rows(db, "dispatch_keys", "resource_key,attempt_id", campaign_id)
        dispatches = dict(_rows(db, "campaign_dispatches", "attempt_id,payload", campaign_id))
        memory = db.execute("SELECT digest,payload FROM campaign_memory WHERE campaign_id=?", (campaign_id,)).fetchone()
        if not memory or _digest(json.loads(memory[1])) != memory[0] or json.loads(memory[1]).get("config_sha256") != row[0]:
            issues.append("Memory checkpoint digest or mandate mismatch")
        versions = _rows(db, "campaign_memory_versions", "digest,payload", campaign_id)
        if not memory or not any(digest == memory[0] for digest, _ in versions):
            issues.append("Current checkpoint missing from version history")
        for digest, payload in versions:
            snapshot = json.loads(payload)
            if _digest(snapshot) != digest or snapshot.get("config_sha256") != row[0]:
                issues.append("Checkpoint version digest or mandate mismatch")
        if any(s not in {"reserved", "completed", "failed", "cancelled", "indeterminate"} for s in attempts.values()):
            issues.append("Unknown attempt state")
        if any(a not in attempts for a in dispatches):
            issues.append("Dispatch without attempt")
        for request_id, attempt in requests:
            if attempt not in attempts or attempt not in dispatches and attempt not in config.get("dispatches", {}):
                issues.append("Request without registered dispatch: " + request_id)
        for attempt in {a for _, a in requests}:
            ids = [r for r, a in requests if a == attempt]
            approved = json.loads(dispatches[attempt]) if attempt in dispatches else config.get("dispatches", {}).get(attempt, {})
            cost = approved.get("max_cost")
            prefixes = {r.rsplit(":", 1)[0] for r in ids}
            if (type(cost) is not int or cost < 1 or len(ids) != cost or len(prefixes) != 1
                    or not all(re.fullmatch(r"dispatch:[0-9a-f]{64}:[0-9]+", r) for r in ids)
                    or set(ids) != {next(iter(prefixes)) + ":" + str(i) for i in range(len(ids))}
                    or not any(a == attempt for _, a in keys)):
                issues.append("Incomplete or inconsistent reservation: " + attempt)
        for key, attempt in keys:
            if attempt not in attempts or not any(a == attempt for _, a in requests):
                issues.append("Resource key without charged attempt: " + key)
        if type(limit) is int and len(requests) > limit:
            issues.append("Request budget exceeded")
        db.rollback()
    return {"campaign_id": campaign_id, "integrity": integrity, "foreign_key_errors": foreign_keys,
            "parent_campaign_id": config.get("parent_campaign_id"),
            "config_sha256": row[0], "max_requests": limit, "requests_consumed": len(requests),
            "requests_remaining": limit - len(requests) if type(limit) is int else None,
            "requests_by_attempt": {attempt: sum(1 for _, owner in requests if owner == attempt)
                                    for attempt in sorted(attempts)},
            "memory_checkpoint_sha256": memory[0] if memory else None,
            "checkpoint_versions": len(versions),
            "attempts": attempts, "issues": issues, "status": "NO-GO" if issues else "INSPECTED",
            "execution_allowed": False}


def read_campaign_checkpoint(path: Path, campaign_id: str) -> dict:
    """Return the verified current scientific checkpoint without changing the ledger."""
    audit = inspect_campaign(path, campaign_id)
    if audit.get("status") != "INSPECTED":
        return {**audit, "status": "NO-GO"}
    with closing(_read_connection(path)) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT payload FROM campaign_memory WHERE campaign_id=?", (campaign_id,)).fetchone()
        db.rollback()
    if not row or _digest(json.loads(row[0])) != audit.get("memory_checkpoint_sha256"):
        return {**audit, "status": "NO-GO", "issues": ["Scientific checkpoint missing"]}
    return {**audit, "memory_checkpoint": json.loads(row[0])}


def inspect_campaigns(path: Path) -> list[dict]:
    """Inspect every persisted campaign identity in one existing ledger."""
    with closing(_read_connection(path)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='campaigns'").fetchone():
            raise ValueError("Campaign table missing")
        campaign_ids = [row[0] for row in db.execute("SELECT id FROM campaigns ORDER BY id")]
    return [inspect_campaign(path, campaign_id) for campaign_id in campaign_ids]


def inspect_title_search(path: Path) -> dict:
    """Read and validate the native request counters in one title-search ledger."""
    with closing(_read_connection(path)) as db:
        db.execute("BEGIN")
        integrity = [row[0] for row in db.execute("PRAGMA integrity_check")]
        if integrity != ["ok"]:
            return {"status": "NO-GO", "issues": ["SQLite integrity failed"],
                    "execution_allowed": False}
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"config", "calls", "attempts"}.issubset(tables):
            return {"status": "NO-GO", "issues": ["Title-search ledger schema missing"],
                    "execution_allowed": False}
        config_row = db.execute("SELECT body FROM config").fetchone()
        if not config_row:
            return {"status": "NO-GO", "issues": ["Title-search config missing"],
                    "execution_allowed": False}
        config = json.loads(config_row[0])
        limit = config.get("max_requests")
        consumed = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
        attempts = db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
        issues = []
        if type(limit) is not int or limit < 0 or consumed > limit:
            issues.append("Request budget invalid or exceeded")
        if attempts < consumed:
            issues.append("Transport attempt count below charged calls")
    return {"status": "NO-GO" if issues else "INSPECTED", "integrity": integrity,
            "max_requests": limit, "requests_consumed": consumed,
            "requests_remaining": limit - consumed if type(limit) is int else None,
            "transport_attempts": attempts, "issues": issues, "execution_allowed": False}


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _title_proof(report_path: Path, config: dict) -> list[Path]:
    report = _json(report_path)
    ledger = report_path.with_name("title-search.sqlite")
    if report.get("config") != config or report.get("config_sha256") != _digest(config):
        raise ValueError("Title report configuration mismatch")
    with closing(_read_connection(ledger)) as db:
        db.execute("BEGIN")
        if [r[0] for r in db.execute("PRAGMA integrity_check")] != ["ok"]:
            raise ValueError("Title ledger integrity failed")
        if json.loads(db.execute("SELECT body FROM config").fetchone()[0]) != config:
            raise ValueError("Title ledger configuration mismatch")
        calls = dict(db.execute("SELECT key,outcome FROM calls"))
        count = db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
        if (report["metrics"]["requests"] != len(calls) or
                report["metrics"]["transport_attempts"] != count or count > config["max_requests"]):
            raise ValueError("Title ledger counters mismatch")
        outcomes = report["search_outcomes"] + report["metadata_outcomes"]
        if len(outcomes) != len(calls):
            raise ValueError("Title ledger outcomes mismatch")
        for outcome in outcomes:
            key = outcome["request_key"]
            saved = json.loads(calls[key]) if calls.get(key) else None
            if not saved or any(outcome.get(k) != v for k, v in saved.items()):
                raise ValueError("Title ledger outcome mismatch")
            if saved.get("status") == "completed":
                cached = db.execute("SELECT body,sha256 FROM cache WHERE key=?", (key,)).fetchone()
                if not cached or _digest(json.loads(cached[0])) != cached[1] or cached[1] != saved.get("response_sha256"):
                    raise ValueError("Title response digest mismatch")
    return [report_path, ledger]


def _sbn_proof(config_path: Path, config: dict) -> list[Path]:
    from .bibliographic_z3950 import _json_hash, _validate
    _validate(config)
    report_path = config_path.with_name("z3950-report.json")
    ledger_path = config_path.with_name("z3950-ledger.json")
    report, ledger = _json(report_path), _json(ledger_path)
    digest = _json_hash(config)
    bound = 3 + config["max_records"]
    if (report.get("type") != "Z3950BibliographicSearchReport" or
            ledger.get("type") != "Z3950AccessLedger" or
            report.get("config_sha256") != digest or ledger.get("config_sha256") != digest or
            report.get("query") != config["query"] or report.get("requests") != bound or
            ledger.get("operation_upper_bound") != bound or
            report.get("status") != "completed" or len(ledger.get("attempts", [])) != 1 or
            ledger["attempts"][0].get("status") != "completed" or
            ledger.get("records_read") != report.get("records_read")):
        raise ValueError("SBN report/ledger mismatch")
    records = report.get("records", [])
    start = config.get("start_index", 0)
    if len(records) != report.get("records_read") or len(records) != min(max(0, report["record_count"] - start), config["max_records"]):
        raise ValueError("SBN record count mismatch")
    for i, record in enumerate(records, start):
        if record.get("index") != i or hashlib.sha256(record["text"].encode()).hexdigest() != record.get("sha256"):
            raise ValueError("SBN record digest mismatch")
    return [config_path, report_path, ledger_path]


def _proofs(root: Path, runner: str, payload: dict) -> list[Path]:
    """Find only locally bound runner receipts. Never call a runner."""
    digest = _digest(payload)
    found = []
    for child in root.iterdir():
        if not child.is_dir():
            continue
        if runner == "z3950-search":
            config = child / "z3950-config.json"
            if config.is_file() and _digest(_json(config)) == digest:
                found.append(_sbn_proof(config, payload))
        elif runner == "bnf-search":
            config = child / "bnf-config.json"
            if config.is_file() and _digest(_json(config)) == digest:
                from .bibliographic_bnf import audit_bnf_run
                audit_bnf_run({"run_dir": str(child)})
                if _json(child / "bnf-report.json").get("status") == "completed":
                    found.append([config, child / "bnf-report.json", child / "bnf-ledger.json",
                                  child / "bnf-response.xml"])
        elif runner in {"archive-title-search", "google-books-search"}:
            report = child / "title-search-report.json"
            if report.is_file() and _json(report).get("config_sha256") == digest:
                if _json(report).get("status") == "completed":
                    found.append(_title_proof(report, payload))
    if runner == "sources-consult":
        for candidate in root.glob("*.json"):
            if candidate.stat().st_size > 16_000_000:
                continue
            try:
                result = _json(candidate)
            except (ValueError, UnicodeError):
                continue
            if not isinstance(result, dict) or not isinstance(result.get("results"), list) or not result.get("ledger"):
                continue
            ledger_ref = Path(result["ledger"])
            ledger = ledger_ref.resolve()
            if ledger.parent != root or not ledger.is_file():
                # Verified offline copies preserve the original receipt path. Rebind
                # only to an adjacent copied ledger, then validate its plan and rows.
                copied_ledger = root / ledger_ref.name
                if not copied_ledger.is_file():
                    continue
                ledger = copied_ledger.resolve()
            saved = _json(ledger)
            if saved.get("plan_sha256") != digest:
                continue
            items = payload.get("items", [])
            rows = result["results"]
            if result.get("status") != "completed" or len(rows) != len(items):
                raise ValueError("Consultation result incomplete")
            for item, row in zip(items, rows, strict=True):
                if (row.get("source_id") != item.get("source_id") or row.get("url") != item.get("url")
                        or row.get("status") != "success"
                        or hashlib.sha256(row["content"].encode()).hexdigest() != row.get("content_sha256")
                        or not any(a.get("url") == row["url"] and a.get("source_id") == row["source_id"]
                                   and a.get("status") == "success" and a.get("content_sha256") == row["content_sha256"]
                                   for a in saved["attempts"])):
                    raise ValueError("Consultation content/ledger mismatch")
            found.append([candidate, ledger])
    if len(found) > 1:
        raise ValueError("Ambiguous runner reports")
    return found[0] if found else []


def _plan(path: Path, campaign_id: str, root: Path) -> dict:
    audit = inspect_campaign(path, campaign_id)
    if audit["status"] == "NO-GO":
        return {**audit, "status": "NO-GO"}
    root = root.resolve(strict=True)
    with closing(_read_connection(path)) as db:
        db.execute("BEGIN")
        config = json.loads(db.execute("SELECT payload FROM campaign_mandates WHERE campaign_id=?", (campaign_id,)).fetchone()[0])
        registered = dict(_rows(db, "campaign_dispatches", "attempt_id,payload", campaign_id))
        requests = _rows(db, "requests", "request_id,attempt_id", campaign_id)
        keys = dict(_rows(db, "dispatch_keys", "resource_key,attempt_id", campaign_id))
    candidates, candidate_paths = {}, {}
    for file in root.glob("*.json"):
        if file.stat().st_size > 16_000_000:
            continue
        try:
            value = _json(file)
            if isinstance(value, dict):
                candidates[_digest(value)] = value
                candidate_paths[_digest(value)] = file
        except (ValueError, UnicodeError):
            continue
    for pattern in ("*/z3950-config.json", "*/bnf-config.json", "*/title-search-report.json"):
        for file in root.glob(pattern):
            value = _json(file)
            if file.name == "title-search-report.json":
                value = value.get("config", {})
            candidates[_digest(value)] = value
            candidate_paths[_digest(value)] = file
    decisions, artifacts, issues = {}, set(), []
    # Preserve the campaign's original plans, reports and notes alongside runner receipts.
    artifacts.update(p for p in root.iterdir() if p.is_file() and p.suffix.lower() in {".json", ".md"})
    for attempt, status in audit["attempts"].items():
        charged = [r for r, a in requests if a == attempt]
        if not charged:
            decisions[attempt] = {"status": status, "charged": 0, "decision": "no_dispatch_reservation"}
            continue
        approved = json.loads(registered[attempt]) if attempt in registered else config.get("dispatches", {}).get(attempt, {})
        payload = candidates.get(approved.get("payload_sha256"))
        if not payload:
            issues.append("Missing dispatch payload: " + attempt)
            continue
        runner, cost = approved.get("runner"), approved.get("max_cost")
        prefix = "dispatch:" + _digest([runner, payload]) + ":"
        if (type(cost) is not int or cost != bounded_runner_cost(runner, payload) or len(charged) != cost or
                set(charged) != {prefix + str(i) for i in range(cost)} or
                {key for key, owner in keys.items() if owner == attempt} != set(_dispatch_keys(runner, payload))):
            issues.append("Reservation/key mismatch: " + attempt)
            continue
        artifacts.add(candidate_paths[approved["payload_sha256"]])
        proof = _proofs(root, runner, payload)
        artifacts.update(proof)
        if status == "completed" and not proof:
            issues.append("Completed dispatch without verified report: " + attempt)
        target = ("completed" if proof else "indeterminate") if status == "reserved" else status
        decisions[attempt] = {"status": status, "charged": len(charged), "decision": target,
                              "proof": [str(p.relative_to(root)) for p in proof]}
    return {"campaign_id": campaign_id, "status": "NO-GO" if issues else "GO",
            "integrity": audit["integrity"], "requests_consumed": audit["requests_consumed"],
            "requests_remaining": audit["requests_remaining"], "decisions": decisions,
            "issues": issues, "artifacts": sorted(str(p.relative_to(root)) for p in artifacts),
            "execution_allowed": False}


def _backup(path: Path, root: Path, destination: Path, plan: dict) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    # A SQLite backup is consistent even when the source uses a journal.
    with closing(_read_connection(path)) as source, closing(sqlite3.connect(destination / "ledger.sqlite")) as target:
        source.backup(target)
    with closing(_read_connection(destination / "ledger.sqlite")) as check:
        if [r[0] for r in check.execute("PRAGMA integrity_check")] != ["ok"]:
            raise ValueError("Ledger backup integrity failed")
    manifest = {"ledger_sha256": _sha(destination / "ledger.sqlite"), "artifacts": {}}
    for name in plan["artifacts"]:
        source = (root / name).resolve(strict=True)
        source.relative_to(root)
        target = destination / "artifacts" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.name == "title-search.sqlite":
            with closing(_read_connection(source)) as src, closing(sqlite3.connect(target)) as dst:
                src.backup(dst)
        else:
            before = _sha(source)
            shutil.copy2(source, target)
            if _sha(target) != before or _sha(source) != before:
                raise ValueError("Artifact changed during backup: " + name)
        manifest["artifacts"][name] = _sha(target)
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def recover_campaign(path: Path, campaign_id: str, run_root: Path, *,
                     backup_dir: Path | None = None, apply: bool = False,
                     confirm_quiescent: bool = False) -> dict:
    """Plan offline; apply only under an exclusive writer reservation and verified backup."""
    plan = _plan(path, campaign_id, run_root)
    if not apply or plan["status"] != "GO":
        return {**plan, "applied": False}
    if not confirm_quiescent or backup_dir is None:
        raise ValueError("Apply requires --confirm-quiescent and a new --backup-dir")
    root, destination = run_root.resolve(), backup_dir.resolve()
    if destination.is_relative_to(root):
        raise ValueError("Backup must be outside the run root")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=10,
                                 isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        current = _plan(path, campaign_id, root)
        if current != plan:
            raise ValueError("Ledger or artifacts changed during recovery")
        changes = {a: d["decision"] for a, d in plan["decisions"].items()
                   if d["status"] == "reserved" and d["decision"] in {"completed", "indeterminate"}}
        if not changes:
            db.rollback()
            return {**plan, "applied": False, "reason": "already_reconciled"}
        if destination.exists():
            raise ValueError("Backup must be a new directory")
        _backup(path, root, destination, plan)
        db.execute("CREATE TABLE IF NOT EXISTS campaign_recovery_events "
                   "(campaign_id TEXT, event_id TEXT, payload TEXT NOT NULL, PRIMARY KEY(campaign_id,event_id))")
        event = {"decisions": changes, "backup_manifest_sha256": _sha(destination / "manifest.json"),
                 "plan_sha256": _digest(plan), "at": datetime.now(UTC).isoformat()}
        for attempt, status in changes.items():
            changed = db.execute("UPDATE attempts SET status=? WHERE campaign_id=? AND attempt_id=? AND status='reserved'",
                                 (status, campaign_id, attempt)).rowcount
            if changed != 1:
                raise ValueError("Concurrent attempt transition")
        db.execute("INSERT INTO campaign_recovery_events VALUES (?,?,?)",
                   (campaign_id, _digest(event), json.dumps(event, sort_keys=True)))
        db.commit()
    return {**plan, "applied": True, "changes": changes, "backup_dir": str(destination),
            "execution_allowed": False}
