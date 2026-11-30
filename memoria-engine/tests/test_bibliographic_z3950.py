from __future__ import annotations

import json
import socket
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis.bibliographic_institutional_evidence import publication_source_packet
from caduti_fonti_report.document_analysis.bibliographic_z3950 import Z3950PhaseError, _fetch, run_z3950_search
from caduti_fonti_report.document_analysis.bibliographic_z3950_compare import compare_z3950_istoreco
from caduti_fonti_report.document_analysis.bibliographic_z3950_inspect import inspect_z3950_records
from tests.test_bibliographic_institutional_evidence import InstitutionalEvidenceTests

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / ".venv" / "Scripts" / "memoria.exe"


def config() -> dict:
    return {"authorized": True, "source_id": "opac_sbn", "host": "opac.sbn.it", "port": 2100,
            "database": "nopac", "record_syntax": "SUTRS", "query_type": "CCL",
            "query": 'ti="Dizionario della Resistenza"', "max_requests": 1,
            "max_records": 1, "timeout_seconds": 15}


class Z3950Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_one_dispatch_one_record_and_launcher_resume(self):
        calls = []

        def fetch(request):
            self.assertTrue((self.root / "z3950-ledger.json").is_file())
            calls.append(request["query"])
            return {"record_count": 37, "records": ["Rec: SUTRS\nTitolo: Dizionario della Resistenza"]}

        report = run_z3950_search(config(), self.root, fetch=fetch)
        self.assertEqual(report["record_count"], 37)
        self.assertEqual(report["records_read"], 1)
        self.assertEqual(report["request_scope"], "search_operation_only")
        self.assertEqual(report["max_present_operations"], 1)
        self.assertFalse(report["claim_eligible"])
        self.assertIsNone(report["source_document_id"])
        self.assertEqual(run_z3950_search(config(), self.root, fetch=fetch), report)
        self.assertEqual(len(calls), 1)
        config_path = self.root / "input.json"
        config_path.write_text(json.dumps(config()), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "z3950-search", "--input",
                                 str(config_path), "--run-dir", str(self.root)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["records_read"], 1)
        self.assertEqual(len(calls), 1)

    def test_invalid_target_budget_or_authorization_never_dispatches(self):
        calls = []
        for change in ({"authorized": False}, {"host": "example.org"}, {"max_records": 37},
                       {"query": "any=Resistenza"}, {"timeout_seconds": 120}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Invalid bounded"):
                run_z3950_search({**config(), **change}, self.root,
                                 fetch=lambda _: calls.append(True))
        self.assertEqual(calls, [])
        self.assertFalse((self.root / "z3950-ledger.json").exists())

    def test_interrupted_attempt_fails_closed_and_error_does_not_retry(self):
        def failure(_):
            raise TimeoutError("fixture timeout")

        report = run_z3950_search(config(), self.root, fetch=failure)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["error_type"], "TimeoutError")
        self.assertEqual(report["requests"], 1)
        input_path = self.root / "input.json"
        input_path.write_text(json.dumps(config()), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "z3950-search", "--input",
                                 str(input_path), "--run-dir", str(self.root)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "failed")
        (self.root / "z3950-report.json").unlink()
        with self.assertRaisesRegex(ValueError, "no automatic retry"):
            run_z3950_search(config(), self.root, fetch=lambda _: {"record_count": 0, "records": []})

    def test_tampered_ledger_refuses_resume(self):
        run_z3950_search(config(), self.root,
                         fetch=lambda _: {"record_count": 0, "records": []})
        path = self.root / "z3950-ledger.json"
        ledger = json.loads(path.read_text(encoding="utf-8"))
        ledger["attempts"][0]["status"] = "dispatched"
        path.write_text(json.dumps(ledger), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            run_z3950_search(config(), self.root)

    def test_bounded_multiple_records_keep_indexes_and_hashes(self):
        request = {**config(), "max_records": 3}
        report = run_z3950_search(request, self.root,
                                  fetch=lambda _: {"record_count": 37, "records": ["first", "second", "third"]})
        self.assertEqual(report["records_read"], 3)
        self.assertEqual([row["index"] for row in report["records"]], [0, 1, 2])
        self.assertEqual(report["record"]["text"], "first")
        self.assertEqual(len({row["sha256"] for row in report["records"]}), 3)
        self.assertEqual(json.loads((self.root / "z3950-ledger.json").read_text())["max_records"], 3)

    def test_rejects_oversized_batch_before_dispatch(self):
        with self.assertRaisesRegex(ValueError, "Invalid bounded"):
            run_z3950_search({**config(), "max_records": 11}, self.root)
        self.assertFalse((self.root / "z3950-ledger.json").exists())

    def test_offset_batch_uses_absolute_record_indexes(self):
        request = {**config(), "start_index": 10, "max_records": 3}
        report = run_z3950_search(request, self.root,
                                  fetch=lambda _: {"record_count": 12, "records": ["Titolo:\n\tEleven",
                                                                                 "Titolo:\n\tTwelve"]})
        self.assertEqual(report["start_index"], 10)
        self.assertEqual([row["index"] for row in report["records"]], [10, 11])
        packet = inspect_z3950_records({"run_dir": str(self.root)})
        self.assertEqual([row["index"] for row in packet["records"]], [10, 11])
        ledger = json.loads((self.root / "z3950-ledger.json").read_text())
        self.assertEqual(ledger["start_index"], 10)

    def test_documented_alternate_sbn_port_keeps_same_budget(self):
        request = {**config(), "port": 3950}
        report = run_z3950_search(request, self.root,
                                  fetch=lambda _: {"record_count": 0, "records": []})
        self.assertEqual(report["status"], "completed")
        self.assertEqual(json.loads((self.root / "z3950-ledger.json").read_text())["max_requests"], 1)

    def test_transport_timeout_identifies_protocol_phase_and_restores_socket_timeout(self):
        class FakeResult:
            def __len__(self):
                return 37

            def __getitem__(self, _):
                raise TimeoutError("fixture present timeout")

        class FakeConnection:
            def search(self, _):
                return FakeResult()

            def close(self):
                pass

        fake = types.ModuleType("PyZ3950")
        fake.zoom = types.SimpleNamespace(Connection=lambda *_: FakeConnection(), Query=lambda *_: object())
        before = socket.getdefaulttimeout()
        with patch.dict(sys.modules, {"PyZ3950": fake}), self.assertRaises(Z3950PhaseError) as caught:
            _fetch({**config(), "start_index": 10})
        self.assertEqual(caught.exception.phase, "present")
        self.assertEqual(socket.getdefaulttimeout(), before)

    def test_offset_past_result_set_is_empty_without_false_failure(self):
        request = {**config(), "start_index": 30, "max_records": 10}
        report = run_z3950_search(request, self.root,
                                  fetch=lambda _: {"record_count": 25, "records": []})
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["records_read"], 0)
        self.assertEqual(inspect_z3950_records({"run_dir": str(self.root)})["records"], [])

    def test_sutrs_inspection_extracts_attributed_fields_via_launcher(self):
        sutrs = ("Rec: SUTRS\nTitolo:\n\t Dizionario della Resistenza / a cura di A. B.\n"
                 "Pubblicazione:\n\t Torino : Einaudi, [2006]\n"
                 "Descrizione fisica:\n\t XXVI, 1060 p. ; 21 cm.\n"
                 "Nomi:\n\t[Curatore] B., A.\nCodice identificativo:\n\tIT\\ICCU\\VEA\\0204403\n")
        run_z3950_search(config(), self.root,
                         fetch=lambda _: {"record_count": 1, "records": [sutrs]})
        manifest = {"run_dir": str(self.root)}
        packet = inspect_z3950_records(manifest)
        row = packet["records"][0]
        self.assertEqual(row["fields"]["title"][0]["line"], 3)
        self.assertEqual(row["fields"]["physical_description"][0]["value"], "XXVI, 1060 p. ; 21 cm.")
        self.assertEqual(row["source_record_id"]["value"], r"IT\ICCU\VEA\0204403")
        self.assertFalse(packet["claim_eligible"])
        input_path = self.root / "inspect-input.json"
        input_path.write_text(json.dumps(manifest), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "z3950-inspect", "--input", str(input_path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["records_inspected"], 1)

    def test_sutrs_inspection_rejects_record_tamper(self):
        run_z3950_search(config(), self.root,
                         fetch=lambda _: {"record_count": 1, "records": ["Titolo:\n\tExample"]})
        path = self.root / "z3950-report.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        report["records"][0]["text"] = "Titolo:\n\tOther"
        path.write_text(json.dumps(report), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "hash/index mismatch"):
            inspect_z3950_records({"run_dir": str(self.root)})

    def test_installed_client_can_parse_ccl_without_network(self):
        from PyZ3950 import zoom

        self.assertEqual(zoom.Query("CCL", 'ti="Dizionario della Resistenza"').typ, "RPN")


class Z3950ComparisonTests(unittest.TestCase):
    def setUp(self):
        fixture = InstitutionalEvidenceTests(methodName="test_title_variant_access_and_missing_extent_stay_unqualified")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.run_dir = fixture.root / "sbn"
        self.manifest = {"run_dir": str(self.run_dir), "publication_manifest": fixture.manifest}

    def test_title_candidate_preserves_unread_scope_and_no_claim(self):
        sutrs = ("Titolo:\n\tDizionario della Resistenza nell Emilia nord occidentale / a cura di A\n"
                 "Descrizione fisica:\n\t82 p.\nNomi:\n\t[Curatore] A\n"
                 "Codice identificativo:\n\tIT\\ICCU\\ABC\\12345\n")
        request = {**config(), "max_records": 2}
        run_z3950_search(request, self.run_dir,
                         fetch=lambda _: {"record_count": 4, "records": [sutrs, "Titolo:\n\tOther book"]})
        comparison = compare_z3950_istoreco(self.manifest)
        self.assertEqual(comparison["records_unread"], 2)
        self.assertEqual(comparison["title_candidate_count"], 1)
        self.assertEqual(comparison["records"][0]["matched_title_variants"], ["pdf_title"])
        self.assertEqual(comparison["records"][0]["physical_description"]["value"], "82 p.")
        self.assertEqual(comparison["edition_identity_status"], "unresolved")
        self.assertEqual(comparison["qualified_complete_monograph_count"], 0)
        self.assertFalse(comparison["claim_eligible"])
        input_path = self.fixture.root / "compare-input.json"
        input_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "z3950-istoreco-compare", "--input",
                                 str(input_path)], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["records_unread"], 2)

    def test_no_candidate_is_limited_to_inspected_subset(self):
        run_z3950_search(config(), self.run_dir,
                         fetch=lambda _: {"record_count": 37, "records": ["Titolo:\n\tOther book"]})
        comparison = compare_z3950_istoreco(self.manifest)
        self.assertEqual(comparison["comparison_status"], "no_title_candidate_in_inspected_subset")
        self.assertEqual(comparison["records_unread"], 36)
        self.assertEqual(comparison["publication_scope_status"], "undetermined")

    def test_tampered_publication_packet_fails_closed(self):
        run_z3950_search(config(), self.run_dir,
                         fetch=lambda _: {"record_count": 0, "records": []})
        packet = publication_source_packet(self.fixture.manifest)
        packet["pdf_title"] = "tampered"
        path = self.fixture.root / "packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        self.manifest["publication_manifest"]["packet_path"] = str(path)
        with self.assertRaisesRegex(ValueError, "packet mismatch"):
            compare_z3950_istoreco(self.manifest)


if __name__ == "__main__":
    unittest.main()
