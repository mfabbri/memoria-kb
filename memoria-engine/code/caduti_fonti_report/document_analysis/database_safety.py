"""Read-only integrity checks and verified SQLite online backups."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def _read_only(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise ValueError("Database source must be an existing file")
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)


def _snapshot(path: Path) -> dict:
    with closing(_read_only(path)) as db:
        integrity = [row[0] for row in db.execute("PRAGMA integrity_check")]
        foreign_keys = [list(row) for row in db.execute("PRAGMA foreign_key_check")]
        objects = [list(row) for row in db.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"
        )]
        counts = {}
        for kind, name, _, _ in objects:
            if kind == "table":
                quoted = '"' + name.replace('"', '""') + '"'
                counts[name] = db.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0]
    schema_sha256 = hashlib.sha256(json.dumps(objects, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    return {"integrity": integrity, "foreign_key_errors": foreign_keys,
            "schema_sha256": schema_sha256, "table_row_counts": counts,
            "ok": integrity == ["ok"] and not foreign_keys}


def integrity_check(database: Path) -> dict:
    """Inspect an existing database without creating or changing it."""
    report = _snapshot(database)
    report.update({"database": str(database.resolve()), "status": "PASS" if report["ok"] else "NO-GO"})
    return report


def verified_backup(database: Path, destination: Path, *, repository_root: Path) -> dict:
    """Create a new online backup and verify integrity, schema, counts and bytes."""
    source = database.resolve(strict=True)
    target = destination.resolve(strict=False)
    root = repository_root.resolve()
    if target == source:
        raise ValueError("Backup destination must differ from source")
    if target == root or root in target.parents:
        raise ValueError("Backup destination must be outside the repository")
    if not target.parent.is_dir():
        raise ValueError("Backup parent directory must already exist")
    if os.path.lexists(target):
        raise ValueError("Backup destination already exists")

    source_report = _snapshot(source)
    if not source_report["ok"]:
        raise ValueError("Source database integrity or foreign-key check failed")
    target.open("xb").close()
    try:
        with closing(_read_only(source)) as src, closing(sqlite3.connect(target, timeout=30)) as dst:
            src.backup(dst)
        backup_report = _snapshot(target)
        if not backup_report["ok"]:
            raise ValueError("Backup integrity or foreign-key check failed")
        comparable = ("schema_sha256", "table_row_counts")
        if any(source_report[key] != backup_report[key] for key in comparable):
            raise ValueError("Backup schema or table counts differ from source")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        return {"status": "VERIFIED", "source": str(source), "backup": str(target),
                "sha256": digest, "source_integrity": source_report,
                "backup_integrity": backup_report}
    except Exception:
        target.unlink(missing_ok=True)
        raise
