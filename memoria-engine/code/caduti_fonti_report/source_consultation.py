"""Public URL consultation. No archival registration or claim creation."""
from __future__ import annotations

import hashlib
import io
import json
import os
import ssl
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

from .http_utils import build_secure_opener, secure_urlopen, transport_diagnostic

MAX_BYTES = 2_000_000
ROOT = Path(__file__).resolve().parents[3]
REGISTRY = ROOT / "memoria-sources/registry/camalanca_fonti.yaml"


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _policies():
    registry = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    return {s["id"]: s["public_consultation"] for s in registry["sources"] if "public_consultation" in s}


def validate_plan(plan, policies):
    if not isinstance(plan, dict) or not isinstance(plan.get("authorization"), str) or not plan["authorization"].strip():
        raise ValueError("Explicit authorization reference required")
    budget = plan.get("max_requests")
    if type(budget) is not int or not 1 <= budget <= 100:
        raise ValueError("max_requests must be between 1 and 100")
    if type(plan.get("allow_browser", False)) is not bool:
        raise ValueError("allow_browser must be boolean")
    items = plan.get("items")
    if not isinstance(items, list) or not items or len(items) > 100:
        raise ValueError("A bounded list of items is required")
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Each item must be an object")
        source, url = item.get("source_id"), item.get("url")
        if source not in policies or not isinstance(url, str) or url in seen:
            raise ValueError("Unknown source or duplicate URL")
        parts = urlsplit(url)
        if (parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.port or parts.fragment
                or ".." in unquote(parts.path).split("/") or "\\" in unquote(parts.path)):
            raise ValueError("Only public HTTPS URLs without credentials or fragments are allowed")
        prefixes = policies[source].get("url_prefixes", [])
        if not (url in policies[source].get("exact_urls", []) or
                any(url == p if "?" in p else url.startswith(p) and not parts.query for p in prefixes)):
            raise ValueError("URL outside source policy")
        transport = item.get("transport", "http")
        if transport not in {"http", "curl"} or (transport == "curl" and not policies[source].get("curl_transport")):
            raise ValueError("Transport outside source policy")
        terms = item.get("pdf_terms", [])
        if (not isinstance(terms, list) or len(terms) > 10
                or any(not isinstance(term, str) or not term.strip() or len(term) > 80 for term in terms)
                or (terms and not parts.path.lower().endswith(".pdf"))):
            raise ValueError("Invalid PDF search terms")
        if item.get("primary", "http") not in {"http", "tool_error", "success", "denied", "authentication", "rate_limit", "stopped"}:
            raise ValueError("Unknown primary outcome")
        seen.add(url)
    return plan


