"""Synthetic SRU metadata fixtures, no network or historical data."""

import os
import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis.bibliographic_bnf import (
    _fetch,
    _parse,
    audit_bnf_run,
    run_bnf_search,
)

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


def config():
    return {"authorized": True, "source_id": "bnf_catalogue", "query": 'bib.title all "Synthetic book"',
            "max_requests": 1, "max_records": 10, "timeout_seconds": 20}


XML = b'''<searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/">
<numberOfRecords>1</numberOfRecords><records><record><recordData>
<record xmlns="info:lc/xmlns/marcxchange-v2"><controlfield tag="001">FRBNF-synthetic</controlfield>
<datafield tag="200"><subfield code="a">Synthetic book</subfield><subfield code="f">Synthetic editor</subfield></datafield>
<datafield tag="215"><subfield code="a">42 p.</subfield></datafield>
</record></recordData></record></records></searchRetrieveResponse>'''
ZERO = b'<searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/"><numberOfRecords>0</numberOfRecords></searchRetrieveResponse>'


class BnfTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_one_dispatch_cache_audit_and_launcher_resume(self):
        calls = []

        def fetch(url, timeout):
            self.assertTrue((self.root / "bnf-ledger.json").exists())
            self.assertEqual(timeout, 20)
            self.assertIn("maximumRecords=10", url)
            calls.append(url)
            return XML

        report = run_bnf_search(config(), self.root, fetch=fetch)
        self.assertEqual(report["records_read"], 1)
        self.assertEqual(report["records"][0]["unimarc_fields"]["215"][0][0]["value"], "42 p.")
        self.assertIsNone(report["source_document_id"])
        self.assertFalse(report["claim_eligible"])
        self.assertEqual(run_bnf_search(config(), self.root, fetch=fetch), report)
        self.assertEqual(len(calls), 1)
        audit = audit_bnf_run({"run_dir": str(self.root)})
        self.assertEqual(audit["search_status"], "completed")
        input_path = self.root / "input.json"
        input_path.write_text(json.dumps(config()), encoding="utf-8")
        for command, payload in (("bnf-search", config()), ("bnf-audit", {"run_dir": str(self.root)})):
            input_path.write_text(json.dumps(payload), encoding="utf-8")
            args = [str(LAUNCHER), "bibliography", command, "--input", str(input_path)]
            if command == "bnf-search":
                args += ["--run-dir", str(self.root)]
            result = subprocess.run(args, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(json.loads(result.stdout)["claim_eligible"])

    def test_zero_and_failed_runs_are_auditable_and_not_retried(self):
        for name, response in (("zero", ZERO), ("malformed", b'<bad'), ("diagnostic", b'''<searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/"><diagnostics>Unsupported query</diagnostics></searchRetrieveResponse>''')):
            with self.subTest(name=name):
                path = self.root / name
                report = run_bnf_search(config(), path, fetch=lambda *_, raw=response: raw)
                self.assertEqual(report["status"], "completed" if name == "zero" else "failed")
                audit_bnf_run({"run_dir": str(path)})
                self.assertEqual(run_bnf_search(config(), path, fetch=lambda *_: self.fail("retry")), report)
        path = self.root / "timeout"
        def timeout(*_):
            raise TimeoutError("synthetic timeout")
        report = run_bnf_search(config(), path, fetch=timeout)
        self.assertEqual(report["status"], "failed")
        audit_bnf_run({"run_dir": str(path)})
        input_path = path / "input.json"
        input_path.write_text(json.dumps(config()), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "bnf-search", "--input",
                                 str(input_path), "--run-dir", str(path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "failed")

    def test_tampering_interrupted_start_and_config_mismatch_fail_closed(self):
        report = run_bnf_search(config(), self.root, fetch=lambda *_: XML)
        for filename in ("bnf-response.xml", "bnf-ledger.json", "bnf-report.json"):
            path = self.root / filename
            original = path.read_bytes()
            path.write_bytes(ZERO if filename.endswith("xml") else b'{}')
            with self.assertRaises((ValueError, KeyError)):
                audit_bnf_run({"run_dir": str(self.root)})
            path.write_bytes(original)
        with self.assertRaises(ValueError):
            run_bnf_search(dict(config(), max_records=5), self.root, fetch=lambda *_: self.fail("dispatch"))
        (self.root / "bnf-report.json").unlink()
        with self.assertRaises(FileExistsError):
            run_bnf_search(config(), self.root, fetch=lambda *_: self.fail("dispatch"))
        self.assertEqual(report["status"], "completed")

    def test_invalid_budget_queries_and_xml_never_promote_candidates(self):
        for changes in ({"authorized": False}, {"max_requests": 2}, {"max_records": 11},
                        {"max_records": True}, {"timeout_seconds": 21}, {"query": 'bib.anywhere all "X"'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                run_bnf_search(dict(config(), **changes), self.root, fetch=lambda *_: self.fail("dispatch"))
        for raw in (XML.replace(b'>1</number', b'>2</number'), XML.replace(b'FRBNF-synthetic', b''),
                    b'<!DOCTYPE x><x/>', b'<html/>'):
            with self.assertRaises(ValueError):
                _parse(raw, 10)

    def test_fetch_uses_no_redirect_transport_and_bounds_bytes(self):
        with patch("caduti_fonti_report.document_analysis.bibliographic_bnf.secure_urlopen") as opener:
            response = opener.return_value.__enter__.return_value
            response.headers.get_content_type.return_value = "text/xml"
            response.read.return_value = ZERO
            self.assertEqual(_fetch("https://catalogue.bnf.fr/api/SRU", 20), ZERO)
            self.assertEqual(response.read.call_args.args, (2_000_001,))
            response.read.return_value = b'x' * 2_000_001
            with self.assertRaises(ValueError):
                _fetch("https://catalogue.bnf.fr/api/SRU", 20)

    def test_comparison_recomputes_publication_and_keeps_match_unreviewed(self):
        from tests.test_bibliographic_institutional_evidence import InstitutionalEvidenceTests

        fixture = InstitutionalEvidenceTests(methodName="test_title_variant_access_and_missing_extent_stay_unqualified")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        title = b'Dizionario della Resistenza nell Emilia nord occidentale'
        run_bnf_search(config(), self.root, fetch=lambda *_: XML.replace(b'Synthetic book', title))
        manifest = {"run_dir": str(self.root), "publication_manifest": fixture.manifest}
        audit = audit_bnf_run(manifest)
        self.assertEqual(len(audit["title_candidates"]), 1)
        self.assertFalse(audit["title_candidates"][0]["claim_eligible"])
        self.assertEqual(audit["edition_identity_status"], "unresolved")
        payload_path = self.root / "audit-input.json"
        payload_path.write_text(json.dumps(manifest), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "bnf-audit", "--input", str(payload_path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["title_candidates"]), 1)
        fixture.page_path.write_bytes(fixture.page_path.read_bytes() + b' ')
        with self.assertRaises(ValueError):
            audit_bnf_run(manifest)


if __name__ == "__main__":
    unittest.main()
