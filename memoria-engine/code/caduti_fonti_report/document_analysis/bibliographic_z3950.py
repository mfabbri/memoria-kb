"""Bounded OPAC SBN Z39.50 search with an immutable attempt boundary."""

from __future__ import annotations

import hashlib
import json
import re
import socket
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path


class Z3950PhaseError(Exception):
    def __init__(self, phase: str, cause: Exception):
        self.phase = phase
        self.cause_type = type(cause).__name__
        super().__init__(f"{phase}: {cause}")


def _json_hash(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _validate(config: dict) -> None:
    query = config.get("query")
    start_index = config.get("start_index", 0)
    if (config.get("authorized") is not True or config.get("source_id") != "opac_sbn"
            or config.get("host") != "opac.sbn.it" or config.get("port") not in (2100, 3950)
            or config.get("database") != "nopac" or config.get("record_syntax") != "SUTRS"
            or config.get("query_type") != "CCL" or config.get("max_requests") != 1
            or type(config.get("max_records")) is not int
            or not 1 <= config["max_records"] <= 10 or not isinstance(query, str)
            or type(start_index) is not int or not 0 <= start_index <= 100
            or not re.fullmatch(r'ti="[^"\r\n\x00-\x1f]{3,180}"', query)
            or not isinstance(config.get("timeout_seconds"), int)
            or not 1 <= config["timeout_seconds"] <= 30):
        raise ValueError("Invalid bounded OPAC SBN Z39.50 configuration")


def _fetch(config: dict) -> dict:
    try:
        from PyZ3950 import zoom
    except ImportError as exc:
        raise ValueError("Z39.50 client missing; run tools/install_z3950_client.py") from exc
    old_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(config["timeout_seconds"])
    conn = None
    phase = "initialize"
    try:
        conn = zoom.Connection(config["host"], config["port"])
        conn.databaseName = config["database"]
        conn.preferredRecordSyntax = config["record_syntax"]
        conn.presentChunk = 1
        phase = "search"
        result = conn.search(zoom.Query(config["query_type"], config["query"]))
        total = len(result)
        start = config.get("start_index", 0)
        phase = "present"
        records = [str(result[index]) for index in range(start, min(total, start + config["max_records"]))]
        return {"record_count": total, "records": records}
    except Exception as exc:
        raise Z3950PhaseError(phase, exc) from exc
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        socket.setdefaulttimeout(old_timeout)


def run_z3950_search(config: dict, run_dir: Path, *, fetch: Callable[[dict], dict] = _fetch) -> dict:
    """Keep the native search ledger and bound all outgoing protocol operations."""
    _validate(config)
    run_dir.mkdir(parents=True, exist_ok=True)
    report_path = run_dir / "z3950-report.json"
    ledger_path = run_dir / "z3950-ledger.json"
    digest = _json_hash(config)
    start_index = config.get("start_index", 0)
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if not ledger_path.is_file():
            raise ValueError("Existing Z39.50 report/config mismatch")
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        if (report.get("config_sha256") != digest or ledger.get("config_sha256") != digest
                or ledger.get("source_id") != "opac_sbn"
                or ledger.get("max_requests") != 1 or ledger.get("max_records") != config["max_records"]
                or ledger.get("start_index", 0) != start_index
                or len(ledger.get("attempts", [])) != 1
                or ledger["attempts"][0].get("status") != report.get("status")
                or ledger.get("records_read") != report.get("records_read")):
            raise ValueError("Existing Z39.50 report/config mismatch")
        return report
    if ledger_path.exists():
        raise ValueError("Previous Z39.50 attempt has no report; no automatic retry")
    (run_dir / "z3950-config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    ledger = {"type": "Z3950AccessLedger", "source_id": "opac_sbn", "config_sha256": digest,
              "attempts": [{"attempt": 1, "at": datetime.now(UTC).isoformat(), "status": "dispatched"}],
              "max_requests": 1, "max_records": config["max_records"],
              "operation_upper_bound": 3 + config["max_records"],
              "operation_bound_basis": "init + search + at most one present per record + close",
              "max_present_operations": config["max_records"],
              "further_attempts_authorized": False}
    ledger["start_index"] = start_index
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {"type": "Z3950BibliographicSearchReport", "source_id": "opac_sbn",
              "config_sha256": digest, "query": config["query"], "requests": 3 + config["max_records"],
              "search_requests": 1, "request_scope": "conservative_protocol_upper_bound",
              "operation_upper_bound": 3 + config["max_records"],
              "max_present_operations": config["max_records"],
              "record_count": None, "records_read": 0, "record": None, "records": [],
              "start_index": start_index,
              "source_document_id": None, "review_status": "unreviewed",
              "claim_eligible": False, "full_text_verified": False}
    try:
        response = fetch(config)
        total, records = response["record_count"], response["records"]
        if (not isinstance(total, int) or total < 0 or not isinstance(records, list)
                or len(records) != min(max(0, total - start_index), config["max_records"])
                or any(not isinstance(record, str) or not record or len(record) > 20_000 for record in records)):
            raise ValueError("Invalid bounded Z39.50 response")
        report["status"] = "completed"
        report["record_count"] = total
        report["records_read"] = len(records)
        report["records"] = [
            {"index": start_index + index, "syntax": "SUTRS", "text": record,
             "sha256": hashlib.sha256(record.encode()).hexdigest()}
            for index, record in enumerate(records)
        ]
        if records:
            report["record"] = {key: value for key, value in report["records"][0].items() if key != "index"}
    except Exception as exc:
        report["status"] = "failed"
        report["error_type"] = type(exc).__name__
        report["error"] = str(exc)[:500]
        if isinstance(exc, Z3950PhaseError):
            report["error_phase"] = exc.phase
            report["cause_type"] = exc.cause_type
    ledger["attempts"][0]["status"] = report["status"]
    ledger["records_read"] = report["records_read"]
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
