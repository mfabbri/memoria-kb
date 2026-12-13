"""Bounded, offline-first bibliographic discovery contracts (T94-T97)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

from .bibliographic_preview import build_bibliographic_preview


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def open_library_capabilities() -> dict:
    return {"source_id": "open_library", "search": "VERIFIED", "metadata": "VERIFIED",
            "verification_method": "official_documentation_and_offline_contract_tests",
            "evidence_url": "https://openlibrary.org/dev/docs/api/search",
        "asset_access": "DEFERRED", "fetch_content": "UNSUPPORTED", "runtime_probe": "NOT_RUN"}


def open_library_metadata(key: str, fetch_metadata: Callable[[str], dict]) -> dict:
    """Resolve an explicit qualified work/edition key using injected transport."""
    import re

    if not re.fullmatch(r"/(works/OL[0-9]+W|books/OL[0-9]+M)", key):
        raise ValueError("Invalid Open Library identifier")
    body = fetch_metadata("https://openlibrary.org" + key + ".json")
    if not isinstance(body, dict) or body.get("key") != key or not body.get("title"):
        raise ValueError("Metadata identity mismatch")
    return {"source_id": "open_library", "source_record_id": key,
            "metadata": body, "snapshot_sha256": _digest(body), "claim_eligible": False,
            "review_status": "unreviewed"}


class RateLimitedError(Exception):
    def __init__(self, retry_after: float = 0) -> None:
        self.retry_after = retry_after
        super().__init__("Rate limited")


def bounded_request(fetch: Callable[[], dict], *, budget: dict, max_retries: int = 1,
                    pause: Callable[[float], None] = time.sleep) -> dict:
    """Count every call before dispatch; only 429/timeouts are retried."""
    if max_retries < 0 or max_retries > 3:
        raise ValueError("Invalid retry limit")
    for retry in range(max_retries + 1):
        if budget["used"] >= budget["limit"]:
            raise ValueError("Request budget exhausted")
        budget["used"] += 1
        try:
            return fetch()
        except RateLimitedError as exc:
            if retry == max_retries:
                raise
            pause(min(max(exc.retry_after, 0), 60))
        except TimeoutError:
            if retry == max_retries:
                raise
            pause(min(2 ** retry, 10))
    raise AssertionError("unreachable")


def open_library_search(query: str, fetch_page: Callable[[str, int], dict], *, max_pages: int = 2,
                        page_size: int = 25, request_budget: int = 6,
                        max_retries: int = 1, pause: Callable[[float], None] = time.sleep) -> dict:
    """The caller supplies transport. This function cannot initiate network I/O."""
    if not query.strip() or not 1 <= max_pages <= 3 or not 1 <= page_size <= 100:
        raise ValueError("Invalid bounded search")
    records: list[dict] = []
    pages = []
    page_fingerprints = set()
    budget = {"used": 0, "limit": request_budget}
    for page in range(1, max_pages + 1):
        response = bounded_request(lambda current_page=page: fetch_page(query, current_page), budget=budget,
                                   max_retries=max_retries, pause=pause)
        if not isinstance(response, dict) or not isinstance(response.get("docs"), list):
            raise ValueError("Invalid Open Library search payload")
        docs = response["docs"]
        if page > 1 and docs and pages and _digest(docs) in page_fingerprints:
            raise ValueError("Repeated result page")
        page_fingerprints.add(_digest(docs))
        if len(docs) > page_size:
            raise ValueError("Page exceeds requested limit")
        pages.append(page)
        for doc in docs:
            if not isinstance(doc, dict) or not isinstance(doc.get("key"), str) or not isinstance(doc.get("title"), str):
                raise ValueError("Open Library item lacks key/title")
            isbn = doc.get("isbn")
            # Search results are work-level; ISBN lists cannot identify the edition.
            records.append({"source_id": "open_library", "source_record_id": doc["key"],
                            "title": doc["title"], "authors": doc.get("author_name", []),
                            "institution": "Open Library", "record_url": "https://openlibrary.org" + doc["key"],
                            "work_key": doc["key"], "isbn_candidates": isbn if isinstance(isbn, list) else [],
                            "availability": "ACCESS_UNVERIFIED"})
        if len(docs) < page_size:
            break
    return {"source_id": "open_library", "query": query, "pages": pages, "records": records,
            "request_count": budget["used"], "next_page": pages[-1] + 1 if len(pages) == max_pages and len(docs) == page_size else None}


def federate(queries: list[dict], providers: dict[str, Callable[[str], dict]], *, max_requests: int) -> dict:
    if not 0 <= max_requests <= 1000:
        raise ValueError("Invalid request budget")
    outcomes, records, used = [], [], 0
    for item in queries:
        source, query = item["source_id"], item["query"]
        if used >= max_requests:
            outcomes.append({"source_id": source, "query": query, "status": "BUDGET_EXHAUSTED"})
            continue
        provider = providers.get(source)
        if provider is None:
            outcomes.append({"source_id": source, "query": query, "status": "UNSUPPORTED"})
            continue
        used += 1
        try:
            result = provider(query)
            batch = result["records"]
            if not isinstance(batch, list):
                raise ValueError("Invalid records")
            build_bibliographic_preview({"schema_version": "1", "records": batch})
            if any(row["source_id"] != source for row in batch):
                raise ValueError("Provider source attribution mismatch")
            records.extend(batch)
            outcomes.append({"source_id": source, "query": query, "status": "OK", "record_count": len(batch)})
        except (TimeoutError, ValueError, KeyError, TypeError) as exc:
            outcomes.append({"source_id": source, "query": query, "status": "ERROR", "reason": type(exc).__name__})
    unique = {}
    for record in records:
        key = (record.get("source_id"), record.get("source_record_id"))
        if key in unique and unique[key] != record:
            raise ValueError("Conflicting payload for the same source record")
        unique[key] = record
    preview = build_bibliographic_preview({"schema_version": "1", "records": list(unique.values())})
    return {"type": "FederatedBibliographicPreview", "config_sha256": _digest(queries),
            "requests_reserved": used, "outcomes": outcomes, "preview": preview, "network_used": False}


ACCESS = {"METADATA_ONLY", "FULL_TEXT_AVAILABLE", "PARTIAL_PREVIEW", "BORROW_REQUIRED",
          "RESTRICTED_ACCESS", "ACCESS_UNVERIFIED", "UNAVAILABLE"}
TEXT = {"UNKNOWN", "SCAN_ONLY", "TEXT_LAYER_AVAILABLE"}
PERMISSION = {"ALLOWED", "DENIED", "UNKNOWN"}


def assess_asset(item: dict) -> dict:
    access = item.get("access_status", "ACCESS_UNVERIFIED")
    text = item.get("text_status", "UNKNOWN")
    permission = item.get("download_permission", "UNKNOWN")
    if access not in ACCESS or text not in TEXT or permission not in PERMISSION:
        raise ValueError("Unknown availability state")
    # A provider claim alone does not verify access. Require an explicit probe
    # receipt; a fixture may supply one, but never turn it into historical proof.
    probe = item.get("probe_receipt")
    expected_host = urlparse(str(item.get("evidence_url", ""))).hostname
    final_host = urlparse(str(probe.get("final_url", ""))).hostname if isinstance(probe, dict) else None
    content_type = str(probe.get("content_type", "")).split(";", 1)[0].lower() if isinstance(probe, dict) else ""
    fixture_passed = bool(isinstance(probe, dict) and probe.get("status_code") == 200
                          and probe.get("final_url") == item.get("evidence_url")
                          and expected_host and expected_host == final_host
                          and content_type in {"application/pdf", "text/plain", "application/epub+zip", "application/xml"}
                          and item.get("verified_at") and item.get("method"))
    return {"asset_id": item["asset_id"], "holding_id": item.get("holding_id"), "access_status": access, "text_status": text,
            "download_permission": permission, "verification_status": "UNVERIFIED",
            "probe_fixture_passed": fixture_passed,
            "method": item.get("method"), "verified_at": item.get("verified_at"),
            "evidence_url": item.get("evidence_url"), "probe_receipt": probe,
            "claim_eligible": False}


def probe_asset(url: str, transport: Callable[[str], dict], *, allowed_hosts: set[str],
                budget: dict, now: datetime | None = None) -> dict:
    """Validate a bounded probe response. A successful probe proves reachability only."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts or parsed.username or parsed.password:
        raise ValueError("Asset URL not allowed")
    response = bounded_request(lambda: transport(url), budget=budget, max_retries=0)
    final = urlparse(response.get("final_url", ""))
    if final.scheme != "https" or final.hostname not in allowed_hosts:
        raise ValueError("Asset redirect outside allowlist")
    timestamp = now or datetime.now(UTC)
    mime = str(response.get("content_type", "")).split(";", 1)[0].lower()
    prefix = response.get("prefix", b"")
    valid = (response.get("status_code") in (200, 206)
             and ((mime == "application/pdf" and prefix.startswith(b"%PDF-"))
                  or (mime == "text/plain" and isinstance(prefix, bytes) and bool(prefix))))
    return {"url": url, "final_url": response["final_url"], "reachable_document": valid,
            "method": "bounded_prefix_probe", "checked_at": timestamp.isoformat(),
            "access_status": "ACCESS_UNVERIFIED", "text_status": "UNKNOWN",
            "download_permission": "UNKNOWN", "content_type": mime,
            "claim_eligible": False, "full_text_verified": False}


