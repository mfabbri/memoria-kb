"""Bounded Internet Archive item and file-lead discovery, without download."""

from __future__ import annotations

import json
import re
import sqlite3
import time
import unicodedata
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

ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z")
ASSET_SUFFIXES = (".pdf", ".epub", ".txt")


def archive_json(
    url: str,
    *,
    max_429_retries: int = 0,
    max_retry_after_seconds: int = 300,
    sleep=time.sleep,
    reserve_attempt=None,
) -> dict:
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    search = (parsed.scheme == "https" and parsed.netloc == "archive.org"
              and parsed.path == "/advancedsearch.php" and params.get("rows") == ["5"]
              and params.get("page") == ["1"] and params.get("output") == ["json"]
              and params.get("fl[]") == ["identifier", "title", "mediatype"]
              and len(params.get("q", [])) == 1)
    metadata = (parsed.scheme == "https" and parsed.netloc == "archive.org"
                and not parsed.query and parsed.path.startswith("/metadata/")
                and ITEM_ID.fullmatch(parsed.path.removeprefix("/metadata/")))
    if not (search or metadata):
        raise ValueError("Internet Archive endpoint not allowed")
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
        raise ValueError("Invalid JSON metadata object")
    return TransportAwareJson(body, attempts)


def normalized_title(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def search_query(title: str) -> str:
    if not isinstance(title, str) or not title.strip() or len(title) > 150 or '"' in title:
        raise ValueError("Invalid bounded title")
    return f'title:"{title.strip()}" AND mediatype:texts'


def item_candidates(title: str, body: dict, *, observed_at: str) -> list[dict]:
    response = body.get("response")
    docs = response.get("docs") if isinstance(response, dict) else None
    if not isinstance(docs, list) or len(docs) > 5:
        raise ValueError("Invalid bounded search response")
    result = []
    for doc in docs:
        identifier = doc.get("identifier")
        found_title = doc.get("title")
        if not isinstance(identifier, str) or not ITEM_ID.fullmatch(identifier):
            raise ValueError("Invalid item identity")
        if not isinstance(found_title, str):
            continue
        same_title = normalized_title(found_title) == normalized_title(title)
        result.append({"source_id": "internet_archive", "source_record_id": identifier,
                       "record_url": f"https://archive.org/details/{identifier}",
                       "requested_title": title, "title": found_title,
                       "title_relation": "exact_normalized_candidate" if same_title else "different_title_candidate",
                       "reconciliation_status": "manual_required", "observed_at": observed_at,
                       "asset_status": "NOT_INSPECTED", "claim_eligible": False,
                       "historical_review_status": "unreviewed"})
    return result


def inspect_item(identifier: str, body: dict, *, observed_at: str) -> dict:
    if not ITEM_ID.fullmatch(identifier) or not isinstance(body.get("metadata"), dict):
        raise ValueError("Invalid item metadata")
    files = body.get("files")
    if not isinstance(files, list):
        raise ValueError("Missing item file manifest")
    leads = []
    for file in files:
        if not isinstance(file, dict):
            continue
        name = file.get("name")
        if (file.get("source") != "original" or not isinstance(name, str)
                or not name.lower().endswith(ASSET_SUFFIXES) or len(name) > 300):
            continue
        leads.append({"file_name": name, "format": file.get("format"), "size": file.get("size"),
                      "provider_sha1": file.get("sha1"), "provider_md5": file.get("md5"),
                      "asset_status": "FILE_LISTED_UNVERIFIED", "download_permission": "UNKNOWN",
                      "full_text_verified": False})
    return {"source_id": "internet_archive", "source_record_id": identifier,
            "record_url": f"https://archive.org/details/{identifier}", "observed_at": observed_at,
            "metadata_title": body["metadata"].get("title"),
            "mediatype": body["metadata"].get("mediatype"), "file_leads": leads[:20],
            "file_leads_truncated": len(leads) > 20, "download_permission": "UNKNOWN",
            "full_text_verified": False, "claim_eligible": False,
            "historical_review_status": "unreviewed"}


def evaluate_archive(search_outcomes: list[dict], metadata_outcomes: list[dict]) -> dict:
    items = {item["source_record_id"] for outcome in search_outcomes
             for item in outcome.get("items", [])}
    files = {(outcome["identifier"], file["file_name"]) for outcome in metadata_outcomes
             for file in (outcome.get("item") or {}).get("file_leads", [])}
    return {"type": "ArchiveItemFollowupEvaluation", "source_id": "internet_archive",
            "titles_queried": len(search_outcomes),
            "searches_completed": sum(o["status"] == "completed" for o in search_outcomes),
            "searches_failed": sum(o["status"] == "failed" for o in search_outcomes),
            "distinct_item_candidates": len(items),
            "items_inspected": sum(o["status"] == "completed" for o in metadata_outcomes),
            "distinct_file_leads": len(files), "full_text_verified_editions": 0,
            "historical_review_status": "unreviewed", "claim_eligible": False,
            "limitations": ["Title matches require manual edition reconciliation.",
                            "A listed file does not establish complete accessible text or download rights."]}


def run_archive_campaign(config: dict, root: Path, *, fetch: Callable[[str], dict] = archive_json,
                         pause: Callable[[float], None] = time.sleep) -> dict:
    source = json.loads(Path(config["edition_report_path"]).read_text(encoding="utf-8"))
    available = {e["edition_id"]: e for o in source.get("outcomes", []) for e in o.get("editions", [])}
    selected = config.get("edition_ids")
    registry = Path(__file__).resolve().parents[4] / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
    sources = yaml.safe_load(registry.read_text(encoding="utf-8"))["sources"]
    registered = any(s.get("id") == "internet_archive" and s.get("bibliographic_capabilities", {}).get("search")
                     for s in sources)
    if (not registered or source.get("source_id") != "open_library" or config.get("authorized") is not True
            or config.get("source_id") != "internet_archive" or not isinstance(selected, list)
            or not 1 <= len(selected) <= 5 or len(selected) != len(set(selected))
            or not all(isinstance(value, str) and value in available for value in selected)
            or config.get("max_search_requests") != 4 or config.get("max_metadata_requests") != 2):
        raise ValueError("Invalid authorized Internet Archive plan")
    titles = list(dict.fromkeys(available[edition_id]["title"] for edition_id in selected))
    if len(titles) != 4:
        raise ValueError("Expected four distinct selected titles")
    queries = [(title, search_query(title)) for title in titles]
    source_digest = _digest(source)
    config_digest = _digest({**config, "edition_report_sha256": source_digest})
    root.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(root / "archive.sqlite", isolation_level=None, timeout=10)) as db:
        db.executescript("CREATE TABLE IF NOT EXISTS config (digest TEXT PRIMARY KEY);"
                         "CREATE TABLE IF NOT EXISTS calls (request_key TEXT PRIMARY KEY, url TEXT, at REAL);"
                         "CREATE TABLE IF NOT EXISTS cache (request_key TEXT PRIMARY KEY, body TEXT, at TEXT);"
                         "CREATE TABLE IF NOT EXISTS outcomes (request_key TEXT PRIMARY KEY, body TEXT);")
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT digest FROM config").fetchone()
        if row and row[0] != config_digest:
            db.rollback()
            raise ValueError("Immutable archive plan changed")
        db.execute("INSERT OR IGNORE INTO config VALUES (?)", (config_digest,))
        db.commit()

        def dispatch(key: str, url: str, transform: Callable[[dict, str], dict]) -> None:
            if db.execute("SELECT 1 FROM outcomes WHERE request_key=?", (key,)).fetchone():
                return
            db.execute("BEGIN IMMEDIATE")
            last = db.execute("SELECT MAX(at) FROM calls").fetchone()[0]
            now = time.time()
            db.execute("INSERT INTO calls VALUES (?,?,?)", (key, url, now))
            db.commit()
            pause(max(0, 1 - (now - last)) if last else 0)
            observed_at = datetime.now(UTC).isoformat()
            try:
                body = fetch(url)
                transformed = transform(body, observed_at)
                db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)", (key, json.dumps(body), observed_at))
                outcome = {"request_key": key, "status": "completed", "observed_at": observed_at,
                           "response_sha256": _digest(body), **transformed}
            except (OSError, ValueError, KeyError, TypeError) as exc:
                outcome = {"request_key": key, "status": "failed", "observed_at": observed_at,
                           "reason": f"{type(exc).__name__}: {exc}"}
            db.execute("INSERT OR IGNORE INTO outcomes VALUES (?,?)", (key, json.dumps(outcome)))

        for title, query in queries:
            key = "search:" + title
            url = "https://archive.org/advancedsearch.php?" + urlencode(
                [("q", query), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "mediatype"),
                 ("rows", 5), ("page", 1), ("output", "json")])
            dispatch(key, url, lambda body, at, title=title: {"title": title,
                     "provider_num_found": body.get("response", {}).get("numFound"),
                     "items": item_candidates(title, body, observed_at=at)})
        search_outcomes = [json.loads(row[0]) for row in db.execute(
            "SELECT body FROM outcomes WHERE request_key LIKE 'search:%' ORDER BY rowid")]
        for outcome in search_outcomes:
            if outcome.get("status") == "completed" and "provider_num_found" not in outcome:
                cached = db.execute("SELECT body FROM cache WHERE request_key=?", (outcome["request_key"],)).fetchone()
                if cached:
                    outcome["provider_num_found"] = json.loads(cached[0]).get("response", {}).get("numFound")
        exact = list(dict.fromkeys(item["source_record_id"] for outcome in search_outcomes
                   for item in outcome.get("items", []) if item["title_relation"] == "exact_normalized_candidate"))
        for identifier in exact[:2]:
            key = "metadata:" + identifier
            dispatch(key, f"https://archive.org/metadata/{identifier}",
                     lambda body, at, identifier=identifier: {"identifier": identifier,
                     "item": inspect_item(identifier, body, observed_at=at)})
        metadata_outcomes = [json.loads(row[0]) for row in db.execute(
            "SELECT body FROM outcomes WHERE request_key LIKE 'metadata:%' ORDER BY rowid")]
        requests = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
    report = {"type": "ArchiveItemFollowupReport", "source_id": "internet_archive",
              "config_sha256": config_digest, "edition_report_sha256": source_digest,
              "search_outcomes": search_outcomes, "metadata_outcomes": metadata_outcomes,
              "evaluation": evaluate_archive(search_outcomes, metadata_outcomes),
              "metrics": {"requests": requests, "max_requests": 6, "llm_tokens": 0},
              "generated_at": datetime.now(UTC).isoformat(), "claim_eligible": False}
    (root / "archive-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
