"""Audit one bounded public catalog search against a publication review packet."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .bibliographic_institutional_evidence import publication_source_packet
from .bibliographic_publication_audit import _words
from .bibliographic_review_handoff import review_handoff


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def independent_catalog_audit(manifest: dict) -> dict:
    """Distinguish transport failure, zero results and work-level leads; no network I/O."""
    publication = publication_source_packet(manifest["publication_manifest"])
    handoff = review_handoff(manifest["publication_manifest"])
    config = json.loads(Path(manifest["campaign_config_path"]).read_text(encoding="utf-8"))
    report_path = Path(manifest["campaign_report_path"])
    report_raw = report_path.read_bytes()
    report = json.loads(report_raw)
    query = publication["pdf_title"]
    if (config.get("authorized") is not True or config.get("source_id") != "open_library"
            or config.get("max_requests") != 1 or config.get("max_pages") != 1
            or config.get("queries") != [query]):
        raise ValueError("Expected one authorized Open Library title query")
    if (report.get("config_sha256") != _digest(config) or report.get("source_id") != "open_library"
            or not isinstance(report.get("outcomes"), list) or len(report["outcomes"]) != 1
            or report["outcomes"][0].get("query") != query):
        raise ValueError("Catalog report/config binding mismatch")
    ledger_path = Path(manifest["campaign_ledger_path"])
    if not ledger_path.is_file():
        raise ValueError("Campaign ledger missing")
    with closing(sqlite3.connect(ledger_path)) as db:
        hashes = db.execute("SELECT hash FROM config").fetchall()
        calls = db.execute("SELECT url FROM calls ORDER BY id").fetchall()
        saved = db.execute("SELECT query, body FROM outcomes").fetchall()
        cached = db.execute("SELECT body FROM cache").fetchall()
    if hashes != [(report["config_sha256"],)] or len(calls) != 1 or len(saved) != 1:
        raise ValueError("One-request campaign ledger mismatch")
    parsed = urlparse(calls[0][0])
    params = parse_qs(parsed.query)
    if (parsed.scheme != "https" or parsed.netloc != "openlibrary.org" or parsed.path != "/search.json"
            or params.get("q") != [query] or params.get("page") != ["1"]
            or params.get("limit") != ["25"]):
        raise ValueError("Unexpected catalog request in ledger")
    outcome = report["outcomes"][0]
    records = outcome.get("records")
    if not isinstance(records, list) or len(records) > 25 or not all(isinstance(row, dict) for row in records):
        raise ValueError("Invalid bounded catalog records")
    record_ids = {(row.get("source_id"), row.get("source_record_id")) for row in records}
    if (saved[0][0] != query or json.loads(saved[0][1]) != outcome
            or report.get("metrics", {}).get("requests") != 1
            or report["metrics"].get("unique_records") != len(record_ids)):
        raise ValueError("Catalog outcome/ledger mismatch")
    if outcome.get("status") not in {"failed", "completed"}:
        raise ValueError("Unknown catalog outcome")
    if (outcome["status"] == "failed" and (outcome.get("records") != [] or cached)
            or outcome["status"] == "completed" and len(cached) != 1):
        raise ValueError("Catalog cache/outcome mismatch")
    leads = []
    for row in records:
        key = row.get("source_record_id")
        if (row.get("source_id") != "open_library" or not isinstance(key, str)
                or not key.startswith("/works/OL") or row.get("work_key") != key
                or row.get("record_url") != "https://openlibrary.org" + key
                or not isinstance(row.get("title"), str)):
            raise ValueError("Invalid work-level catalog lead")
        relation = "same_normalized_title_candidate" if _words(row["title"]) == _words(query) else "different_title"
        leads.append({"source_record_id": key, "title": row["title"], "title_relation": relation,
                      "record_url": row["record_url"], "identity_status": "work_level_unreconciled",
                      "edition_extent_status": "not_attested", "editorial_credits_status": "not_attested",
                      "claim_eligible": False})
    status = ("transport_failed" if outcome["status"] == "failed"
              else "no_results_for_query" if not leads else "work_leads_require_edition_resolution")
    core = {"type": "IndependentCatalogPublicationAudit", "source_id": "open_library",
            "query": query, "query_status": status, "attempt_count": 1,
            "campaign_config_sha256": report["config_sha256"],
            "campaign_report_sha256": hashlib.sha256(report_raw).hexdigest(),
            "campaign_ledger_sha256": hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
            "publication_packet_sha256": publication["packet_sha256"],
            "review_handoff_sha256": handoff["handoff_sha256"],
            "work_leads": leads, "independent_extent_status": "missing",
            "independent_credits_status": "missing", "edition_identity_status": "unresolved",
            "publication_scope_status": "undetermined", "qualified_complete_monograph_count": 0,
            "acquisition_approval_status": "pending_specific_approval",
            "source_document_id": None, "review_status": "unreviewed", "confidence": "unknown",
            "claim_eligible": False, "network_used": False}
    core["audit_sha256"] = _digest(core)
    return core
