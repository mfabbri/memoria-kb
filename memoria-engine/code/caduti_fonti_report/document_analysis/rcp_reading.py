"""Text the research host may read: indexed corpus pages and authorized public URLs.

Reading never registers a document, creates a claim or closes a review.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urljoin

from ..source_consultation import run_consultation, validate_plan

MAX_PAGE_CHARS = 8000
MAX_CONSULT_CHARS = 16000
MAX_LINKS = 60
MAX_LINK_CHARS = 500
STOP_STATUSES = (401, 403, 429)


def valid_read_payload(payload: object) -> bool:
    if not isinstance(payload, dict) or not set(payload).issubset(
            {"document_id", "page_id", "offset", "limit", "char_offset", "index_fingerprint"}):
        return False
    document_id, page_id = payload.get("document_id"), payload.get("page_id")
    offset, limit = payload.get("offset", 0), payload.get("limit", 3)
    char_offset = payload.get("char_offset", 0)
    return (type(char_offset) is int and char_offset >= 0 and isinstance(document_id, str) and bool(document_id.strip()) and len(document_id) <= 512
            and (page_id is None or (isinstance(page_id, str) and bool(page_id) and len(page_id) <= 512))
            and type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= 5)


def read_corpus_pages(index: Path, payload: dict[str, Any], fingerprint: str) -> dict[str, Any]:
    """Return the indexed text of one document, in index order, with its provenance."""
    with closing(sqlite3.connect(Path(index).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(
            "SELECT path,page_id,text,metadata FROM pages WHERE document_id=? ORDER BY rowid",
            (payload["document_id"],),
        ).fetchall()
    numbered = list(enumerate(rows))
    if payload.get("page_id") is not None:
        numbered = [item for item in numbered if item[1][1] == payload["page_id"]]
    offset, limit = payload.get("offset", 0), payload.get("limit", 3)
    pages = []
    for position, (path, page_id, text, metadata) in numbered[offset:offset + limit]:
        meta = json.loads(metadata)
        start = payload.get("char_offset", 0)
        end = start + MAX_PAGE_CHARS
        pages.append({"position": position, "page_id": page_id, "path": path, "char_offset": start,
                      "text": text[start:end], "text_truncated": len(text) > end,
                      "next_char_offset": end if len(text) > end else None,
                      "transcription_method": meta.get("transcription_method"),
                      "text_sha256": meta.get("text_sha256"), "confidence": meta.get("confidence"),
                      "kind": meta.get("kind"), "artifact_sha256": meta.get("artifact_sha256"),
                      "archival_reference": meta.get("archival_reference"), "raw_file": meta.get("raw_file"),
                      "ocr_quality_status": meta.get("ocr_quality_status"),
                      "page_ranges": meta.get("page_ranges", []),
                      "review_status": meta.get("review_status")})
    return {"status": "COMPLETED" if pages else "NO_RESULT", "document_id": payload["document_id"],
            "document_page_count": len(rows), "matching_page_count": len(numbered), "pages": pages,
            "next_offset": offset + len(pages) if offset + len(pages) < len(numbered) else None,
            "index_fingerprint": fingerprint, "network_used": False, "claim_eligible": False}


class _Page(HTMLParser):
    """Visible text and links of a page; `content_id` marks the element a source keeps its content in."""

    def __init__(self, content_id: str | None = None):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[str] = []
        self.content_parts: list[str] = []
        self.content_links: list[str] = []
        self.content_closed = False
        self._content_id = content_id
        self._content_tag: str | None = None
        self._depth = 0
        self._hidden = 0

    def _add(self, text):
        self.parts.append(text)
        if self._depth:
            self.content_parts.append(text)

    def handle_starttag(self, tag, attrs):
        if self._depth and tag == self._content_tag:
            self._depth += 1
        elif self._content_id and self._content_tag is None and dict(attrs).get("id") == self._content_id:
            self._content_tag, self._depth = tag, 1
        if tag in {"script", "style", "noscript"}:
            self._hidden += 1
        elif tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
                if self._depth:
                    self.content_links.append(href)
        elif tag in {"br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4"}:
            self._add("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self._hidden:
            self._hidden -= 1
        if self._depth and tag == self._content_tag:
            self._depth -= 1
            self.content_closed = not self._depth

    def handle_data(self, data):
        if not self._hidden:
            self._add(data)


def _readable(parts: list[str]) -> str:
    lines = (" ".join(line.split()) for line in "".join(parts).splitlines())
    return "\n".join(line for line in lines if line)


def _page_text(content: str, content_id: str | None) -> tuple[str, list[str], dict | None]:
    """Keep the source's content element when it is found and closed; otherwise keep the whole page."""
    page = _Page(content_id)
    page.feed(content)
    whole = _readable(page.parts)
    if not content_id:
        return whole, page.links, None
    kept = _readable(page.content_parts)
    applied = page.content_closed and bool(kept)
    report = {"rule": "element_id:" + content_id, "applied": applied,
              "removed_chars": len(whole) - len(kept) if applied else 0}
    # Menu links stay usable for navigation, after the ones the content points to.
    links = page.content_links + page.links if applied else page.links
    return (kept if applied else whole), links, report


