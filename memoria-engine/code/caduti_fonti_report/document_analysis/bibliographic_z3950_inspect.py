"""Offline inspection of bounded OPAC SBN SUTRS records."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .bibliographic_z3950 import _json_hash, _validate

LABELS = {
    "Titolo": "title",
    "Edizione": "edition",
    "Pubblicazione": "publication",
    "Descrizione fisica": "physical_description",
    "Nomi": "names",
    "Codice identificativo": "source_record_id",
}


def _sections(text: str) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {}
    current: str | None = None
    for number, raw in enumerate(text.splitlines(), 1):
        label, sep, tail = raw.partition(":")
        if sep and label.strip() in LABELS and raw.startswith(label):
            current = LABELS[label.strip()]
            found.setdefault(current, [])
            if tail.strip():
                found[current].append({"value": tail.strip(), "line": number})
            continue
        if sep and raw == raw.lstrip() and label.strip():
            current = None
        if current and raw.strip():
            found[current].append({"value": raw.strip(), "line": number})
    return found


def inspect_z3950_records(manifest: dict) -> dict:
    """Validate local access artifacts and extract attributed editorial fields."""
    run_dir = Path(manifest["run_dir"])
    config_raw = (run_dir / "z3950-config.json").read_bytes()
    report_raw = (run_dir / "z3950-report.json").read_bytes()
    ledger_raw = (run_dir / "z3950-ledger.json").read_bytes()
    config, report, ledger = (json.loads(raw) for raw in (config_raw, report_raw, ledger_raw))
    _validate(config)
    digest = _json_hash(config)
    start_index = config.get("start_index", 0)
    records = report.get("records")
    legacy_count = report.get("request_scope") == "search_operation_only" and report.get("requests") == 1
    bound = 3 + config["max_records"]
    bounded_count = (report.get("request_scope") == "conservative_protocol_upper_bound"
                     and report.get("requests") == bound and report.get("search_requests") == 1
                     and report.get("operation_upper_bound") == bound and ledger.get("operation_upper_bound") == bound)
    if (report.get("type") != "Z3950BibliographicSearchReport"
            or report.get("source_id") != "opac_sbn" or report.get("status") != "completed"
            or report.get("config_sha256") != digest or report.get("query") != config["query"]
            or not (legacy_count or bounded_count) or type(report.get("record_count")) is not int
            or report.get("start_index", 0) != start_index
            or report["record_count"] < 0 or not isinstance(records, list)
            or len(records) != min(max(0, report["record_count"] - start_index), config["max_records"])
            or report.get("records_read") != len(records)
            or ledger.get("type") != "Z3950AccessLedger"
            or ledger.get("source_id") != "opac_sbn" or ledger.get("config_sha256") != digest
            or ledger.get("max_requests") != 1 or ledger.get("max_records") != config["max_records"]
            or ledger.get("start_index", 0) != start_index
            or ledger.get("records_read") != len(records)
            or len(ledger.get("attempts", [])) != 1
            or ledger["attempts"][0].get("status") != "completed"):
        raise ValueError("Z39.50 access artifact mismatch")
    rows = []
    for offset, record in enumerate(records):
        index = start_index + offset
        if (record.get("index") != index or record.get("syntax") != "SUTRS"
                or not isinstance(record.get("text"), str) or not record["text"]
                or hashlib.sha256(record["text"].encode()).hexdigest() != record.get("sha256")):
            raise ValueError("Z39.50 record hash/index mismatch")
        fields = _sections(record["text"])
        rows.append({"index": index, "record_sha256": record["sha256"],
                     "source_record_id": fields.get("source_record_id", [None])[0],
                     "fields": fields, "review_status": "unreviewed", "claim_eligible": False})
    packet = {"type": "Z3950SUTRSInspection", "source_id": "opac_sbn",
              "query": config["query"], "config_sha256": digest,
              "report_sha256": hashlib.sha256(report_raw).hexdigest(),
              "ledger_sha256": hashlib.sha256(ledger_raw).hexdigest(),
              "record_count": report["record_count"], "records_inspected": len(rows),
              "start_index": start_index,
              "records": rows, "source_document_id": None,
              "review_status": "unreviewed", "claim_eligible": False,
              "network_used": False}
    (run_dir / "z3950-inspection.json").write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    return packet
