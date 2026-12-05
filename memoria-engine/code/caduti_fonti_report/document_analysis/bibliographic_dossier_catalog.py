"""Exact asset lookup of explicitly registered bibliographic decision archives."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .bibliographic_decision_archive import load_decision_archive, read_decision_archive

_APPLICATION_ID = 0x4D444F53


def _entry(path: Path) -> tuple[dict, dict, dict]:
    receipt, handoff, _manifest, provenance = load_decision_archive(path)
    request = handoff["acquisition_request"]
    entry = {"asset_id": request["asset_id"], "source_id": request["source_id"],
             "title": request["title"], "archive_path": str(path.resolve()),
             "archive_sha256": provenance["archive_sha256"], "receipt_sha256": receipt["receipt_sha256"],
             "decision": receipt["decision"], "expires_at": receipt["expires_at"],
             "source_document_id": None, "review_status": "unreviewed", "claim_eligible": False}
    return entry, receipt, handoff


def _check_database(connection: sqlite3.Connection) -> None:
    if connection.execute("PRAGMA application_id").fetchone()[0] != _APPLICATION_ID:
        raise ValueError("A dedicated bibliographic dossier catalog is required")


def register_dossier(path: Path, catalog: Path) -> dict:
    """Verify the complete archive and register immutable metadata in a dedicated index."""
    entry, _receipt, _handoff = _entry(path)
    encoded = json.dumps(entry, ensure_ascii=False, sort_keys=True)
    catalog.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(catalog, timeout=10)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        application = connection.execute("PRAGMA application_id").fetchone()[0]
        tables = connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        if application == 0 and not tables:
            connection.execute(f"PRAGMA application_id={_APPLICATION_ID}")
            connection.execute("CREATE TABLE dossier_archives (archive_sha256 TEXT PRIMARY KEY, "
                               "asset_id TEXT NOT NULL, entry_json TEXT NOT NULL)")
            connection.execute("CREATE INDEX dossier_asset ON dossier_archives(asset_id)")
        _check_database(connection)
        existing = connection.execute("SELECT entry_json FROM dossier_archives WHERE archive_sha256=?",
                                      (entry["archive_sha256"],)).fetchone()
        if existing and existing[0] != encoded:
            raise ValueError("Archive digest already registered with different metadata")
        connection.execute("INSERT OR IGNORE INTO dossier_archives VALUES (?,?,?)",
                           (entry["archive_sha256"], entry["asset_id"], encoded))
    return {"type": "BibliographicDossierRegistration", "status": "already_registered" if existing else "registered",
            "catalog": str(catalog.resolve()), "entry": entry, "network_used": False}


def _entries(catalog: Path, asset_id: str | None = None) -> list[dict]:
    with closing(sqlite3.connect(catalog.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        _check_database(connection)
        query = "SELECT asset_id, archive_sha256, entry_json FROM dossier_archives"
        parameters = ()
        if asset_id is not None:
            query += " WHERE asset_id=?"
            parameters = (asset_id,)
        rows = connection.execute(query + " ORDER BY asset_id, archive_sha256", parameters).fetchall()
    entries = []
    for asset, digest, raw in rows:
        entry = json.loads(raw)
        if (not isinstance(entry, dict) or entry.get("asset_id") != asset or entry.get("archive_sha256") != digest
                or entry.get("review_status") != "unreviewed" or entry.get("claim_eligible") is not False
                or entry.get("source_document_id") is not None):
            raise ValueError("Dossier catalog metadata mismatch")
        entries.append(entry)
    return entries


def list_dossiers(catalog: Path, asset_id: str | None = None) -> dict:
    """Expose registered snapshots and their current envelope availability."""
    entries = _entries(catalog, asset_id)
    items = []
    for entry in entries:
        try:
            archive = read_decision_archive(Path(entry["archive_path"]))
            state = "envelope_matches" if archive["archive_sha256"] == entry["archive_sha256"] else "changed"
        except FileNotFoundError:
            state = "missing"
        except (OSError, ValueError, KeyError, TypeError):
            state = "unreadable_or_invalid"
        items.append({**entry, "availability": state, "metadata_status": "registered_snapshot"})
    return {"type": "BibliographicDossierList", "catalog": str(catalog.resolve()),
            "count": len(items), "items": items, "network_used": False}


def _selection(catalog: Path, asset_id: str, archive_sha256: str | None) -> tuple[dict, dict, dict]:
    if not isinstance(asset_id, str) or not asset_id.strip():
        raise ValueError("An exact asset_id is required")
    entries = _entries(catalog, asset_id)
    if archive_sha256 is not None:
        entries = [entry for entry in entries if entry["archive_sha256"] == archive_sha256]
    if not entries:
        raise ValueError("No dossier registered for the exact selection")
    if len(entries) != 1:
        raise ValueError("Multiple dossiers match asset_id; select --archive-sha256 from dossier-list")
    registered = entries[0]
    actual, receipt, handoff = _entry(Path(registered["archive_path"]))
    if actual != registered:
        raise ValueError("Selected dossier changed since registration")
    return actual, receipt, handoff


def select_dossier(catalog: Path, asset_id: str, archive_sha256: str | None = None) -> dict:
    """Resolve one exact, freshly verified archive for an existing consumer."""
    return _selection(catalog, asset_id, archive_sha256)[0]


def show_dossier(catalog: Path, asset_id: str, archive_sha256: str | None = None) -> dict:
    entry, receipt, handoff = _selection(catalog, asset_id, archive_sha256)
    result = {"type": "BibliographicDossierDetail", "entry": entry,
            "reviewer_id": receipt["reviewer_id"], "reviewer_identity_authenticated": False,
            "reviewer_note": receipt["note"], "decision_at": receipt["decision_at"],
            "review_questions": handoff["review_questions"],
            "original_sha256": handoff["original_sha256"],
            "original_handoff_sha256": receipt["handoff_sha256"],
            "effective_handoff_sha256": handoff["handoff_sha256"],
            "source_document_id": None, "confidence": "unassessed",
            "review_status": "unreviewed", "claim_eligible": False, "network_used": False}
    for key in ("independent_edition_records", "supplied_independent_record"):
        if key in handoff:
            result[key] = handoff[key]
    return result
