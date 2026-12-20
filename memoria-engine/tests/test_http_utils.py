import io
import ssl
import unittest
from datetime import UTC, datetime
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

from caduti_fonti_report.http_utils import (
    TransportFailure,
    build_secure_opener,
    create_client_ssl_context,
    retry_after_seconds,
    secure_urlopen,
    transport_diagnostic,
)


class _Response:
    def __init__(self):
        self.headers = {}
        self.memoria_transport_attempts = 0

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class HttpUtilsTests(unittest.TestCase):
    def test_retry_reserves_before_dispatch_and_counts_network_error(self):
        limited = HTTPError("https://example.test", 429, "limited", {"Retry-After": "0"}, io.BytesIO())
        opener = Mock()
        opener.open.side_effect = [limited, OSError(r"C:\\private\\secret token=abc")]
        reservations = []
        with self.assertRaises(OSError) as raised:
            secure_urlopen(Request("https://example.test"), opener=opener, max_429_retries=1,
                           sleep=lambda _: None, reserve_attempt=lambda: reservations.append(True))
        diagnostic = transport_diagnostic(raised.exception)
        self.assertEqual(len(reservations), 2)
        self.assertEqual(diagnostic["transport_attempts"], 2)
        self.assertNotIn("secret", str(diagnostic))
        self.assertNotIn("private", str(diagnostic))

    def test_reservation_blocks_retry_before_open(self):
        limited = HTTPError("https://example.test", 429, "limited", {"Retry-After": "0"}, io.BytesIO())
        opener = Mock()
        opener.open.side_effect = limited
        reserve = Mock(side_effect=[None, ValueError("budget")])
        with self.assertRaisesRegex(ValueError, "budget"):
            secure_urlopen(Request("https://example.test"), opener=opener, max_429_retries=1,
                           sleep=lambda _: None, reserve_attempt=reserve)
        self.assertEqual(opener.open.call_count, 1)

    def test_explicit_client_context_loads_system_roots_and_keeps_verification(self):
        context = create_client_ssl_context()
        self.assertEqual(context.protocol, ssl.PROTOCOL_TLS_CLIENT)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertIsNone(context.keylog_filename)
        self.assertGreater(context.cert_store_stats()["x509_ca"], 0)

    def test_secure_opener_installs_shared_https_handler(self):
        opener = build_secure_opener()
        https_handlers = [handler for handler in opener.handlers if handler.__class__.__name__ == "HTTPSHandler"]
        self.assertEqual(len(https_handlers), 1)
        context = https_handlers[0]._context
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_local_tls_failure_is_classified_and_redacted_with_stack_frames(self):
        cause = PermissionError(r"Access denied: \\.\aswMonFltProxy\private-device-id")
        with patch("caduti_fonti_report.http_utils.create_client_ssl_context", side_effect=cause):
            with self.assertRaises(TransportFailure) as raised:
                build_secure_opener()
        diagnostic = raised.exception.diagnostic()
        self.assertEqual(diagnostic["failure_class"], "local_tls_error")
        self.assertEqual(diagnostic["error_phase"], "tls_context")
        self.assertNotIn("private-device-id", str(diagnostic))
        self.assertTrue(diagnostic["stack_trace"])

    def test_failure_classes_separate_network_http429_tls_and_response(self):
        self.assertEqual(transport_diagnostic(URLError(ConnectionError("refused")))["failure_class"],
                         "network_error")
        response = HTTPError("https://example.test?q=secret", 429, "limited", {"Retry-After": "3"}, None)
        diagnostic = transport_diagnostic(response)
        self.assertEqual(diagnostic["failure_class"], "http_429")
        self.assertEqual(diagnostic["retry_after_seconds"], 3)
        self.assertNotIn("secret", str(diagnostic))
        self.assertEqual(transport_diagnostic(ssl.SSLError("bad handshake"))["failure_class"], "tls_error")
        self.assertEqual(transport_diagnostic(ValueError("invalid JSON"))["failure_class"], "response_error")

    def test_retry_after_parses_delta_and_http_date(self):
        now = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
        self.assertEqual(retry_after_seconds("7", now=now), 7.0)
        self.assertEqual(retry_after_seconds("Fri, 19 Dec 2026 12:00:12 GMT", now=now), 12.0)
        self.assertIsNone(retry_after_seconds("tomorrow", now=now))

    def test_get_retries_once_only_after_retry_after(self):
        limited = HTTPError("https://example.test", 429, "limited", {"Retry-After": "2"}, io.BytesIO())
        response = _Response()
        opener = Mock()
        opener.open.side_effect = [limited, response]
        sleeps = []
        result = secure_urlopen(
            Request("https://example.test"), opener=opener, max_429_retries=1,
            max_retry_after_seconds=5, sleep=sleeps.append,
        )
        self.assertIs(result, response)
        self.assertEqual(opener.open.call_count, 2)
        self.assertEqual(sleeps, [2.0])
        self.assertEqual(result.memoria_transport_attempts, 2)

    def test_429_without_retry_after_is_not_retried(self):
        limited = HTTPError("https://example.test", 429, "limited", {}, io.BytesIO())
        opener = Mock()
        opener.open.side_effect = limited
        with self.assertRaises(HTTPError) as raised:
            secure_urlopen(Request("https://example.test"), opener=opener, max_429_retries=1)
        self.assertEqual(opener.open.call_count, 1)
        self.assertEqual(raised.exception.memoria_transport_attempts, 1)

    def test_post_is_never_retried(self):
        limited = HTTPError("https://example.test", 429, "limited", {"Retry-After": "0"}, io.BytesIO())
        opener = Mock()
        opener.open.side_effect = limited
        request = Request("https://example.test", data=b"query=x")
        with self.assertRaises(HTTPError):
            secure_urlopen(request, opener=opener, max_429_retries=1)
        self.assertEqual(opener.open.call_count, 1)


if __name__ == "__main__":
    unittest.main()
