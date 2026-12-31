"""CLI registration for conservative SQLite integrity and backup commands."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


def _integrity(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.database_safety import integrity_check

    try:
        report = integrity_check(args.database)
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(json.dumps({"status": "NO-GO", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 2


def _compare(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.database_safety import compare_databases

    try:
        report = compare_databases(args.database, args.candidate)
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(json.dumps({"status": "NO-GO", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "CONTAINED" else 1


def _backup(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.database_safety import verified_backup

    repository_root = Path(__file__).resolve().parents[3]
    try:
        report = verified_backup(args.database, args.destination, repository_root=repository_root)
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(json.dumps({"status": "NO-GO", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _snapshot_workspace(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.database_safety import workspace_snapshot
    from caduti_fonti_report.workspace_resolver import resolve_data_root

    repository_root = Path(__file__).resolve().parents[3]
    try:
        report = workspace_snapshot(resolve_data_root().path, args.destination, repository_root=repository_root)
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(json.dumps({"status": "NO-GO", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def register_database_group(subparsers: argparse._SubParsersAction) -> None:
    database = subparsers.add_parser("database", help="Verifiche conservative dello store SQLite.")
    commands = database.add_subparsers(dest="database_command", required=True)
    integrity = commands.add_parser("integrity", help="Verifica integrità e foreign key senza scrivere.")
    integrity.add_argument("--database", required=True, type=Path)
    integrity.set_defaults(handler=_integrity)
    compare = commands.add_parser(
        "compare", help="Dice se ogni riga di una copia è anche nel database, senza scrivere.")
    compare.add_argument("--database", required=True, type=Path, help="Database di riferimento.")
    compare.add_argument("--candidate", required=True, type=Path, help="Copia da confrontare.")
    compare.set_defaults(handler=_compare)
    backup = commands.add_parser("backup", help="Crea un nuovo backup online SQLite e lo verifica.")
    backup.add_argument("--database", required=True, type=Path)
    backup.add_argument("--destination", required=True, type=Path)
    backup.set_defaults(handler=_backup)
    snapshot = commands.add_parser(
        "snapshot", help="Copia verificata di evidenze, registro di ricerca e profili del workspace.")
    snapshot.add_argument("--destination", required=True, type=Path,
                          help="Cartella fuori dal data root e dal repository.")
    snapshot.set_defaults(handler=_snapshot_workspace)