def catalog_snapshot(path: Path, preview: dict, assets: list[dict]) -> dict:
    if path.suffix.lower() != ".json" or path.name == "evidence.sqlite":
        raise ValueError("Separate JSON discovery catalog required")
    assessed = [assess_asset(item) for item in assets]
    data = {"schema_version": "1", "preview": preview, "assets": assessed,
            "snapshot_sha256": _digest({"preview": preview, "assets": assessed})}
    if path.exists():
        previous = json.loads(path.read_text(encoding="utf-8"))
        if previous != data:
            raise ValueError("Existing discovery snapshot differs; use a new path")
        return data
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def rank_editions(preview: dict, terms: list[str], *, weights: dict | None = None) -> list[dict]:
    weights = weights or {"title": 3, "description": 1}
    ranked = []
    for edition in preview["editions"]:
        reasons = []
        score = 0
        for field in ("title", "description"):
            value = str(edition.get(field, "")).casefold()
            matches = sorted({term.casefold() for term in terms if term.strip() and term.casefold() in value})
            if matches:
                points = int(weights.get(field, 0)) * len(matches)
                score += points
                reasons.append({"field": field, "terms": matches, "points": points})
        ranked.append({"edition_id": edition["edition_id"], "relevance_score": score,
                       "reasons": reasons, "historical_reliability": "unknown"})
    return sorted(ranked, key=lambda row: (-row["relevance_score"], row["edition_id"]))


