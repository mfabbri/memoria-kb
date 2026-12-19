"""Bounded work-edition follow-up of an existing Open Library pilot."""

from __future__ import annotations

import json
import re
import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request

from ..http_utils import build_secure_opener, secure_urlopen
from .bibliographic_campaign import NoRedirect
from .bibliographic_discovery import _digest
from .bibliographic_edition_resolution import resolve_editions

WORK_ID = re.compile(r"/works/OL[0-9]+W\Z")
EDITION_URL = re.compile(r"https://openlibrary\.org/works/OL[0-9]+W/editions\.json\?limit=(?:[1-9]|1[0-9]|2[0-5])\Z")


def fetch_editions(url: str) -> dict:
    if not EDITION_URL.fullmatch(url):
        raise ValueError("Edition endpoint not allowed")
    request = Request(url, headers={"User-Agent": "Memoria/0.1 bibliographic-discovery",
                                    "Accept": "application/json"})
    with secure_urlopen(request, timeout=20, opener=build_secure_opener(NoRedirect())) as response:
        if response.headers.get_content_type() != "application/json":
            raise ValueError("Expected JSON metadata")
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Metadata response exceeds byte limit")
    return json.loads(raw)


def edition_candidates(resolution: dict, raw: dict, *, observed_at: str) -> list[dict]:
    """Archive identifiers are leads, not evidence of full text or rights."""
    by_id = {entry["key"]: entry for entry in raw["entries"]}
    candidates = []
    for edition in resolution["editions"]:
        item = by_id[edition["edition_id"]]
        identifiers = []
        ia = item.get("ia")
        for value in (item.get("ocaid"), *(ia if isinstance(ia, list) else [])):
            if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", value):
                identifiers.append(value)
        identifiers = list(dict.fromkeys(identifiers))
        candidates.append({**edition, "observed_at": observed_at,
                           "provider_record_url": edition["record_url"],
                           "asset_candidates": [{"provider": "Internet Archive", "identifier": value,
                                                 "record_url": f"https://archive.org/details/{value}",
                                                 "access_status": "UNVERIFIED"} for value in identifiers],
                           "availability": "asset_lead_unverified" if identifiers else "metadata_only",
                           "stop_reason": "rights_and_complete_asset_not_verified" if identifiers else "no_asset_identifier_in_edition_metadata",
                           "material_type": "unclassified", "full_text_verified": False,
                           "historical_review_status": "unreviewed", "claim_eligible": False})
    return candidates


def evaluate_followup(pilot: dict, outcomes: list[dict], *, target: int = 50) -> dict:
    if pilot.get("source_id") != "open_library" or target < 1:
        raise ValueError("Invalid pilot evaluation")
    works = {(row["source_id"], row["source_record_id"])
             for outcome in pilot.get("outcomes", []) for row in outcome.get("records", [])}
    editions = {edition["edition_id"]: edition for outcome in outcomes
                for edition in outcome.get("editions", [])}
    monographs = [edition for edition in editions.values()
                  if edition.get("material_type") == "monograph" and edition.get("material_type_evidence")]
    verified = [edition for edition in monographs
                if edition.get("full_text_verified") is True and edition.get("complete_asset_sha256")
                and edition.get("rights_verified") is True]
    return {"type": "BibliographicPilotFollowupEvaluation", "source_id": "open_library",
            "pilot_config_sha256": pilot.get("config_sha256"), "work_records": len(works),
            "works_sampled": len(outcomes), "works_resolved": sum(o["status"] == "completed" for o in outcomes),
            "works_failed": sum(o["status"] == "failed" for o in outcomes),
            "distinct_edition_candidates": len(editions),
            "distinct_monograph_editions": len(monographs), "full_text_verified_editions": len(verified),
            "archive_item_leads": sum(bool(e["asset_candidates"]) for e in editions.values()),
            "target": target, "target_met": len(verified) >= target, "target_blocking": False,
            "historical_review_status": "unreviewed", "claim_eligible": False,
            "limitations": ["Edition metadata and Archive identifiers do not verify full text, rights, or monograph type.",
                            "The historical T100 evaluation remains unchanged."]}