@contextmanager
def _locked_ledger(path, plan):
    path = Path(path).resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError("Ledger must be outside the repository")
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(path.suffix + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ValueError("Ledger locked; inspect interrupted run before recovery") from None
    os.close(fd)
    try:
        if path.exists():
            ledger = json.loads(path.read_text(encoding="utf-8"))
            if ledger.get("plan_sha256") != _digest(plan):
                raise ValueError("Ledger plan changed")
        else:
            ledger = {"schema_version": 1, "plan_sha256": _digest(plan), "attempts": []}

        def save():
            temporary = path.with_suffix(path.suffix + ".new")
            with temporary.open("w", encoding="utf-8") as stream:
                json.dump(ledger, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)

        yield ledger, save
    finally:
        lock.unlink()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect outside consultation", headers, fp)


def _http(url):
    request = urllib.request.Request(url, headers={"User-Agent": "MeMoRiA/1.0"})
    with secure_urlopen(request, opener=build_secure_opener(_NoRedirect()), max_429_retries=0) as response:
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Response exceeds consultation limit")
        if urlsplit(url).path.lower().endswith(".pdf"):
            return data
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _curl(url):
    """One verified HTTPS request, with no redirects, retries or curlrc."""
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "response"
        command = [
            "curl.exe", "-q", "--silent", "--show-error", "--globoff", "--proto", "=https",
            "--max-redirs", "0", "--retry", "0", "--max-time", "20",
            "--max-filesize", str(MAX_BYTES), "--user-agent", "MeMoRiA/1.0",
            "--output", str(target), "--write-out", "%{http_code}", "--", url,
        ]
        result = subprocess.run(command, capture_output=True, timeout=25, check=False)
        if result.returncode == 63:
            raise ValueError("Response exceeds consultation limit")
        if result.returncode in (35, 60):
            raise ssl.SSLError("curl TLS verification or handshake failed")
        if result.returncode:
            raise urllib.error.URLError("curl transport failed")
        status = int(result.stdout.decode("ascii").strip())
        if not 200 <= status < 300:
            raise urllib.error.HTTPError(url, status, "HTTP response stopped", {}, None)
        with target.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Response exceeds consultation limit")
        return data if urlsplit(url).path.lower().endswith(".pdf") else data.decode("utf-8", errors="replace")


def _pdf_details(data, terms=()):
    from pypdf import PdfReader

    from .document_analysis.bibliographic_acquisition import _extract

    if not isinstance(data, bytes):
        raise ValueError("PDF response must contain bytes")
    content, starts, _ = _extract(data, ".pdf", require_text=False)
    pages = content.split("\f")
    matches = {
        index: [term for term in terms if term.casefold() in page.casefold()]
        for index, page in enumerate(pages)
    }
    selected = [0] + sorted(
        (index for index in range(1, len(pages)) if matches[index]),
        key=lambda index: (-len(matches[index]), index),
    )[:4]
    selected.sort()
    excerpts, locations, position = [], [], 0
    for index in selected:
        page = pages[index]
        if len(page) > 20_000:
            raise ValueError("PDF page exceeds consultation text limit")
        excerpts.append(page)
        locations.append({"page": index + 1, "start": position, "end": position + len(page),
                          "matched_terms": matches[index]})
        position += len(page) + 1
    metadata = PdfReader(io.BytesIO(data), strict=True).metadata or {}
    return "\f".join(excerpts), {
        "document_sha256": hashlib.sha256(data).hexdigest(),
        "page_count": len(starts),
        "selected_pages": locations,
        "title": metadata.get("/Title"),
        "author": metadata.get("/Author"),
        "has_text": bool(content.strip("\f \n\r\t")),
    }


def _browser(url):
    # Reuse the existing Playwright factory. No login, TLS bypass or external resources.
    from .connectors.storia_memoria_bo_executor import _get_playwright_factory

    with _get_playwright_factory() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            context = browser.new_context(service_workers="block")
            page = context.new_page()
            dispatched = False
            def route_request(route):
                nonlocal dispatched
                request = route.request
                if not dispatched and request.is_navigation_request() and request.url == url and request.frame == page.main_frame:
                    dispatched = True
                    route.continue_()
                else:
                    route.abort()
            context.route("**/*", route_request)
            response = page.goto(url, wait_until="domcontentloaded", timeout=20000)
            if response is None or response.status >= 300:
                raise urllib.error.HTTPError(url, response.status if response else 0, "Browser response failed", {}, None)
            html = page.content()
            if len(html.encode()) > MAX_BYTES:
                raise ValueError("Response exceeds consultation limit")
            return html
        finally:
            browser.close()


def run_consultation(plan, ledger_path, *, policies=None, http=None, browser=None, capture_path=None,
                     sleep=time.sleep, now=time.time):
    policies = _policies() if policies is None else policies
    validate_plan(plan, policies)
    http, browser = http or _http, browser or _browser
    results = []
    with _locked_ledger(ledger_path, plan) as (ledger, save):
        attempts = ledger["attempts"]
        stopped_sources = {a["source_id"] for a in attempts if a.get("http_status") in (401, 403, 429)}
        for item in plan["items"]:
            source, url = item["source_id"], item["url"]
            primary = item.get("primary", "http")
            result = {"source_id": source, "url": url, "primary": primary, "status": "stopped"}
            results.append(result)
            previous_attempt = next((a for a in attempts if a["url"] == url), None)
            if previous_attempt:
                result["status"] = "already_attempted"
                if (previous_attempt.get("status") == "success" and capture_path is not None
                        and previous_attempt.get("capture_sha256")):
                    capture = Path(capture_path).resolve()
                    if capture.is_file():
                        raw = capture.read_bytes()
                        if hashlib.sha256(raw).hexdigest() != previous_attempt["capture_sha256"]:
                            raise ValueError("Persisted consultation capture digest mismatch")
                        result.update(status="success", channel=previous_attempt.get("channel"),
                                      content=raw.decode("utf-8"), content_sha256=previous_attempt.get("content_sha256"),
                                      recovered_capture=True)
                continue
            if primary in {"denied", "authentication", "rate_limit", "stopped"}:
                stopped_sources.add(source)
            if source in stopped_sources or primary not in {"http", "tool_error"}:
                continue
            transport = item.get("transport", "http")
            channels = [transport] + (["browser"] if transport == "http" and plan.get("allow_browser")
                                      and policies[source].get("browser_fallback") else [])
            for channel in channels:
                if len(attempts) >= plan["max_requests"]:
                    result["status"] = "budget_exhausted"
                    break
                previous = [a["at"] for a in attempts if a["source_id"] == source]
                if previous:
                    delay = max(0, float(policies[source].get("min_interval_seconds", 1)) - (now() - max(previous)))
                    if delay:
                        sleep(delay)
                attempt = {"source_id": source, "url": url, "channel": channel, "at": now(), "status": "reserved"}
                attempts.append(attempt)
                save()  # Reserve durably before any network dispatch.
                try:
                    fetch = http if channel == "http" else _curl if channel == "curl" else browser
                    content = fetch(url)
                    pdf = None
                    if urlsplit(url).path.lower().endswith(".pdf"):
                        content, pdf = _pdf_details(content, item.get("pdf_terms", ()))
                    if not isinstance(content, str):
                        raise ValueError("Unexpected response type")
                    capture_digest = None
                    if capture_path is not None:
                        capture = Path(capture_path).resolve()
                        capture.parent.mkdir(parents=True, exist_ok=True)
                        raw_capture = content.encode("utf-8")
                        capture_digest = hashlib.sha256(raw_capture).hexdigest()
                        if capture.exists():
                            if capture.read_bytes() != raw_capture:
                                raise ValueError("Existing consultation capture differs; refusing overwrite")
                        else:
                            with capture.open("xb") as stream:
                                stream.write(raw_capture)
                                stream.flush()
                                os.fsync(stream.fileno())
                    attempt.update(status="success", content_sha256=hashlib.sha256(content.encode()).hexdigest())
                    if capture_digest is not None:
                        attempt["capture_sha256"] = capture_digest
                    result.update(status="success", channel=channel, content=content, content_sha256=attempt["content_sha256"])
                    if pdf is not None:
                        result["pdf"] = pdf
                        attempt["document_sha256"] = pdf["document_sha256"]
                except Exception as exc:  # noqa: BLE001 - record channel failure at the boundary
                    diagnostic = transport_diagnostic(exc)
                    attempt.update(status="failed", **diagnostic)
                    result.update(status="failed", diagnostic=diagnostic)
                    if diagnostic.get("http_status") in (401, 403, 429):
                        stopped_sources.add(source)
                save()
                if attempt["status"] == "success":
                    break
                if channel != "http" or attempt.get("failure_class") not in {"network_error", "tls_error", "local_tls_error"}:
                    break
        successes = sum(r["status"] == "success" for r in results)
        return {"status": "completed" if successes == len(results) else "partial" if successes else "no_success",
                "requests_used": len(attempts), "results": results, "ledger": str(Path(ledger_path).resolve())}


def run_cli(args):
    try:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        validate_plan(plan, _policies())
        if args.execute:
            from .document_analysis.bibliographic_discovery import authorize_cli_dispatch, finish_cli_dispatch
            authorize_cli_dispatch(args, "sources-consult", plan)
            try:
                result = run_consultation(plan, args.ledger)
            except BaseException:
                finish_cli_dispatch(args, "failed")
                raise
            finish_cli_dispatch(args, "completed")
        else:
            result = {"status": "preview", "plan_sha256": _digest(plan)}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(result, ensure_ascii=True))
    return 0
