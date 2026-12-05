"""Launcher journeys from a transported package after all original roots are removed."""

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_archive_restore import (
    check_archive_package,
    restore_decision_archive,
)
from caduti_fonti_report.document_analysis.bibliographic_decision_archive import archive_decision
from caduti_fonti_report.document_analysis.bibliographic_review_decision import preflight_bibliographic_decision
from caduti_fonti_report.document_analysis.bibliographic_review_handoff import _digest
from caduti_fonti_report.document_analysis.bibliographic_z3950 import run_z3950_search
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore
from tests import test_bibliographic_decision_archive as archive_fixtures
from tests import test_bibliographic_institutional_evidence as fixtures
from tests.test_bibliographic_z3950 import config


class ArchiveRestoreTests(unittest.TestCase):
    def setUp(self):
        source = archive_fixtures.DecisionArchiveTests(
            methodName="test_source_change_after_archival_does_not_change_the_preserved_decision")
        source.setUp()
        self.addCleanup(source.doCleanups)
        self.source = source
        temp = tempfile.TemporaryDirectory(dir=fixtures.ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.transport = self.root / "transport"
        self.package = self.transport / "decision-archive.json"
        self.destination = self.root / "restored"

    def transport_archive(self, kind="a", *, optional=False, expired=False):
        if optional:
            record = self.source.fixture.root / "record.txt"
            record.write_text("Titolo: Dizionario della Resistenza\n", encoding="utf-8")
            manifest = self.source.fixture.manifest
            manifest["independent_record_manifest"] = {
                "source_id": "fixture", "source_record_id": "record:fixture",
                "source_url": "https://example.invalid/record", "record_path": str(record),
                "expected_sha256": hashlib.sha256(record.read_bytes()).hexdigest()}
            run = self.source.fixture.root / "sbn"
            run_z3950_search(config(), run, fetch=lambda _: {
                "record_count": 1, "records": ["Titolo: Dizionario della Resistenza"]})
            manifest["z3950_comparison_manifest"] = {
                "run_dir": str(run), "publication_manifest": dict(manifest)}
        raw = self.source.decision(kind)
        if expired:
            receipt = json.loads(raw)
            receipt.update(decision_at=(datetime.now(UTC) - timedelta(days=3)).isoformat(),
                           expires_at=(datetime.now(UTC) - timedelta(days=1)).isoformat())
            self.source.write_receipt(receipt)
            raw = self.source.source.read_bytes()
        self.original_raw = raw
        self.receipt = json.loads(raw)
        archive_decision(self.source.source, self.source.directory)
        self.source_digest = json.loads(self.source.archive_path.read_bytes())["archive_sha256"]
        shutil.copytree(self.source.directory, self.transport)
        original_directory = self.source.directory
        self.source.doCleanups()
        self.assertFalse(original_directory.exists())
        self.assertFalse(self.source.source.exists())

    def launch(self, name, *args):
        return subprocess.run([str(fixtures.LAUNCHER), "bibliography", name,
                               "--decision-receipt", str(self.package), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def test_check_uses_only_transported_bytes_and_leaves_them_identical(self):
        self.transport_archive()
        before = {str(p.relative_to(self.transport)): p.read_bytes()
                  for p in self.transport.rglob("*") if p.is_file()}
        result = self.launch("decision-archive-check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "storage_verified")
        after = {str(p.relative_to(self.transport)): p.read_bytes()
                 for p in self.transport.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_restore_and_preflight_preserve_original_decision(self):
        self.transport_archive()
        result = self.launch("decision-archive-restore", "--run-dir", self.destination)
        self.assertEqual(result.returncode, 0, result.stderr)
        restored = self.destination / "decision-archive.json"
        self.assertEqual((self.destination / "original-decision.json").read_bytes(), self.original_raw)
        self.assertEqual(preflight_bibliographic_decision(restored)["status"], "ready_for_preview")
        self.assertEqual(json.loads(result.stdout)["restored_from_archive_sha256"], self.source_digest)

    def test_preflight_restore_option_is_repeatable(self):
        self.transport_archive()
        results = []
        for _ in range(2):
            result = self.launch("review-preflight", "--restore-dir", self.destination)
            self.assertEqual(result.returncode, 0, result.stderr)
            results.append(json.loads(result.stdout))
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0]["decision_receipt"]["receipt_sha256"], self.receipt["receipt_sha256"])

    def test_acquisition_preview_apply_and_retry_after_restore(self):
        self.transport_archive()
        database = self.root / "catalog.sqlite"
        SQLiteEvidenceStore(database).init_schema()
        before = database.read_bytes()
        args = ["--restore-dir", self.destination, "--database", database,
                "--run-dir", self.root / "acquisition"]
        result = self.launch("acquire-pdf", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, database.read_bytes())
        for status in ("registered", "already_registered"):
            result = self.launch("acquire-pdf", *args, "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], status)
            self.assertEqual(payload["receipt"]["approval_id"],
                             "bibliographic-decision:" + self.receipt["receipt_sha256"])

    def test_optional_sbn_and_independent_record_can_be_restored(self):
        self.transport_archive(optional=True)
        restore_decision_archive(self.package, self.destination)
        self.assertEqual(preflight_bibliographic_decision(
            self.destination / "decision-archive.json")["status"], "ready_for_preview")

    def test_deferred_and_expired_decisions_remain_blocked(self):
        self.transport_archive("r")
        result = self.launch("review-preflight", "--restore-dir", self.destination)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["reasons"], ["decision_deferred"])

    def test_expired_authorization_is_not_renewed(self):
        self.transport_archive(expired=True)
        result = self.launch("review-preflight", "--restore-dir", self.destination)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("expires_at_invalid", json.loads(result.stdout)["reasons"])

    def test_tampered_copy_is_rejected_before_destination_is_created(self):
        self.transport_archive()
        asset = self.transport / "inputs" / "asset.pdf"
        asset.write_bytes(asset.read_bytes() + b"tampered")
        result = self.launch("decision-archive-restore", "--run-dir", self.destination)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.destination.exists())

    def test_incomplete_destination_is_preserved_and_refused(self):
        self.transport_archive()
        self.destination.mkdir()
        marker = self.destination / "partial.txt"
        marker.write_text("keep", encoding="utf-8")
        result = self.launch("decision-archive-restore", "--run-dir", self.destination)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_inventory_path_traversal_is_rejected_even_with_recomputed_hashes(self):
        self.transport_archive()
        inventory_path = self.transport / "inputs" / "inventory.json"
        inventory = json.loads(inventory_path.read_bytes())
        inventory["files"][0]["path"] = "../../outside.json"
        inventory["inventory_sha256"] = _digest({
            k: v for k, v in inventory.items() if k != "inventory_sha256"})
        inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
        archive = json.loads(self.package.read_bytes())
        archive["inventory_sha256"] = inventory["inventory_sha256"]
        archive["archive_sha256"] = _digest({k: v for k, v in archive.items() if k != "archive_sha256"})
        self.package.write_text(json.dumps(archive), encoding="utf-8")
        with self.assertRaises(ValueError):
            check_archive_package(self.package)

    def test_a_restored_archive_can_be_transported_and_restored_again(self):
        self.transport_archive()
        restore_decision_archive(self.package, self.destination)
        second_copy = self.root / "second-copy"
        shutil.copytree(self.destination, second_copy)
        for directory in (self.transport, self.destination):
            self.assertTrue(directory.resolve().is_relative_to(self.root.resolve()))
            shutil.rmtree(directory)
        second_destination = self.root / "second-restore"
        restore_decision_archive(second_copy / "decision-archive.json", second_destination)
        self.assertEqual(preflight_bibliographic_decision(
            second_destination / "decision-archive.json")["status"], "ready_for_preview")
        self.assertEqual((second_destination / "original-decision.json").read_bytes(), self.original_raw)

    def test_reuse_rejects_a_different_source_archive(self):
        self.transport_archive()
        restore_decision_archive(self.package, self.destination)
        before = (self.destination / "decision-archive.json").read_bytes()
        archive = json.loads(self.package.read_bytes())
        archive["restored_from_archive_sha256"] = "0" * 64
        archive["archive_sha256"] = _digest({k: v for k, v in archive.items() if k != "archive_sha256"})
        self.package.write_text(json.dumps(archive), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "another archive"):
            restore_decision_archive(self.package, self.destination)
        self.assertEqual((self.destination / "decision-archive.json").read_bytes(), before)

    def test_manifest_references_outside_the_package_are_rejected(self):
        self.transport_archive()
        inventory_path = self.transport / "inputs" / "inventory.json"
        inventory = json.loads(inventory_path.read_bytes())
        manifest = inventory["manifest"]
        manifest["page_evidence_path"] = self.receipt["manifest"]["page_evidence_path"]
        (self.transport / "inputs" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        inventory["inventory_sha256"] = _digest({
            k: v for k, v in inventory.items() if k != "inventory_sha256"})
        inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
        archive = json.loads(self.package.read_bytes())
        archive["inventory_sha256"] = inventory["inventory_sha256"]
        archive["archive_sha256"] = _digest({k: v for k, v in archive.items() if k != "archive_sha256"})
        self.package.write_text(json.dumps(archive), encoding="utf-8")
        with self.assertRaises(ValueError):
            restore_decision_archive(self.package, self.destination)
        self.assertFalse(self.destination.exists())
