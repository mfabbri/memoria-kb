"""Synthetic legacy decisions remain replayable with only archived dependencies."""

import hashlib
import json
import subprocess
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_decision_archive import (
    archive_decision,
    audit_decision_archive,
)
from caduti_fonti_report.document_analysis.bibliographic_review_decision import (
    load_bibliographic_decision,
    preflight_bibliographic_decision,
    run_bibliographic_review_wizard,
)
from caduti_fonti_report.document_analysis.bibliographic_review_handoff import _digest, review_handoff
from caduti_fonti_report.document_analysis.bibliographic_z3950 import run_z3950_search
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore
from tests import test_bibliographic_institutional_evidence as fixtures
from tests.test_bibliographic_z3950 import config


class DecisionArchiveTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.InstitutionalEvidenceTests(
            methodName="test_title_variant_access_and_missing_extent_stay_unqualified")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        temp = tempfile.TemporaryDirectory(dir=fixtures.ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = fixture.root / "decision.json"
        self.directory = self.root / "archive"
        self.archive_path = self.directory / "decision-archive.json"

    def decision(self, kind="a", *, legacy=True):
        answers = [kind, "fixture-historian", "Fixture scope and lacunae"]
        if kind == "a":
            answers += ["si", (datetime.now(UTC) + timedelta(days=1)).isoformat()]
        answers += ["CONFERMO"]
        values = iter(answers)
        run_bibliographic_review_wizard(self.fixture.manifest, self.source,
                                       input_fn=lambda _: next(values), output_fn=lambda _: None)
        if legacy:
            receipt = json.loads(self.source.read_bytes())
            del receipt["dossier_storage"]
            receipt["manifest"] = self.fixture.manifest
            receipt["handoff_sha256"] = review_handoff(self.fixture.manifest)["handoff_sha256"]
            self.write_receipt(receipt)
        return self.source.read_bytes()

    def write_receipt(self, receipt):
        receipt["receipt_sha256"] = _digest({k: v for k, v in receipt.items() if k != "receipt_sha256"})
        self.source.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def launch(self, command, payload=None, *args):
        selection = []
        if payload is not None:
            path = self.root / "input.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            selection = ["--input", str(path)]
        return subprocess.run([str(fixtures.LAUNCHER), "bibliography", command, *selection,
                               *map(str, args)], capture_output=True, text=True, check=False)

    def test_launcher_preserves_original_bytes_and_preflight_after_original_removal(self):
        raw = self.decision()
        receipt = json.loads(raw)
        result = self.launch("decision-archive", {"decision_receipt_path": str(self.source)},
                             "--run-dir", self.directory)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(self.source.read_bytes(), raw)
        self.assertEqual((self.directory / "original-decision.json").read_bytes(), raw)
        self.fixture.doCleanups()
        result = self.launch("decision-archive-audit", {"archive_path": str(self.archive_path)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), report)
        result = self.launch("review-preflight", None, "--decision-receipt", self.archive_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        preflight = json.loads(result.stdout)
        self.assertEqual(preflight["status"], "ready_for_preview")
        self.assertEqual(preflight["decision_receipt"]["receipt_sha256"], receipt["receipt_sha256"])
        loaded, _ = load_bibliographic_decision(self.archive_path)
        self.assertEqual(loaded, receipt)

    def test_archive_preview_apply_and_retry_keep_original_approval(self):
        raw = self.decision()
        archive_decision(self.source, self.directory)
        self.fixture.doCleanups()
        database = self.root / "catalog.sqlite"
        SQLiteEvidenceStore(database).init_schema()
        before = database.read_bytes()
        args = ["--decision-receipt", self.archive_path, "--database", database,
                "--run-dir", self.root / "acquisition"]
        preview = self.launch("acquire-pdf", None, *args)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(before, database.read_bytes())
        self.assertFalse((self.root / "acquisition").exists())
        for expected in ("registered", "already_registered"):
            result = self.launch("acquire-pdf", None, *args, "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], expected)
            self.assertEqual(payload["decision_receipt"]["receipt_sha256"], json.loads(raw)["receipt_sha256"])
            self.assertEqual(payload["receipt"]["approval_id"],
                             "bibliographic-decision:" + json.loads(raw)["receipt_sha256"])

    def test_deferred_decision_stays_deferred(self):
        self.decision("r")
        archive_decision(self.source, self.directory)
        self.fixture.doCleanups()
        result = preflight_bibliographic_decision(self.archive_path)
        self.assertEqual(result["reasons"], ["decision_deferred"])
        self.assertEqual(result["reviewer_note"], "Fixture scope and lacunae")

    def test_expired_decision_can_be_archived_but_remains_blocked(self):
        self.decision()
        receipt = json.loads(self.source.read_bytes())
        receipt.update(decision_at=(datetime.now(UTC) - timedelta(days=3)).isoformat(),
                       expires_at=(datetime.now(UTC) - timedelta(days=1)).isoformat())
        self.write_receipt(receipt)
        archive_decision(self.source, self.directory)
        self.fixture.doCleanups()
        result = preflight_bibliographic_decision(self.archive_path)
        self.assertEqual(result["status"], "blocked")
        self.assertIn("expires_at_invalid", result["reasons"])

    def test_receipts_with_existing_storage_can_also_be_preserved(self):
        raw = self.decision(legacy=False)
        archive_decision(self.source, self.directory)
        self.fixture.doCleanups()
        self.assertEqual(load_bibliographic_decision(self.archive_path)[0], json.loads(raw))

    def test_tampering_with_original_bytes_is_rejected(self):
        self.decision()
        archive_decision(self.source, self.directory)
        original = self.directory / "original-decision.json"
        original.write_bytes(original.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "bytes changed"):
            audit_decision_archive(self.archive_path)

    def test_archived_asset_tampering_and_missing_inventory_are_rejected(self):
        self.decision()
        archive_decision(self.source, self.directory)
        asset = self.directory / "inputs" / "asset.pdf"
        raw = asset.read_bytes()
        asset.write_bytes(raw + b"changed")
        with self.assertRaises(ValueError):
            preflight_bibliographic_decision(self.archive_path)
        asset.write_bytes(raw)
        (self.directory / "inputs" / "inventory.json").unlink()
        with self.assertRaises(OSError):
            audit_decision_archive(self.archive_path)

    def test_existing_directory_and_invalid_receipt_are_rejected(self):
        self.decision()
        archive_decision(self.source, self.directory)
        raw = self.archive_path.read_bytes()
        with self.assertRaises(FileExistsError):
            archive_decision(self.source, self.directory)
        self.assertEqual(self.archive_path.read_bytes(), raw)
        self.source.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            archive_decision(self.source, self.root / "invalid")
        self.assertFalse((self.root / "invalid").exists())

    def test_sbn_and_independent_evidence_survive_with_original_binding(self):
        record = self.fixture.root / "record.txt"
        record.write_text("Titolo: Dizionario della Resistenza\n", encoding="utf-8")
        self.fixture.manifest["independent_record_manifest"] = {
            "source_id": "fixture", "source_record_id": "record:fixture",
            "source_url": "https://example.invalid/record", "record_path": str(record),
            "expected_sha256": hashlib.sha256(record.read_bytes()).hexdigest()}
        run = self.fixture.root / "sbn"
        run_z3950_search(config(), run, fetch=lambda _: {
            "record_count": 1, "records": ["Titolo: Dizionario della Resistenza"]})
        self.fixture.manifest["z3950_comparison_manifest"] = {
            "run_dir": str(run), "publication_manifest": dict(self.fixture.manifest)}
        self.decision()
        archive_decision(self.source, self.directory)
        self.fixture.doCleanups()
        self.assertEqual(preflight_bibliographic_decision(self.archive_path)["status"], "ready_for_preview")

    def test_source_change_after_archival_does_not_change_the_preserved_decision(self):
        raw = self.decision()
        archive_decision(self.source, self.directory)
        self.source.write_bytes(b"{}")
        self.assertEqual(load_bibliographic_decision(self.archive_path)[0], json.loads(raw))

    def test_rehashed_inventory_still_requires_the_original_decision_binding(self):
        self.decision()
        archive_decision(self.source, self.directory)
        inventory_path = self.directory / "inputs" / "inventory.json"
        inventory = json.loads(inventory_path.read_bytes())
        inventory["original_handoff_sha256"] = "0" * 64
        inventory["inventory_sha256"] = _digest({
            key: value for key, value in inventory.items() if key != "inventory_sha256"})
        inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
        archive = json.loads(self.archive_path.read_bytes())
        archive["inventory_sha256"] = inventory["inventory_sha256"]
        archive["archive_sha256"] = _digest({
            key: value for key, value in archive.items() if key != "archive_sha256"})
        self.archive_path.write_text(json.dumps(archive), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not bind"):
            audit_decision_archive(self.archive_path)
