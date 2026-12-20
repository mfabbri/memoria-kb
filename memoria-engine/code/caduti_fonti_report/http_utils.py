from __future__ import annotations

import email.utils
import html
import json
import re
import socket
import ssl
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from .models import SearchHit

USER_AGENT = "Mozilla/5.0 (compatible; CaDiMalancaResearchBot/1.0)"
DEFAULT_TIMEOUT = 20
DEFAULT_MAX_429_RETRIES = 0
DEFAULT_MAX_RETRY_AFTER_SECONDS = 300
COMMON_NAV_TEXTS = {
    "home",
    "chi siamo",
    "contatti",
    "menu",
    "cerca",
    "search",
    "leggi",
    "read more",
    "login",
    "accedi",
}


class TransportAwareJson(dict):
    def __init__(self, value: dict, attempts: int) -> None:
        super().__init__(value)
        self.transport_attempts = attempts


class TransportFailure(urllib.error.URLError):
    """Classified transport failure with a path-free, secret-safe stack summary."""

    def __init__(
        self,
        failure_class: str,
        phase: str,
        cause: BaseException,
        *,
        status_code: int | None = None,
        retry_after_seconds: float | None = None,
        attempts: int = 1,
        stack_trace: list[dict[str, str | int]] | None = None,
    ) -> None:
        self.failure_class = failure_class
        self.phase = phase
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds
        self.attempts = attempts
        self.exception_type = type(cause).__name__
        self.safe_message = _safe_exception_message(cause)
        self.stack_trace = stack_trace if stack_trace is not None else _safe_stack(cause)
        super().__init__(self.safe_message)

    def diagnostic(self) -> dict:
        return {
            "failure_class": self.failure_class,
            "error_phase": self.phase,
            "exception_type": self.exception_type,
            "error_message": self.safe_message,
            "http_status": self.status_code,
            "retry_after_seconds": self.retry_after_seconds,
            "transport_attempts": self.attempts,
            "stack_trace": self.stack_trace,
        }


def _safe_exception_message(exc: BaseException) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP response {exc.code}"
    message = str(exc)
    if "aswMonFltProxy" in message:
        return f"{type(exc).__name__} while accessing TLS key-log device (device identifier redacted)"
    # Exception strings can contain arbitrary paths, credentials and URLs.
    # Keep only allowlisted diagnostic information.
    return f"{type(exc).__name__} (details redacted)"


def _safe_stack(exc: BaseException) -> list[dict[str, str | int]]:
    return [
        {"file": Path(frame.filename).name, "line": frame.lineno, "function": frame.name}
        for frame in traceback.extract_tb(exc.__traceback__)
    ]


