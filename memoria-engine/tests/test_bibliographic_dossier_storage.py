"""Offline launcher regressions for persistent dossier dependencies."""

import hashlib
import json
import subprocess
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_dossier_storage import audit_dossier, prepare_dossier
from caduti_fonti_report.document_analysis.bibliographic_review_decision import load_bibliographic_decision
from caduti_fonti_report.document_analysis.bibliographic_review_handoff import _digest
from caduti_fonti_report.document_analysis.bibliographic_z3950 import run_z3950_search
from tests import test_bibliographic_institutional_evidence as fixtures
from tests.test_bibliographic_z3950 import config


class DossierStorageTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.InstitutionalEvidenceTests(
            methodName="test_title_variant_access_and_missing_extent_stay_unqualified")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        destination = tempfile.TemporaryDirectory(dir=fixtures.ROOT / ".tmp-tests")
        self.addCleanup(destination.cleanup)
        self.root = Path(destination.name)
        self.manifest = self.fixture.manifest
        self.input = self.root / "input.json"
        self.input.write_text(json.dumps(self.manifest), encoding="utf-8")

    def launch(self, command, payload, *args, answers=None):
        self.input.write_text(json.dumps(payload), encoding="utf-8")
        return subprocess.run([str(fixtures.LAUNCHER), "bibliography", command,
                               "--input", str(self.input), *map(str, args)],
                              input=answers, capture_output=True, text=True, check=False)

    def test_prepare_and_audit_launcher_survive_removal_of_originals(self):
        result = self.launch("dossier-prepare", self.manifest, "--run-dir", self.root / "dossier")
        self.assertEqual(result.returncode, 0, result.stderr)
        prepared = json.loads(result.stdout)
        self.fixture.doCleanups()
        result = self.launch("dossier-audit", {"manifest_path": prepared["manifest_path"]})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), prepared)
        self.assertFalse(prepared["claim_eligible"])
        result = self.launch("dossier-prepare", self.manifest, "--run-dir", self.root / "dossier")
        self.assertEqual(result.returncode, 2)

    def test_wizard_receipt_preflight_and_acquisition_survive_original_removal(self):
        output = self.root / "decision.json"
        expiry = (datetime.now(UTC) + timedelta(days=1)).isoformat()
        answers = "\n".join(["a", "fixture-reviewer", "Fixture decision only", "si", expiry, "CONFERMO"]) + "\n"
        result = self.launch("review-wizard", self.manifest, "--output", output, answers=answers)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt, _ = load_bibliographic_decision(output)
        self.assertIn("dossier_storage", receipt)
        self.fixture.doCleanups()
        result = subprocess.run([str(fixtures.LAUNCHER), "bibliography", "review-preflight",
                                 "--decision-receipt", str(output)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "ready_for_preview")
        from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore

        database = self.root / "catalog.sqlite"
        SQLiteEvidenceStore(database).init_schema()
        before = database.read_bytes()
        result = subprocess.run([str(fixtures.LAUNCHER), "bibliography", "acquire-pdf",
                                 "--decision-receipt", str(output), "--database", str(database),
                                 "--run-dir", str(self.root / "preview")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, database.read_bytes())
        self.assertFalse((self.root / "preview").exists())
        result = subprocess.run([str(fixtures.LAUNCHER), "bibliography", "acquire-pdf",
                                 "--decision-receipt", str(output), "--database", str(database),
                                 "--run-dir", str(self.root / "acquisition"), "--apply"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["applied"])

    def test_independent_record_and_sbn_dependencies_are_preserved(self):
        record = self.fixture.root / "record.txt"
        record.write_text("Titolo: Dizionario della Resistenza\n", encoding="utf-8")
        self.manifest["independent_record_manifest"] = {
            "source_id": "fixture", "source_record_id": "record:fixture",
            "source_url": "https://example.invalid/record", "record_path": str(record),
            "expected_sha256": hashlib.sha256(record.read_bytes()).hexdigest()}
        run = self.fixture.root / "sbn"
        run_z3950_search(config(), run, fetch=lambda _: {
            "record_count": 1, "records": ["Titolo: Dizionario della Resistenza"]})
        self.manifest["z3950_comparison_manifest"] = {
            "run_dir": str(run), "publication_manifest": dict(self.manifest)}
        result = prepare_dossier(self.manifest, self.root / "dossier")
        self.fixture.doCleanups()
        self.assertEqual(audit_dossier(Path(result["manifest_path"])), result)

    def test_tampering_missing_files_and_incomplete_archive_fail_closed(self):
        result = prepare_dossier(self.manifest, self.root / "dossier")
        path = Path(result["manifest_path"])
        inventory_path = path.parent / "inventory.json"
        inventory = json.loads(inventory_path.read_bytes())
        for row in inventory["files"]:
            dependency = path.parent / row["path"]
            raw = dependency.read_bytes()
            dependency.write_bytes(raw + b" ")
            with self.assertRaises(ValueError):
                audit_dossier(path)
            dependency.write_bytes(raw)
        inventory_path.unlink()
        with self.assertRaises(OSError):
            audit_dossier(path)

    def test_legacy_receipt_still_loads(self):
        output = self.root / "decision.json"
        result = self.launch("review-wizard", self.manifest, "--output", output,
                             answers="r\nfixture\nneed evidence\nCONFERMO\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(output.read_bytes())
        del receipt["dossier_storage"]
        from caduti_fonti_report.document_analysis.bibliographic_review_handoff import review_handoff

        receipt["manifest"] = self.manifest
        receipt["handoff_sha256"] = review_handoff(self.manifest)["handoff_sha256"]
        receipt["receipt_sha256"] = _digest({k: v for k, v in receipt.items() if k != "receipt_sha256"})
        output.write_text(json.dumps(receipt), encoding="utf-8")
        self.assertEqual(load_bibliographic_decision(output)[0]["decision"], "defer")

    def test_inventory_digest_is_pinned_and_existing_archive_is_preserved(self):
        result = prepare_dossier(self.manifest, self.root / "dossier")
        manifest_path = Path(result["manifest_path"])
        raw = manifest_path.read_bytes()
        with self.assertRaises(FileExistsError):
            prepare_dossier(self.manifest, manifest_path.parent)
        self.assertEqual(manifest_path.read_bytes(), raw)
        inventory_path = manifest_path.parent / "inventory.json"
        inventory = json.loads(inventory_path.read_bytes())
        inventory["original_handoff_sha256"] = "changed"
        inventory["inventory_sha256"] = _digest({
            k: v for k, v in inventory.items() if k != "inventory_sha256"})
        inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
        with self.assertRaises(ValueError):
            audit_dossier(manifest_path, expected_digest=result["inventory_sha256"])
