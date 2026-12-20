"""Public URL consultation. No archival registration or claim creation."""
from __future__ import annotations

import hashlib
import json
import os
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
        prefixes = policies[source]["url_prefixes"]
        if not any(url == p if "?" in p else url.startswith(p) and not parts.query for p in prefixes):
            raise ValueError("URL outside source policy")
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
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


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


def run_consultation(plan, ledger_path, *, policies=None, http=None, browser=None, sleep=time.sleep, now=time.time):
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
            if any(a["url"] == url for a in attempts):
                result["status"] = "already_attempted"
                continue
            if primary in {"denied", "authentication", "rate_limit", "stopped"}:
                stopped_sources.add(source)
            if source in stopped_sources or primary not in {"http", "tool_error"}:
                continue
            channels = ["http"] + (["browser"] if plan.get("allow_browser") and policies[source].get("browser_fallback") else [])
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
                    content = (http if channel == "http" else browser)(url)
                    attempt.update(status="success", content_sha256=hashlib.sha256(content.encode()).hexdigest())
                    result.update(status="success", channel=channel, content=content, content_sha256=attempt["content_sha256"])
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
        result = run_consultation(plan, args.ledger) if args.execute else {"status": "preview", "plan_sha256": _digest(plan)}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(result, ensure_ascii=True))
    return 0
