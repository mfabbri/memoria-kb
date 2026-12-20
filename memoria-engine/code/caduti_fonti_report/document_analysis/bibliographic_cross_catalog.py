"""Bounded Google Books follow-up of identified Open Library editions."""

from __future__ import annotations

import json
import re
import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request

import yaml

from ..http_utils import TransportAwareJson, build_secure_opener, secure_urlopen
from .bibliographic_campaign import NoRedirect
from .bibliographic_discovery import _digest

ISBN = re.compile(r"[0-9Xx-]{10,17}\Z")
VOLUME_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")


def google_books_json(
    url: str,
    *,
    max_429_retries: int = 0,
    max_retry_after_seconds: int = 300,
    sleep=time.sleep,
    reserve_attempt=None,
) -> dict:
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    if (parsed.scheme != "https" or parsed.netloc != "www.googleapis.com"
            or parsed.path != "/books/v1/volumes" or set(params) != {"q", "maxResults", "printType"}
            or params["maxResults"] != ["5"] or params["printType"] != ["books"]):
        raise ValueError("Google Books endpoint not allowed")
    request = Request(url, headers={"User-Agent": "Memoria/0.1 bibliographic-discovery",
                                    "Accept": "application/json"})
    opener = build_secure_opener(NoRedirect())
    with secure_urlopen(request, timeout=20, opener=opener,
                        max_429_retries=max_429_retries,
                        max_retry_after_seconds=max_retry_after_seconds,
                        sleep=sleep, reserve_attempt=reserve_attempt) as response:
        attempts = getattr(response, "memoria_transport_attempts", 1)
        if response.headers.get_content_type() != "application/json":
            raise ValueError("Expected JSON metadata")
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Metadata response exceeds byte limit")
    body = json.loads(raw)
    if not isinstance(body, dict):
        raise ValueError("Expected JSON metadata object")
    return TransportAwareJson(body, attempts)


def query_for_edition(edition: dict) -> tuple[str, str]:
    isbn = next((normalized for value in edition.get("isbn_candidates", [])
                 if isinstance(value, str) and ISBN.fullmatch(value)
                 if (normalized := value.replace("-", "").upper()) and len(normalized) in {10, 13}), None)
    if isbn:
        return f"isbn:{isbn}", "isbn"
    title = edition.get("title", "")
    if not isinstance(title, str) or not title.strip() or len(title) > 150 or '"' in title:
        raise ValueError("Edition has no bounded title or ISBN")
    return f'intitle:"{title.strip()}"', "title"


def volume_candidates(edition: dict, body: dict, *, query: str, query_kind: str,
                      observed_at: str) -> list[dict]:
    items = body.get("items", [])
    if not isinstance(items, list) or len(items) > 5:
        raise ValueError("Invalid bounded Google Books response")
    candidates = []
    for item in items:
        volume_id = item.get("id")
        if not isinstance(volume_id, str) or not VOLUME_ID.fullmatch(volume_id):
            raise ValueError("Invalid Google Books volume ID")
        info = item.get("volumeInfo") or {}
        access = item.get("accessInfo") or {}
        identifiers = {str(i.get("identifier", "")).replace("-", "").upper()
                       for i in info.get("industryIdentifiers", []) if isinstance(i, dict)}
        expected = query.removeprefix("isbn:").upper() if query_kind == "isbn" else None
        relation = ("identifier_match" if expected in identifiers else "identifier_mismatch") if expected else "manual_title_review"
        viewability = access.get("viewability", "UNKNOWN")
        if viewability not in {"ALL_PAGES", "PARTIAL", "NO_PAGES", "UNKNOWN"}:
            viewability = "UNKNOWN"
        candidates.append({"source_id": "google_books", "source_record_id": volume_id,
                           "record_url": f"https://books.google.com/books?id={volume_id}",
                           "open_library_edition_id": edition["edition_id"],
                           "open_library_record_url": edition["record_url"],
                           "query": query, "query_kind": query_kind, "relation": relation,
                           "title": info.get("title"), "isbn_candidates": sorted(identifiers),
                           "observed_at": observed_at, "access_country": access.get("country"),
                           "provider_viewability": viewability,
                           "provider_access_view_status": access.get("accessViewStatus"),
                           "provider_public_domain": access.get("publicDomain") is True,
                           "pdf_listed": (access.get("pdf") or {}).get("isAvailable") is True,
                           "epub_listed": (access.get("epub") or {}).get("isAvailable") is True,
                           "availability": "provider_all_pages_unverified" if viewability == "ALL_PAGES"
                                           else "preview_or_metadata_only",
                           "full_text_verified": False, "download_permission": "UNKNOWN",
                           "historical_review_status": "unreviewed", "claim_eligible": False})
    return candidates


