"""Persistent bounded discovery runner; metadata only, no acquisition."""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request

import yaml

from ..http_utils import build_secure_opener, secure_urlopen
from .bibliographic_discovery import _digest, catalog_snapshot, open_library_search, probe_asset, rank_editions
from .bibliographic_preview import build_bibliographic_preview


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirect disallowed in bibliographic transport")


def http_json(url: str) -> dict:
    if not url.startswith("https://openlibrary.org/search.json?"):
        raise ValueError("Endpoint not allowed")
    request = Request(url, headers={"User-Agent": "Memoria/0.1 bibliographic-discovery", "Accept": "application/json"})
    with secure_urlopen(request, timeout=20, opener=build_secure_opener(NoRedirect())) as response:
        if response.headers.get_content_type() != "application/json":
            raise ValueError("Expected JSON metadata")
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Metadata response exceeds byte limit")
    return json.loads(raw)


def validate_config(config: dict) -> None:
    """Validate an Open Library campaign without creating files or calling its API."""
    if not isinstance(config, dict) or config.get("authorized") is not True or config.get("source_id") != "open_library":
        raise ValueError("Explicit Open Library campaign authorization required")
    queries = config.get("queries", [])
    limit = config.get("max_requests", 6)
    pages = config.get("max_pages", 2)
    if (not queries or len(queries) > 20 or not all(isinstance(q, str) and q.strip() for q in queries)
            or type(limit) is not int or not 1 <= limit <= 200
            or type(pages) is not int or not 1 <= pages <= 3):
        raise ValueError("Invalid bounded campaign")
    if len(queries) != len(set(queries)):
        raise ValueError("Duplicate queries")


def check_asset_url(url: str) -> dict:
    """A bounded prefix check of public provider hosts, never a full acquisition."""
    def transport(target: str) -> dict:
        request = Request(target, headers={"User-Agent": "Memoria/0.1 bibliographic-discovery", "Range": "bytes=0-1023"})
        with secure_urlopen(request, timeout=20, opener=build_secure_opener(NoRedirect())) as response:
            return {"status_code": response.status, "final_url": response.url,
                    "content_type": response.headers.get_content_type(), "prefix": response.read(1024)}
    return probe_asset(url, transport, allowed_hosts={"archive.org", "openlibrary.org"},
                       budget={"used": 0, "limit": 1})


