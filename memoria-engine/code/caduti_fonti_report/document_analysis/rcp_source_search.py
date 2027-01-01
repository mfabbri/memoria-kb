"""One name search on a registry source: one attempt, one request, candidates only.

The source declares what the host may fill in (``rcp_search``). Nothing here logs in, follows a
candidate, reads the archival cache, registers a document or creates a claim.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urlencode, urljoin, urlsplit

from ..source_consultation import run_consultation, validate_plan

MAX_VALUE_CHARS = 100
MAX_CANDIDATES = 20
_LAYOUT_KEYS = ("name_field", "surname_field", "name_order")
_NOT_SHOWN = {"script", "style", "noscript", "template"}


def search_url(source: dict[str, Any], fields: object) -> str:
    """The URL for the fields the host filled in; raises ValueError outside what the source declares."""
    policy = source.get("rcp_search")
    if not isinstance(policy, dict):
        raise ValueError("source_search_policy_unavailable")
    if (not isinstance(fields, dict) or not fields or not set(fields) <= set(policy.get("fields", []))
            or any(not isinstance(value, str) or value != value.strip() or not value
                   or len(value) > MAX_VALUE_CHARS or not value.isprintable() for value in fields.values())):
        raise ValueError("invalid_source_search_fields")
    if not set(fields) & set(policy.get("name_fields", [])):
        raise ValueError("source_search_needs_a_name")
    form = {key: value for key, value in (source.get("form") or {}).items() if key not in _LAYOUT_KEYS}
    return source["url_template"] + "?" + urlencode(sorted({**form, **fields}.items()))


def _plan(source_id: str, url: str, policy: dict, authorization_ref: str) -> tuple[dict, dict]:
    policies = {source_id: {"exact_urls": [url], "curl_transport": bool(policy.get("curl_transport")),
                            "min_interval_seconds": policy.get("min_interval_seconds", 1)}}
    item = {"source_id": source_id, "url": url,
            "transport": "curl" if policy.get("curl_transport") else "http"}
    plan = {"authorization": authorization_ref, "max_requests": 1, "allow_browser": False, "items": [item]}
    return validate_plan(plan, policies), policies


class _Anchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors: list[tuple[str, str]] = []
        self.text: list[str] = []
        self._href: str | None = None
        self._title: list[str] = []
        self._hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in _NOT_SHOWN:
            self._hidden += 1
        elif tag == "a":
            self._href, self._title = dict(attrs).get("href"), []

    def handle_endtag(self, tag):
        if tag in _NOT_SHOWN and self._hidden:
            self._hidden -= 1
        elif tag == "a" and self._href:
            self.anchors.append((self._href, " ".join(" ".join(self._title).split())))
            self._href = None

    def handle_data(self, data):
        if not self._hidden:
            self.text.append(data)
            if self._href:
                self._title.append(data)


def _read_results(content: str, url: str, policy: dict) -> tuple[list[dict[str, str]], bool, int | None]:
    """Candidate links of a result page, whether it says there are none, and the total it declares."""
    page = _Anchors()
    page.feed(content)
    found: dict[str, str] = {}
    for href, title in page.anchors:
        try:
            link = urldefrag(urljoin(url, href)).url
            parts = urlsplit(link)
        except ValueError:  # a malformed href on the page is not a candidate
            continue
        if (parts.scheme == "https" and parts.netloc == urlsplit(url).netloc
                and any(path in parts.path for path in policy.get("candidate_paths", []))):
            found[link] = found.get(link) or title[:200]
    text = " ".join(" ".join(page.text).split()).casefold()
    # Whole words only: "0 risultati" must not match "10 risultati".
    says_none = any(re.search(rf"(?<![\w.,]){re.escape(phrase.casefold())}(?!\w)", text)
                    for phrase in policy.get("no_results_text", []))
    pattern = policy.get("total_pattern")
    counted = re.search(pattern, " ".join(" ".join(page.text).split()), re.IGNORECASE) if pattern else None
    total = int(counted.group(1)) if counted else None
    says_none = says_none or total == 0
    return [{"title": title, "url": link} for link, title in found.items()], says_none, total


def search_source(payload: dict[str, Any], *, source: dict, data_root: Path, campaign_id: str,
                  authorization_ref: str, http=None, sleep=time.sleep) -> dict[str, Any]:
    """Send at most one search request and return its candidates, unreviewed."""
    source_id, fields, policy = payload["source_id"], payload["fields"], source["rcp_search"]
    url = search_url(source, fields)
    plan, policies = _plan(source_id, url, policy, authorization_ref)
    key = hashlib.sha256(json.dumps([campaign_id, plan], sort_keys=True).encode()).hexdigest()[:24]
    target = Path(data_root) / "risultati" / "runs" / "rcp-search" / key
    sleep(float(policy.get("min_interval_seconds", 1)))
    report = run_consultation(plan, target / "ledger.json", policies=policies, http=http,
                              capture_path=target / "capture.txt")
    item = report["results"][0]
    base = {"source_id": source_id, "fields": fields, "url": url, "receipt_directory": str(target),
            "claim_eligible": False, "identity_resolved": False, "review_status": "unreviewed"}
    if item["status"] != "success":
        diagnostic = item.get("diagnostic") or {}
        status = ("denied" if diagnostic.get("http_status") in (401, 403, 429) else
                  "failed" if diagnostic else "indeterminate")
        return {**base, "status": status, "diagnostic": diagnostic}
    candidates, says_none, total = _read_results(item["content"], url, policy)
    base["content_sha256"] = item["content_sha256"]
    # A page with neither results nor an explicit "none" is not evidence of absence.
    if not candidates and not says_none:
        return {**base, "status": "failed", "blockers": ["unrecognized_result_page"]}
    return {**base, "status": "completed" if candidates else "no_result",
            "candidates": candidates[:MAX_CANDIDATES], "candidate_count": len(candidates),
            "total_results": total,
            "possibly_truncated": (total > len(candidates) if total is not None
                                   else len(candidates) >= int(policy.get("page_size", MAX_CANDIDATES)))}