def evaluate_cross_catalog(outcomes: list[dict], *, target: int = 50) -> dict:
    candidates = {(c["source_id"], c["source_record_id"], c["open_library_edition_id"]): c
                  for outcome in outcomes for c in outcome.get("candidates", [])}
    volumes = {(c["source_id"], c["source_record_id"]) for c in candidates.values()}
    return {"type": "CrossCatalogEvaluation", "source_id": "google_books",
            "editions_queried": len(outcomes), "queries_completed": sum(o["status"] == "completed" for o in outcomes),
            "queries_failed": sum(o["status"] == "failed" for o in outcomes),
            "distinct_volume_candidates": len(volumes), "candidate_links": len(candidates),
            "identifier_matches": sum(c["relation"] == "identifier_match" for c in candidates.values()),
            "manual_title_candidates": sum(c["relation"] == "manual_title_review" for c in candidates.values()),
            "provider_all_pages_candidates": sum(c["provider_viewability"] == "ALL_PAGES" for c in candidates.values()),
            "full_text_verified_editions": 0, "target": target, "target_met": False,
            "target_blocking": False, "claim_eligible": False,
            "limitations": ["Title matches require human reconciliation.",
                            "Google Books accessInfo depends on country and does not prove a complete acquired asset or rights."]}


def run_cross_catalog(config: dict, root: Path, *, fetch: Callable[[str], dict] = google_books_json,
                      pause: Callable[[float], None] = time.sleep) -> dict:
    source_path = Path(config["edition_report_path"])
    source = json.loads(source_path.read_text(encoding="utf-8"))
    selected = config.get("edition_ids")
    available = {e["edition_id"]: e for o in source.get("outcomes", []) for e in o.get("editions", [])}
    budget = config.get("max_requests")
    registry = Path(__file__).resolve().parents[4] / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
    sources = yaml.safe_load(registry.read_text(encoding="utf-8"))["sources"]
    registered = any(s.get("id") == "google_books" and s.get("bibliographic_capabilities", {}).get("search")
                     for s in sources)
    if (not registered or source.get("source_id") != "open_library" or config.get("authorized") is not True
            or config.get("source_id") != "google_books" or not isinstance(selected, list)
            or not 1 <= len(selected) <= 5 or len(selected) != len(set(selected))
            or not all(isinstance(value, str) and value in available for value in selected)
            or not isinstance(budget, int) or not 1 <= budget <= 5):
        raise ValueError("Invalid authorized cross-catalog plan")
    source_digest = _digest(source)
    config_digest = _digest({**config, "edition_report_sha256": source_digest})
    root.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(root / "cross-catalog.sqlite", isolation_level=None, timeout=10)) as db:
        db.executescript("CREATE TABLE IF NOT EXISTS config (digest TEXT PRIMARY KEY);"
                         "CREATE TABLE IF NOT EXISTS calls (edition_id TEXT PRIMARY KEY, url TEXT, at REAL);"
                         "CREATE TABLE IF NOT EXISTS cache (edition_id TEXT PRIMARY KEY, body TEXT, at TEXT);"
                         "CREATE TABLE IF NOT EXISTS outcomes (edition_id TEXT PRIMARY KEY, body TEXT);")
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT digest FROM config").fetchone()
        if row and row[0] != config_digest:
            db.rollback()
            raise ValueError("Immutable cross-catalog plan changed")
        db.execute("INSERT OR IGNORE INTO config VALUES (?)", (config_digest,))
        db.commit()
        for edition_id in selected:
            if db.execute("SELECT 1 FROM outcomes WHERE edition_id=?", (edition_id,)).fetchone():
                continue
            edition = available[edition_id]
            query, query_kind = query_for_edition(edition)
            url = "https://www.googleapis.com/books/v1/volumes?" + urlencode(
                {"q": query, "maxResults": 5, "printType": "books"})
            db.execute("BEGIN IMMEDIATE")
            count = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
            last = db.execute("SELECT MAX(at) FROM calls").fetchone()[0]
            if count >= budget:
                db.rollback()
                break
            now = time.time()
            db.execute("INSERT INTO calls VALUES (?,?,?)", (edition_id, url, now))
            db.commit()
            pause(max(0, 1 - (now - last)) if last else 0)
            observed_at = datetime.now(UTC).isoformat()
            try:
                body = fetch(url)
                candidates = volume_candidates(edition, body, query=query, query_kind=query_kind,
                                               observed_at=observed_at)
                db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)",
                           (edition_id, json.dumps(body), observed_at))
                outcome = {"edition_id": edition_id, "status": "completed", "query": query,
                           "query_kind": query_kind, "observed_at": observed_at,
                           "response_sha256": _digest(body), "candidates": candidates}
            except (OSError, ValueError, KeyError, TypeError) as exc:
                outcome = {"edition_id": edition_id, "status": "failed", "query": query,
                           "observed_at": observed_at, "reason": f"{type(exc).__name__}: {exc}",
                           "candidates": []}
            db.execute("INSERT OR IGNORE INTO outcomes VALUES (?,?)", (edition_id, json.dumps(outcome)))
        outcomes = [json.loads(row[0]) for row in db.execute("SELECT body FROM outcomes ORDER BY rowid")]
        requests = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
    report = {"type": "CrossCatalogReport", "source_id": "google_books",
              "config_sha256": config_digest, "edition_report_sha256": source_digest,
              "outcomes": outcomes, "evaluation": evaluate_cross_catalog(outcomes),
              "metrics": {"requests": requests, "max_requests": budget, "llm_tokens": 0},
              "generated_at": datetime.now(UTC).isoformat(), "claim_eligible": False}
    (root / "cross-catalog-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