def run_campaign(config: dict, root: Path, *, fetch: Callable[[str], dict] = http_json,
                 pause: Callable[[float], None] = time.sleep) -> dict:
    """Each dispatch is charged in a transaction, cached and journaled before resume."""
    validate_config(config)
    registry = Path(__file__).resolve().parents[4] / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
    sources = yaml.safe_load(registry.read_text(encoding="utf-8"))["sources"]
    source = next((s for s in sources if s["id"] == config["source_id"]), None)
    if source is None or not source.get("bibliographic_capabilities", {}).get("search"):
        raise ValueError("Bibliographic source not registered")
    queries = config.get("queries", [])
    limit = config.get("max_requests", 6)
    pages = config.get("max_pages", 2)
    root.mkdir(parents=True, exist_ok=True)
    db_path = root / "discovery.sqlite"
    config_hash = _digest(config)
    with closing(sqlite3.connect(db_path, isolation_level=None, timeout=10)) as db:
        db.executescript("CREATE TABLE IF NOT EXISTS config (hash TEXT PRIMARY KEY);"
                         "CREATE TABLE IF NOT EXISTS calls (id INTEGER PRIMARY KEY, url TEXT, at REAL);"
                         "CREATE TABLE IF NOT EXISTS cache (url TEXT PRIMARY KEY, body TEXT, at REAL);"
                         "CREATE TABLE IF NOT EXISTS runtime (key TEXT PRIMARY KEY, value REAL);"
                         "CREATE TABLE IF NOT EXISTS outcomes (query TEXT PRIMARY KEY, body TEXT);")
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT hash FROM config").fetchone()
        if row and row[0] != config_hash:
            raise ValueError("Immutable campaign configuration changed")
        db.execute("INSERT OR IGNORE INTO config VALUES (?)", (config_hash,))
        db.execute("INSERT OR IGNORE INTO runtime VALUES ('started_at',?)", (time.time(),))
        started = db.execute("SELECT value FROM runtime WHERE key='started_at'").fetchone()[0]
        db.commit()
        cache_hits = 0

        def page_fetch(query: str, page: int) -> dict:
            nonlocal cache_hits
            url = "https://openlibrary.org/search.json?" + urlencode({"q": query, "page": page, "limit": 25,
                       "fields": "key,title,author_name,isbn,ia,ebook_access"})
            cached = db.execute("SELECT body,at FROM cache WHERE url=?", (url,)).fetchone()
            if cached and time.time() - cached[1] < 86400:
                cache_hits += 1
                return json.loads(cached[0])
            for retry in range(2):
                db.execute("BEGIN IMMEDIATE")
                count = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
                last = db.execute("SELECT MAX(at) FROM calls").fetchone()[0]
                if count >= limit or time.time() - started >= 60:
                    db.rollback()
                    raise ValueError("Global request budget/deadline exhausted")
                now = time.time()
                db.execute("INSERT INTO calls(url,at) VALUES (?,?)", (url, now))
                db.commit()
                pause(max(0, 1 - (now - last)) if last else 0)
                try:
                    body = fetch(url)
                    if not isinstance(body, dict) or not isinstance(body.get("docs"), list):
                        raise ValueError("Invalid provider metadata")
                    db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)", (url, json.dumps(body), time.time()))
                    return body
                except HTTPError as exc:
                    if exc.code != 429 or retry:
                        raise
                    pause(min(30, max(1, float(exc.headers.get("Retry-After", "1")))))
                except TimeoutError:
                    if retry:
                        raise
                    pause(1)
            raise ValueError("Retry exhausted")

        for query in queries:
            if db.execute("SELECT 1 FROM outcomes WHERE query=?", (query,)).fetchone():
                continue
            if time.time() - started >= 60:
                break
            try:
                result = open_library_search(query, page_fetch, max_pages=pages, max_retries=0)
                outcome = {"query": query, "status": "completed", "records": result["records"]}
            except (OSError, ValueError, KeyError, TypeError) as exc:
                outcome = {"query": query, "status": "failed", "reason": str(exc), "records": []}
            db.execute("INSERT OR IGNORE INTO outcomes VALUES (?,?)", (query, json.dumps(outcome)))
            recent = db.execute("SELECT body FROM outcomes ORDER BY rowid DESC LIMIT 5").fetchall()
            if len(recent) == 5 and all(not json.loads(row[0])["records"] for row in recent):
                break
        outcomes = [json.loads(row[0]) for row in db.execute("SELECT body FROM outcomes ORDER BY query")]
        unique = {(r["source_id"], r["source_record_id"]): r for o in outcomes for r in o["records"]}
        preview = build_bibliographic_preview({"schema_version": "1", "records": list(unique.values())})
        count = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
        metadata_bytes = sum(len(row[0].encode("utf-8")) for row in db.execute("SELECT body FROM cache"))
    report = {"config_sha256": config_hash, "source_id": "open_library", "outcomes": outcomes,
              "preview": preview, "ranking": rank_editions(preview, config.get("ranking_terms", ["Resistenza", "Romagna"])),
              "metrics": {"requests": count, "cache_hits_this_session": cache_hits, "metadata_bytes": metadata_bytes, "llm_tokens": 0,
                          "cost_eur": None, "unique_records": len(unique)},
              "historical_review_status": "unreviewed", "acquired_documents": 0,
              "generated_at": datetime.now(UTC).isoformat()}
    catalog = root / "catalog.json"
    catalog_snapshot(catalog, preview, [])
    (root / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