def consultation_plan(source_id: str, url: str, policy: dict, authorization_ref: str,
                      pdf_terms: list[str] | None = None) -> dict[str, Any]:
    """Build and validate the single-request plan; raises when the URL is outside policy."""
    item: dict[str, Any] = {"source_id": source_id, "url": url,
                            "transport": "curl" if policy.get("curl_transport") else "http"}
    if pdf_terms:
        item["pdf_terms"] = pdf_terms
    plan = {"authorization": authorization_ref, "max_requests": 1, "allow_browser": False, "items": [item]}
    return validate_plan(plan, {source_id: policy})


def _allowed_links(base: str, hrefs: list[str], source_id: str, policy: dict) -> list[str]:
    result: list[str] = []
    for href in hrefs:
        try:
            url = urldefrag(urljoin(base, href)).url
            consultation_plan(source_id, url, policy, "link-filter")
        except ValueError:
            continue
        if url != base and url not in result and len(url) <= MAX_LINK_CHARS:
            result.append(url)
        if len(result) == MAX_LINKS:
            break
    return result


def _pdf_excerpt(content: str, pdf: dict) -> tuple[str, dict]:
    """Give every selected page a share of the limit, centred on its first matched term."""
    selected = pdf.get("selected_pages") or []
    share = MAX_CONSULT_CHARS // max(1, len(selected)) - 1
    excerpts, locations, position = [], [], 0
    for location in selected:
        page = content[location["start"]:location["end"]]
        found = [page.casefold().find(term.casefold()) for term in location.get("matched_terms", [])]
        start = max(0, min((value for value in found if value >= 0), default=0) - 500)
        excerpt = page[start:start + share]
        excerpts.append(excerpt)
        locations.append({**location, "start": position, "end": position + len(excerpt),
                          "page_offset": start, "truncated": len(excerpt) < len(page)})
        position += len(excerpt) + 1
    return "\f".join(excerpts), {**pdf, "selected_pages": locations}


def consult_url(payload: dict[str, Any], *, policy: dict, data_root: Path, campaign_id: str,
                authorization_ref: str, http=None, sleep=time.sleep) -> dict[str, Any]:
    """Send at most one request for one authorized URL and return its readable text."""
    source_id, url = payload["source_id"], payload["url"]
    plan = consultation_plan(source_id, url, policy, authorization_ref, payload.get("pdf_terms"))
    key = hashlib.sha256(json.dumps([campaign_id, plan], sort_keys=True).encode()).hexdigest()[:24]
    target = Path(data_root) / "risultati" / "runs" / "rcp-consult" / key
    sleep(float(policy.get("min_interval_seconds", 1)))  # one request per action: pace them here
    report = run_consultation(plan, target / "ledger.json", policies={source_id: policy},
                              http=http, capture_path=target / "capture.txt")
    item = report["results"][0]
    base = {"source_id": source_id, "url": url, "receipt_directory": str(target),
            "claim_eligible": False}
    if item["status"] != "success":
        diagnostic = item.get("diagnostic") or {}
        status = ("denied" if diagnostic.get("http_status") in (401, 403, 429) else
                  "failed" if diagnostic else "indeterminate")
        return {**base, "status": status, "consultation_status": item["status"], "diagnostic": diagnostic}
    content, pdf = item["content"], item.get("pdf")
    links: list[str] = []
    truncated = len(content) > MAX_CONSULT_CHARS
    if pdf is not None:
        text, pdf = _pdf_excerpt(content, pdf)
    elif "<" in content:
        text, hrefs, cleaning = _page_text(content, policy.get("content_element_id"))
        if cleaning:
            base["content_cleaning"] = cleaning
        links = _allowed_links(url, hrefs, source_id, policy)
        truncated = len(text) > MAX_CONSULT_CHARS
    else:
        text = content
    return {**base, "status": "completed", "text": text[:MAX_CONSULT_CHARS],
            "text_truncated": truncated, "content_sha256": item["content_sha256"],
            "pdf": pdf, "links": links}