def campaign_checkpoint(db_path: Path, campaign_id: str, config: dict, attempt_id: str,
                        *, max_attempts: int, outcome: str | None = None) -> dict:
    """Atomic reservation; caller executes no network operation here."""
    if max_attempts < 0 or not campaign_id or not attempt_id:
        raise ValueError("Invalid campaign or budget")
    if not config.get("offline_fixture", False) and attempt_id not in config.get("approved_attempts", []):
        raise ValueError("Attempt lacks explicit authorization")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path, timeout=10, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS campaigns (id TEXT PRIMARY KEY, config_hash TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS attempts (campaign_id TEXT, attempt_id TEXT, status TEXT, created_at TEXT, PRIMARY KEY(campaign_id,attempt_id))")
        config_hash = _digest(config)
        db.execute("INSERT OR IGNORE INTO campaigns VALUES (?,?)", (campaign_id, config_hash))
        if db.execute("SELECT config_hash FROM campaigns WHERE id=?", (campaign_id,)).fetchone()[0] != config_hash:
            raise ValueError("Campaign config changed")
        row = db.execute("SELECT status FROM attempts WHERE campaign_id=? AND attempt_id=?", (campaign_id, attempt_id)).fetchone()
        used = db.execute("SELECT COUNT(*) FROM attempts WHERE campaign_id=?", (campaign_id,)).fetchone()[0]
        if outcome is not None:
            if row is None or outcome not in {"completed", "failed", "cancelled"}:
                raise ValueError("Cannot finish unreserved attempt")
            if row[0] == "reserved":
                db.execute("UPDATE attempts SET status=? WHERE campaign_id=? AND attempt_id=?", (outcome, campaign_id, attempt_id))
            status = db.execute("SELECT status FROM attempts WHERE campaign_id=? AND attempt_id=?", (campaign_id, attempt_id)).fetchone()[0]
        elif row:
            status = row[0]
        elif used >= max_attempts:
            status = "budget_exhausted"
        else:
            db.execute("INSERT INTO attempts VALUES (?,?,?,?)", (campaign_id, attempt_id, "reserved", datetime.now(UTC).isoformat()))
            used += 1
            status = "reserved"
        db.commit()
    return {"campaign_id": campaign_id, "attempt_id": attempt_id, "status": status,
            "attempts_consumed": used, "max_attempts": max_attempts, "config_sha256": config_hash,
            "execution_allowed": False}


def campaign_status(db_path: Path, campaign_id: str) -> dict:
    if not db_path.exists():
        raise ValueError("Campaign ledger does not exist")
    with closing(sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)) as db:
        config_row = db.execute("SELECT config_hash FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
        if config_row is None:
            raise ValueError("Unknown campaign")
        rows = db.execute("SELECT attempt_id,status FROM attempts WHERE campaign_id=? ORDER BY attempt_id", (campaign_id,)).fetchall()
        request_table = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='requests'").fetchone()
        requests_consumed = db.execute("SELECT COUNT(*) FROM requests WHERE campaign_id=?", (campaign_id,)).fetchone()[0] if request_table else 0
    return {"campaign_id": campaign_id, "config_sha256": config_row[0],
            "attempts": [{"attempt_id": item, "status": status} for item, status in rows],
            "attempts_consumed": len(rows), "requests_consumed": requests_consumed,
            "execution_allowed": False}


def campaign_plan(config: dict) -> dict:
    sources = config.get("sources", [])
    queries = config.get("queries", [])
    if not isinstance(sources, list) or not isinstance(queries, list):
        raise ValueError("Invalid campaign sources or queries")
    attempts = [{"attempt_id": _digest([source, query])[:20], "source_id": source,
                 "query": query, "status": "needs_authorization"}
                for source in sources for query in queries]
    return {"config_sha256": _digest(config), "attempts": attempts,
            "attempt_count": len(attempts), "execution_allowed": False}


def reserve_campaign_request(db_path: Path, campaign_id: str, attempt_id: str,
                             request_id: str, *, max_requests: int) -> dict:
    """Persist a request debit before dispatch; request IDs make restart idempotent."""
    if max_requests < 0 or not request_id or not db_path.exists():
        raise ValueError("Invalid request reservation")
    with closing(sqlite3.connect(db_path, timeout=10, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS requests (campaign_id TEXT, request_id TEXT, attempt_id TEXT, PRIMARY KEY(campaign_id,request_id))")
        attempt = db.execute("SELECT status FROM attempts WHERE campaign_id=? AND attempt_id=?", (campaign_id, attempt_id)).fetchone()
        if attempt is None or attempt[0] != "reserved":
            raise ValueError("Request needs a reserved attempt")
        existing = db.execute("SELECT attempt_id FROM requests WHERE campaign_id=? AND request_id=?", (campaign_id, request_id)).fetchone()
        used = db.execute("SELECT COUNT(*) FROM requests WHERE campaign_id=?", (campaign_id,)).fetchone()[0]
        if existing is not None:
            if existing[0] != attempt_id:
                raise ValueError("Request ID collision")
            status = "already_reserved"
        elif used >= max_requests:
            status = "budget_exhausted"
        else:
            db.execute("INSERT INTO requests VALUES (?,?,?)", (campaign_id, request_id, attempt_id))
            used += 1
            status = "reserved"
        db.commit()
    return {"campaign_id": campaign_id, "attempt_id": attempt_id, "request_id": request_id,
            "status": status, "requests_consumed": used, "max_requests": max_requests,
            "execution_allowed": False}


def catalog_query(path: Path, term: str) -> dict:
    path = path.resolve(strict=True)
    raw = path.read_bytes()
    data = json.loads(raw)
    if (not isinstance(term, str) or not term.strip() or not isinstance(data, dict)
            or data.get("snapshot_sha256") != _digest({"preview": data.get("preview"), "assets": data.get("assets")})):
        raise ValueError("Invalid query or discovery snapshot")
    preview = data["preview"]
    if not isinstance(preview, dict):
        raise ValueError("Invalid discovery preview")
    editions = preview.get("editions")
    assertions = preview.get("metadata_assertions", [])
    holdings = preview.get("holdings", [])
    for rows in (editions, assertions, holdings):
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("Invalid discovery preview records")
    snapshot = {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                "snapshot_sha256": data["snapshot_sha256"]}
    matches = []
    for edition in editions:
        edition_id = edition["edition_id"]
        title_assertions = [row for row in assertions
                            if row.get("edition_id") == edition_id and row.get("field") == "title"]
        titles = [edition.get("title", "")] + [row.get("value", "") for row in title_assertions]
        matched_titles = [
            {"value": title, "assertions": [row for row in title_assertions if row.get("value") == title]}
            for title in dict.fromkeys(title for title in titles if isinstance(title, str))
            if term.casefold() in title.casefold()
        ]
        if matched_titles:
            matches.append({"edition": edition, "matched_titles": matched_titles,
                            "holdings": [row for row in holdings if row.get("edition_id") == edition_id]})
    return {"query": term, "editions": [row["edition"] for row in matches],
            "matches": matches, "snapshot": snapshot, "source": "external_catalog",
            "claim_eligible": False, "network_used": False}
