"""Bounded title discovery independent of an Open Library edition."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode

import yaml

from ..http_utils import transport_diagnostic
from .bibliographic_archive_campaign import archive_json, inspect_item, item_candidates, search_query
from .bibliographic_cross_catalog import google_books_json, query_for_edition, volume_candidates
from .bibliographic_discovery import _digest


def _validate(config: dict) -> None:
    source = config.get("source_id")
    titles = config.get("titles")
    budget = config.get("max_requests")
    metadata = config.get("max_metadata_requests", 0)
    max_429_retries = config.get("max_429_retries", 0)
    max_retry_after_seconds = config.get("max_retry_after_seconds", 300)
    if (config.get("authorized") is not True or source not in {"google_books", "internet_archive"}
            or not isinstance(titles, list) or not 1 <= len(titles) <= 5
            or any(not isinstance(title, str) or title != title.strip() for title in titles)
            or len(set(titles)) != len(titles)
            or type(budget) is not int or not len(titles) <= budget <= 7
            or type(metadata) is not int or not 0 <= metadata <= 2
            or type(max_429_retries) is not int or not 0 <= max_429_retries <= 1
            or type(max_retry_after_seconds) is not int or not 0 <= max_retry_after_seconds <= 3600
            or (source == "google_books" and metadata != 0)):
        raise ValueError("Select one to five distinct titles, explicit authorization and a bounded request budget")
    for title in titles:
        search_query(title)
        if any(ord(char) < 32 for char in title):
            raise ValueError("Title contains control characters")
    registry = Path(__file__).resolve().parents[4] / "memoria-sources/registry/camalanca_fonti.yaml"
    sources = yaml.safe_load(registry.read_text(encoding="utf-8"))["sources"]
    if not any(row["id"] == source and row.get("bibliographic_capabilities", {}).get("search") for row in sources):
        raise ValueError("Source is not registered for bibliographic search")


def _search_result(source: str, title: str, body: dict, at: str) -> dict:
    if source == "internet_archive":
        count = body.get("response", {}).get("numFound")
        if type(count) is not int or count < 0:
            raise ValueError("Missing Internet Archive result count")
        return {"provider_num_found": count, "candidates": item_candidates(title, body, observed_at=at)}
    count = body.get("totalItems")
    if type(count) is not int or count < 0:
        raise ValueError("Missing Google Books result count")
    query, kind = query_for_edition({"title": title})
    candidates = volume_candidates(
        {"title": title, "edition_id": None, "record_url": None},
        body, query=query, query_kind=kind, observed_at=at,
    )
    for candidate in candidates:
        del candidate["open_library_edition_id"]
        del candidate["open_library_record_url"]
        candidate["requested_title"] = title
    return {"provider_num_found": count, "candidates": candidates}


def run_title_search(config: dict, root: Path, *, fetch=None, pause=time.sleep) -> dict:
    """Reserve each dispatch durably. Pending and failed attempts are never retried."""
    _validate(config)
    source = config["source_id"]
    injected_fetch = fetch is not None
    if fetch is None:
        if source == "google_books":
            def fetch(url, reserve_attempt):
                return google_books_json(
                    url,
                    max_429_retries=config.get("max_429_retries", 0),
                    max_retry_after_seconds=config.get("max_retry_after_seconds", 300),
                    sleep=pause,
                    reserve_attempt=reserve_attempt,
                )
        else:
            def fetch(url, reserve_attempt):
                return archive_json(
                    url,
                    max_429_retries=config.get("max_429_retries", 0),
                    max_retry_after_seconds=config.get("max_retry_after_seconds", 300),
                    sleep=pause,
                    reserve_attempt=reserve_attempt,
                )
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".title-search.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError("Title search is running or interrupted; inspect the run lock before recovery") from None
    os.close(descriptor)
    try:
        with closing(sqlite3.connect(root / "title-search.sqlite", isolation_level=None)) as db:
            db.executescript(
                "CREATE TABLE IF NOT EXISTS config (body TEXT NOT NULL);"
                "CREATE TABLE IF NOT EXISTS calls (key TEXT PRIMARY KEY, url TEXT, at REAL, outcome TEXT);"
                "CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, body TEXT, sha256 TEXT);"
                "CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, key TEXT NOT NULL, at REAL NOT NULL);"
            )
            # Migrate legacy calls without losing recorded retries. An interrupted
            # call with unknown outcome consumes at least the maximum old retry count.
            for key, at, raw in db.execute("SELECT key,at,outcome FROM calls").fetchall():
                try:
                    old = json.loads(raw) if raw else {}
                    recorded = old.get("transport_attempts")
                except (ValueError, AttributeError, TypeError):
                    recorded = None
                needed = recorded if type(recorded) is int and recorded > 0 else (
                    1 + config.get("max_429_retries", 0))
                existing = db.execute("SELECT COUNT(*) FROM attempts WHERE key=?", (key,)).fetchone()[0]
                for _ in range(max(0, needed - existing)):
                    db.execute("INSERT INTO attempts(key,at) VALUES (?,?)", (key, at))
            saved = db.execute("SELECT body FROM config").fetchone()
            if saved and json.loads(saved[0]) != config:
                raise ValueError("Immutable title search configuration changed")
            if saved is None:
                db.execute("INSERT INTO config VALUES (?)", (json.dumps(config),))

            def dispatch(key, url, transform):
                row = db.execute("SELECT outcome FROM calls WHERE key=?", (key,)).fetchone()
                if row:
                    cached_outcome = json.loads(row[0]) if row[0] else {"status": "interrupted", "request_key": key}
                    if cached_outcome["status"] == "completed":
                        cached = db.execute("SELECT body, sha256 FROM cache WHERE key=?", (key,)).fetchone()
                        if (not cached or _digest(json.loads(cached[0])) != cached[1]
                                or cached[1] != cached_outcome["response_sha256"]):
                            raise ValueError("Cached response differs from the recorded digest")
                    return cached_outcome
                count, last = db.execute("SELECT COUNT(*), MAX(at) FROM attempts").fetchone()
                if count >= config["max_requests"]:
                    return {"status": "budget_exhausted", "request_key": key}
                at = datetime.now(UTC).isoformat()
                db.execute("INSERT INTO calls VALUES (?,?,?,NULL)", (key, url, time.time()))
                def reserve():
                    count, last = db.execute("SELECT COUNT(*), MAX(at) FROM attempts").fetchone()
                    if count >= config["max_requests"]:
                        raise ValueError("Transport attempt budget exhausted")
                    if last is not None:
                        pause(max(0, 1 - (time.time() - last)))
                    db.execute("INSERT INTO attempts(key,at) VALUES (?,?)", (key, time.time()))
                outcome = {"request_key": key, "request_url": url, "observed_at": at}
                try:
                    if injected_fetch:
                        reserve()
                        body = fetch(url)
                    else:
                        body = fetch(url, reserve)
                    if not isinstance(body, dict):
                        raise ValueError("Expected JSON metadata object")
                    digest = _digest(body)
                    db.execute("INSERT INTO cache VALUES (?,?,?)", (key, json.dumps(body), digest))
                    result = transform(body, at)
                    result_classification = (
                        "no_results" if result.get("provider_num_found") == 0
                        else "candidate_results" if result.get("candidates")
                        else "unmatched_results"
                    )
                    outcome.update(
                        result,
                        status="completed",
                        outcome_classification=result_classification,
                        transport_attempts=getattr(body, "transport_attempts", 1),
                        response_sha256=digest,
                    )
                except HTTPError as exc:
                    outcome.update(status="failed", **transport_diagnostic(exc, phase="http_response"))
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    outcome.update(status="failed", **transport_diagnostic(exc, phase="request"))
                outcome["transport_attempts"] = db.execute(
                    "SELECT COUNT(*) FROM attempts WHERE key=?", (key,)).fetchone()[0]
                db.execute("UPDATE calls SET outcome=? WHERE key=?", (json.dumps(outcome), key))
                return outcome

            searches = []
            for title in config["titles"]:
                if source == "google_books":
                    query, _kind = query_for_edition({"title": title})
                    url = "https://www.googleapis.com/books/v1/volumes?" + urlencode(
                        {"q": query, "maxResults": 5, "printType": "books"})
                else:
                    query = search_query(title)
                    url = "https://archive.org/advancedsearch.php?" + urlencode(
                        [("q", query), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "mediatype"),
                         ("rows", 5), ("page", 1), ("output", "json")])
                outcome = dispatch("search:" + title, url,
                                   lambda body, at, title=title: _search_result(source, title, body, at))
                searches.append({**outcome, "title": title, "query": query})
                if outcome.get("http_status") == 429:
                    break
            metadata = []
            if source == "internet_archive" and not any(row.get("http_status") == 429 for row in searches):
                exact = list(dict.fromkeys(
                    candidate["source_record_id"] for outcome in searches
                    for candidate in outcome.get("candidates", [])
                    if candidate["title_relation"] == "exact_normalized_candidate"
                ))
                for identifier in exact[:config.get("max_metadata_requests", 0)]:
                    result = dispatch("metadata:" + identifier, f"https://archive.org/metadata/{identifier}",
                                      lambda body, at, identifier=identifier: {
                                          "item": inspect_item(identifier, body, observed_at=at)})
                    metadata.append({**result, "identifier": identifier})
                    if result.get("http_status") == 429:
                        break
            requests = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
            transport_attempts = db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            report = {
                "type": "BibliographicTitleSearchReport", "schema_version": "1.0", "source_id": source,
                "config": config, "config_sha256": _digest(config),
                "search_outcomes": searches, "metadata_outcomes": metadata,
                "metrics": {"requests": requests, "transport_attempts": transport_attempts,
                            "max_requests": config["max_requests"]},
                "source_document_id": None, "review_status": "unreviewed", "claim_eligible": False,
                "full_text_verified": False, "download_permission": "UNKNOWN",
                "status": "completed" if len(searches) == len(config["titles"])
                and all(row["status"] == "completed" for row in searches + metadata) else "incomplete",
            }
            raw = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode()
            with tempfile.NamedTemporaryFile(dir=root, delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(raw)
            temporary.replace(root / "title-search-report.json")
            return report
    finally:
        lock.unlink()
