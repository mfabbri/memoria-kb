"""Read-only integrity checks and verified SQLite online backups."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from .research_state import read_workspace_binding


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


def _quoted(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _tables(db: sqlite3.Connection) -> dict[str, list]:
    names = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
    return {name: db.execute(f"PRAGMA table_info({_quoted(name)})").fetchall() for (name,) in names.fetchall()}


def _typed_rows(db: sqlite3.Connection, select: str) -> list[tuple]:
    # SQLite keeps 1 and 1.0 apart; Python equality does not.
    return [tuple((type(value).__name__, value) for value in row) for row in db.execute(select)]


def compare_databases(database: Path, candidate: Path) -> dict:
    """Tell whether every row of the candidate is in the database, unchanged; change no database.

    Whole rows are matched, counting repetitions and value types; only an AUTOINCREMENT id is
    ignored. Columns and rows that only the database has are not differences: the question is what
    would be lost without the candidate. A primary key only says whether an unmatched row is a
    different version of one the database has ("changed") or absent ("missing").
    """
    if database.resolve() == candidate.resolve():
        raise ValueError("Compare two different database files")
    tables = {}
    with closing(_read_only(database)) as main, closing(_read_only(candidate)) as other:
        for db in (main, other):
            if [row[0] for row in db.execute("PRAGMA integrity_check")] != ["ok"]:
                raise ValueError("Integrity check failed")
        current = _tables(main)
        for name, info in _tables(other).items():
            sql = other.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()[0]
            keys = [row[1] for row in info if row[5]]
            key = keys[0] if len(keys) == 1 else None
            if key and "AUTOINCREMENT" in sql.upper():
                columns, key = [row[1] for row in info if row[1] != key], None
            else:
                columns = [row[1] for row in info]
                if key:
                    columns.sort(key=lambda column: column != key)
            select = f"SELECT {','.join(map(_quoted, columns))} FROM {_quoted(name)}"
            rows = _typed_rows(other, select)
            known = {row[1] for row in current.get(name, [])}
            missing_columns = sorted(set(columns) - known)
            report = {"rows": len(rows), "missing": 0, "changed": 0}
            if missing_columns and name in current:
                report["columns_missing_in_database"] = missing_columns
            present = _typed_rows(main, select) if name in current and not missing_columns else []
            unmatched = list((Counter(rows) - Counter(present)).elements())
            by_key = {row[0]: row for row in present} if key else {}
            changed = [row for row in unmatched if key and row[0] in by_key and row[0][1] is not None]
            report["changed"], report["missing"] = len(changed), len(unmatched) - len(changed)
            if key:
                absent = sorted(str(row[0][1]) for row in unmatched if row not in changed)
                if absent:
                    report["missing_examples"] = absent[:10]
                if changed:
                    report["changed_columns"] = sorted(
                        {c for row in changed for c, x, y in zip(columns, row, by_key[row[0]], strict=True) if x != y})
                    report["changed_examples"] = sorted(str(row[0][1]) for row in changed)[:10]
            tables[name] = report
    contained = not any(t["missing"] or t["changed"] for t in tables.values())
    return {"status": "CONTAINED" if contained else "NOT_CONTAINED", "database": str(database.resolve()),
            "candidate": str(candidate.resolve()), "tables": tables}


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


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def workspace_snapshot(data_root: Path, destination: Path, *, repository_root: Path,
                       now: datetime | None = None) -> dict:
    """Copy what cannot be rebuilt (evidence, research ledger, profiles) and verify every copy.

    The copy lands in a new timestamped folder and takes its final name only after all checks.
    """
    root = Path(data_root).resolve(strict=True)
    target_parent = Path(destination).resolve(strict=False)
    if target_parent == root or root in target_parent.parents:
        raise ValueError("Snapshot destination must be outside the data root")
    repository = repository_root.resolve()
    if target_parent == repository or repository in target_parent.parents:
        raise ValueError("Snapshot destination must be outside the repository")
    binding_file = root / ".memoria-workspace-binding.json"
    binding = read_workspace_binding(binding_file, provider="local", workspace_ref=str(root))
    if not binding:
        raise ValueError("Workspace database binding is missing")
    databases = {}
    for name, key in (("evidence.sqlite", "evidence_store_database"),
                      ("research-ledger.sqlite", "research_state_database")):
        if not isinstance(binding.get(key), str):
            raise ValueError(f"Workspace binding has no {key}")
        databases[name] = Path(binding[key])
    profiles = root / "ricerche" / "person_profiles"
    profile_files = sorted(item for item in profiles.rglob("*") if item.is_file())
    if not profile_files:
        raise ValueError("Person profiles are missing")
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%d-%H%M%S")
    final = target_parent / f"memoria-{stamp}"
    partial = target_parent / f"memoria-{stamp}.partial"
    if os.path.lexists(final) or os.path.lexists(partial):
        raise ValueError("Snapshot folder already exists")
    target_parent.mkdir(parents=True, exist_ok=True)
    partial.mkdir()
    try:
        files = {}
        for name, source in databases.items():
            files[name] = verified_backup(source, partial / name, repository_root=repository)["sha256"]
        for source in [binding_file, *profile_files]:
            relative = (source.relative_to(profiles.parent) if source != binding_file else Path(source.name))
            copy = partial / relative
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, copy)
            digest = _file_sha256(copy)
            if digest != _file_sha256(source):
                raise ValueError(f"Copy differs from source: {relative.as_posix()}")
            if copy.suffix in {".json", ".jsonld"}:
                json.loads(copy.read_text(encoding="utf-8-sig"))
            files[relative.as_posix()] = digest
        manifest = {"schema_version": 1, "created_at": stamp, "data_root": str(root), "sha256": files}
        (partial / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        partial.rename(final)
    except Exception:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    return {"status": "VERIFIED", "snapshot": str(final), "files": len(files),
            "profiles": len(profile_files), "manifest": str(final / "manifest.json")}