def create_client_ssl_context() -> ssl.SSLContext:
    """Build a verifying client context without consuming SSLKEYLOGFILE."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs(ssl.Purpose.SERVER_AUTH)
    context.verify_mode = ssl.CERT_REQUIRED
    context.check_hostname = True
    return context


def build_secure_opener(*handlers) -> urllib.request.OpenerDirector:
    """Create a urllib opener with system roots and TLS hostname verification."""
    if any(isinstance(handler, urllib.request.HTTPSHandler) for handler in handlers):
        raise ValueError("Pass protocol handlers only; HTTPS is configured centrally")
    try:
        context = create_client_ssl_context()
    except (OSError, ssl.SSLError, ValueError) as exc:
        failure = TransportFailure("local_tls_error", "tls_context", exc)
        raise failure from exc
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=context), *handlers)


def retry_after_seconds(value: str | None, *, now: datetime | None = None) -> float | None:
    """Parse either Retry-After delta-seconds or its HTTP-date form."""
    if value is None:
        return None
    stripped = value.strip()
    if stripped.isdecimal():
        return float(stripped)
    try:
        target = email.utils.parsedate_to_datetime(stripped)
    except (TypeError, ValueError, OverflowError):
        return None
    if target is None:
        return None
    if target.tzinfo is None:
        target = target.replace(tzinfo=UTC)
    current = now or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return max(0.0, (target - current).total_seconds())


def secure_urlopen(
    request,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    opener: urllib.request.OpenerDirector | None = None,
    max_429_retries: int = DEFAULT_MAX_429_RETRIES,
    max_retry_after_seconds: int = DEFAULT_MAX_RETRY_AFTER_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    reserve_attempt: Callable[[], None] | None = None,
):
    """Open a request with the shared verified TLS context and bounded GET retries."""
    if type(max_429_retries) is not int or not 0 <= max_429_retries <= 1:
        raise ValueError("max_429_retries must be zero or one")
    if type(max_retry_after_seconds) is not int or not 0 <= max_retry_after_seconds <= 3600:
        raise ValueError("max_retry_after_seconds must be between zero and 3600")
    active_opener = opener or build_secure_opener()
    method = request.get_method().upper() if hasattr(request, "get_method") else "GET"
    attempts = 0
    while True:
        if reserve_attempt is not None:
            reserve_attempt()
        attempts += 1
        try:
            response = active_opener.open(request, timeout=timeout)
            try:
                response.memoria_transport_attempts = attempts
            except (AttributeError, TypeError):
                pass
            return response
        except urllib.error.HTTPError as exc:
            header = exc.headers.get("Retry-After") if exc.headers else None
            delay = retry_after_seconds(header)
            exc.memoria_transport_attempts = attempts
            exc.memoria_retry_after_seconds = delay
            can_retry = (
                exc.code == 429
                and method in {"GET", "HEAD"}
                and attempts <= max_429_retries
                and delay is not None
                and delay <= max_retry_after_seconds
            )
            if not can_retry:
                raise
            exc.close()
            sleep(delay)
        except (OSError, ValueError) as exc:
            exc.memoria_transport_attempts = attempts
            raise


def transport_diagnostic(exc: BaseException, *, phase: str = "request") -> dict:
    """Classify a transport exception without exposing URLs, tokens, or local paths."""
    if isinstance(exc, TransportFailure):
        return exc.diagnostic()
    status_code = exc.code if isinstance(exc, urllib.error.HTTPError) else None
    if status_code == 429:
        failure_class = "http_429"
        phase = "http_response"
    elif status_code is not None:
        failure_class = "http_error"
        phase = "http_response"
    elif isinstance(exc, ssl.SSLError):
        failure_class = "tls_error"
        phase = "tls_handshake"
    elif isinstance(exc, urllib.error.URLError):
        failure_class = "tls_error" if isinstance(exc.reason, ssl.SSLError) else "network_error"
    elif isinstance(exc, (socket.timeout, TimeoutError, socket.gaierror, ConnectionError)):
        failure_class = "network_error"
    elif isinstance(exc, (ValueError, KeyError, TypeError, json.JSONDecodeError)):
        failure_class = "response_error"
        phase = "response_validation"
    elif isinstance(exc, OSError) and phase == "tls_context":
        failure_class = "local_tls_error"
    elif isinstance(exc, OSError):
        failure_class = "network_error"
    else:
        failure_class = "transport_error"
    headers = getattr(exc, "headers", None)
    retry_after = retry_after_seconds(headers.get("Retry-After")) if headers else None
    return {
        "failure_class": failure_class,
        "error_phase": phase,
        "exception_type": type(exc).__name__,
        "error_message": _safe_exception_message(exc),
        "http_status": status_code,
        "retry_after_seconds": retry_after,
        "transport_attempts": getattr(exc, "memoria_transport_attempts", 1),
        "stack_trace": _safe_stack(exc),
    }


def fetch_text(url: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with secure_urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="ignore")


def fetch_text_with_opener(opener: urllib.request.OpenerDirector, url: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with secure_urlopen(request, timeout=timeout, opener=opener) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="ignore")


def post_form_with_opener(
    opener: urllib.request.OpenerDirector,
    url: str,
    form_data: dict[str, str],
    timeout: int = DEFAULT_TIMEOUT,
) -> tuple[str, str]:
    encoded = urllib.parse.urlencode(form_data).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=encoded,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    with secure_urlopen(request, timeout=timeout, opener=opener) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.geturl(), response.read().decode(charset, errors="ignore")


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def http_error_301(self, req, fp, code, msg, headers):  # noqa: N802
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)

    def http_error_302(self, req, fp, code, msg, headers):  # noqa: N802
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)

    def http_error_303(self, req, fp, code, msg, headers):  # noqa: N802
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)

    def http_error_307(self, req, fp, code, msg, headers):  # noqa: N802
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)


def strip_tags(value: str) -> str:
    value = re.sub(r"<script.*?</script>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<style.*?</style>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    return " ".join(html.unescape(value).split())


def page_title(html_text: str) -> str:
    match = re.search(r"<title>(.*?)</title>", html_text, flags=re.I | re.S)
    return strip_tags(match.group(1)) if match else ""


def extract_generic_hits(html_text: str, base_url: str, query: str, limit: int = 3) -> list[SearchHit]:
    anchors = re.findall(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html_text, flags=re.I | re.S)
    parsed_base = urllib.parse.urlparse(base_url)
    query_tokens = {token.lower() for token in re.findall(r"\w+", query) if len(token) > 2}
    hits: list[tuple[int, SearchHit]] = []
    seen_urls: set[str] = set()

    for href, raw_text in anchors:
        absolute = urllib.parse.urljoin(base_url, html.unescape(href))
        parsed = urllib.parse.urlparse(absolute)
        if parsed.scheme not in {"http", "https"}:
            continue
        if parsed.netloc != parsed_base.netloc:
            continue
        if absolute in seen_urls:
            continue

        text = strip_tags(raw_text)
        if len(text) < 4:
            continue
        if text.lower() in COMMON_NAV_TEXTS:
            continue

        score = 0
        lowered_text = text.lower()
        lowered_url = absolute.lower()
        for token in query_tokens:
            if token in lowered_text:
                score += 3
            if token in lowered_url:
                score += 2
        if "/tag/" in lowered_url or "/category/" in lowered_url:
            score -= 1
        if absolute.rstrip("/") == f"{parsed_base.scheme}://{parsed_base.netloc}".rstrip("/"):
            score -= 2
        if score <= 0:
            continue

        seen_urls.add(absolute)
        hits.append((score, SearchHit(title=text, url=absolute)))

    hits.sort(key=lambda item: item[0], reverse=True)
    return [hit for _, hit in hits[:limit]]


def parse_wp_json_search(url: str, timeout: int) -> list[SearchHit]:
    raw = fetch_text(url, timeout=timeout)
    data = json.loads(raw)
    hits: list[SearchHit] = []
    for item in data[:3]:
        title = item.get("title") or item.get("name") or item.get("slug") or "Risultato"
        item_url = item.get("url") or item.get("link") or ""
        subtype = item.get("subtype")
        snippet = f"REST search ({subtype})" if subtype else "REST search"
        if item_url:
            hits.append(SearchHit(title=strip_tags(str(title)), url=item_url, snippet=snippet))
    return hits


def parse_search_page(url: str, timeout: int, query: str) -> tuple[str, list[SearchHit]]:
    html_text = fetch_text(url, timeout=timeout)
    return parse_search_page_html(html_text, url, query)


def parse_search_page_html(html_text: str, base_url: str, query: str) -> tuple[str, list[SearchHit]]:
    title = page_title(html_text)
    hits = extract_generic_hits(html_text, base_url, query)
    return title, hits


def extract_hidden_inputs(html_text: str) -> dict[str, str]:
    hidden_inputs: dict[str, str] = {}
    pattern = re.compile(r'<input[^>]+type="hidden"[^>]+name="([^"]+)"[^>]+value="([^"]*)"', flags=re.I)
    for name, value in pattern.findall(html_text):
        hidden_inputs[html.unescape(name)] = html.unescape(value)
    return hidden_inputs