def run_edition_campaign(config: dict, root: Path, *, fetch: Callable[[str], dict] = fetch_editions,
                         pause: Callable[[float], None] = time.sleep) -> dict:
    pilot_path = Path(config["pilot_report_path"])
    pilot = json.loads(pilot_path.read_text(encoding="utf-8"))
    ids = config.get("work_ids")
    budget = config.get("max_requests")
    edition_limit = config.get("edition_limit", 10)
    available = {row["source_record_id"] for outcome in pilot.get("outcomes", [])
                 for row in outcome.get("records", []) if row.get("source_id") == "open_library"}
    if (config.get("authorized") is not True or config.get("source_id") != "open_library"
            or pilot.get("source_id") != "open_library" or not isinstance(ids, list)
            or not 1 <= len(ids) <= 5 or len(ids) != len(set(ids))
            or not all(isinstance(value, str) and WORK_ID.fullmatch(value) and value in available for value in ids)
            or not isinstance(budget, int) or budget < 1 or budget > 5
            or not isinstance(edition_limit, int) or not 1 <= edition_limit <= 25):
        raise ValueError("Invalid authorized T100 edition sample or budget")
    pilot_digest = _digest(pilot)
    config_digest = _digest({**config, "pilot_report_sha256": pilot_digest})
    root.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(root / "editions.sqlite", isolation_level=None, timeout=10)) as db:
        db.executescript("CREATE TABLE IF NOT EXISTS config (digest TEXT PRIMARY KEY);"
                         "CREATE TABLE IF NOT EXISTS calls (work_id TEXT PRIMARY KEY, at REAL);"
                         "CREATE TABLE IF NOT EXISTS cache (work_id TEXT PRIMARY KEY, body TEXT, at TEXT);"
                         "CREATE TABLE IF NOT EXISTS outcomes (work_id TEXT PRIMARY KEY, body TEXT);")
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT digest FROM config").fetchone()
        if row and row[0] != config_digest:
            db.rollback()
            raise ValueError("Immutable edition campaign configuration changed")
        db.execute("INSERT OR IGNORE INTO config VALUES (?)", (config_digest,))
        db.commit()
        for work_id in ids:
            if db.execute("SELECT 1 FROM outcomes WHERE work_id=?", (work_id,)).fetchone():
                continue
            db.execute("BEGIN IMMEDIATE")
            count = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
            last = db.execute("SELECT MAX(at) FROM calls").fetchone()[0]
            if count >= budget:
                db.rollback()
                break
            now = time.time()
            db.execute("INSERT INTO calls VALUES (?,?)", (work_id, now))
            db.commit()
            pause(max(0, 1 - (now - last)) if last else 0)
            observed_at = datetime.now(UTC).isoformat()
            try:
                raw = fetch(f"https://openlibrary.org{work_id}/editions.json?limit={edition_limit}")
                resolution = resolve_editions({"source_id": "open_library", "source_record_id": work_id},
                                              lambda _url, body=raw: body, limit=edition_limit)
                db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)",
                           (work_id, json.dumps(raw), observed_at))
                outcome = {"work_id": work_id, "status": "completed", "observed_at": observed_at,
                           "response_sha256": _digest(raw),
                           "total_reported": resolution["total_reported"], "truncated": resolution["truncated"],
                           "editions": edition_candidates(resolution, raw, observed_at=observed_at)}
            except (OSError, ValueError, KeyError, TypeError) as exc:
                outcome = {"work_id": work_id, "status": "failed", "observed_at": observed_at,
                           "reason": f"{type(exc).__name__}: {exc}", "editions": []}
            db.execute("INSERT OR IGNORE INTO outcomes VALUES (?,?)", (work_id, json.dumps(outcome)))
        outcomes = [json.loads(row[0]) for row in db.execute("SELECT body FROM outcomes ORDER BY rowid")]
        requests = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
    evaluation = evaluate_followup(pilot, outcomes)
    report = {"type": "EditionFollowupReport", "source_id": "open_library",
              "config_sha256": config_digest, "pilot_report_sha256": pilot_digest,
              "work_ids": ids, "outcomes": outcomes, "evaluation": evaluation,
              "metrics": {"requests": requests, "max_requests": budget, "llm_tokens": 0},
              "generated_at": datetime.now(UTC).isoformat(), "claim_eligible": False}
    (root / "edition-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
