"""Exact archive selection through the installed launcher with synthetic dossiers."""

import json
import sqlite3
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_decision_archive import archive_decision
from caduti_fonti_report.document_analysis.bibliographic_dossier_catalog import register_dossier
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore
from tests import test_bibliographic_decision_archive as archive_fixtures
from tests import test_bibliographic_institutional_evidence as fixtures


class DossierCatalogTests(unittest.TestCase):
    def setUp(self):
        source = archive_fixtures.DecisionArchiveTests(
            methodName="test_source_change_after_archival_does_not_change_the_preserved_decision")
        source.setUp()
        self.addCleanup(source.doCleanups)
        self.source = source
        source.decision()
        archive_decision(source.source, source.directory)
        temp = tempfile.TemporaryDirectory(dir=fixtures.ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.catalog = self.root / "dossiers.sqlite"
        draft = json.loads(source.fixture.draft_path.read_bytes())
        self.asset = draft["asset_id"]
        self.digest = json.loads(source.archive_path.read_bytes())["archive_sha256"]

    def launch(self, name, *args):
        return subprocess.run([str(fixtures.LAUNCHER), "bibliography", name, *map(str, args)],
                              capture_output=True, text=True, check=False)

    def register(self):
        result = self.launch("dossier-register", "--decision-receipt", self.source.archive_path,
                             "--dossier-catalog", self.catalog)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def asset_args(self):
        return ["--asset-id", self.asset, "--dossier-catalog", self.catalog]

    def test_registration_retry_and_read_commands_preserve_index_bytes(self):
        self.assertEqual(self.register()["status"], "registered")
        before = self.catalog.read_bytes()
        self.assertEqual(self.register()["status"], "already_registered")
        self.assertEqual(before, self.catalog.read_bytes())
        for command in ("dossier-list", "dossier-show", "review-preflight"):
            result = self.launch(command, *self.asset_args())
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(before, self.catalog.read_bytes())
        listing = json.loads(self.launch("dossier-list", *self.asset_args()).stdout)
        self.assertEqual(listing["count"], 1)
        self.assertEqual(listing["items"][0]["metadata_status"], "registered_snapshot")
        self.assertEqual(listing["items"][0]["availability"], "envelope_matches")

    def test_concurrent_registration_has_one_complete_entry(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: register_dossier(self.source.archive_path, self.catalog), range(2)))
        self.assertEqual(sorted(row["status"] for row in results), ["already_registered", "registered"])
        listing = self.launch("dossier-list", "--dossier-catalog", self.catalog)
        self.assertEqual(json.loads(listing.stdout)["count"], 1)

    def test_detail_presents_original_decision_and_review_questions(self):
        self.register()
        result = self.launch("dossier-show", *self.asset_args())
        self.assertEqual(result.returncode, 0, result.stderr)
        detail = json.loads(result.stdout)
        receipt = json.loads(self.source.source.read_bytes())
        self.assertEqual(detail["entry"]["receipt_sha256"], receipt["receipt_sha256"])
        self.assertEqual(detail["reviewer_note"], receipt["note"])
        self.assertEqual(len(detail["review_questions"]), 4)
        self.assertFalse(detail["claim_eligible"])
        self.assertEqual(detail["review_status"], "unreviewed")

    def test_preflight_and_acquisition_by_asset_preserve_original_approval(self):
        self.register()
        preflight = self.launch("review-preflight", *self.asset_args())
        self.assertEqual(preflight.returncode, 0, preflight.stderr)
        self.assertEqual(json.loads(preflight.stdout)["status"], "ready_for_preview")
        database = self.root / "catalog.sqlite"
        SQLiteEvidenceStore(database).init_schema()
        before = database.read_bytes()
        args = [*self.asset_args(), "--database", database, "--run-dir", self.root / "acquisition"]
        result = self.launch("acquire-pdf", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, database.read_bytes())
        receipt_digest = json.loads(self.source.source.read_bytes())["receipt_sha256"]
        for status in ("registered", "already_registered"):
            result = self.launch("acquire-pdf", *args, "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], status)
            self.assertEqual(payload["receipt"]["approval_id"], "bibliographic-decision:" + receipt_digest)

    def test_ambiguity_requires_an_explicit_archive_digest(self):
        self.register()
        deferred = json.loads(self.source.source.read_bytes())
        deferred.update(decision="defer", expires_at=None, unresolved_items_acknowledged=False)
        self.source.write_receipt(deferred)
        other = self.root / "deferred"
        archive_decision(self.source.source, other)
        registration = register_dossier(other / "decision-archive.json", self.catalog)
        result = self.launch("review-preflight", *self.asset_args())
        self.assertEqual(result.returncode, 2)
        self.assertIn("Multiple dossiers", result.stderr)
        result = self.launch("review-preflight", *self.asset_args(), "--archive-sha256",
                             registration["entry"]["archive_sha256"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["reasons"], ["decision_deferred"])
        result = self.launch("review-preflight", *self.asset_args(), "--archive-sha256", self.digest)
        self.assertEqual(json.loads(result.stdout)["status"], "ready_for_preview")

    def test_exact_lookup_does_not_infer_similar_names(self):
        self.register()
        for wrong in (self.asset + "-other", self.asset.upper(), "' OR 1=1 --"):
            with self.subTest(asset=wrong):
                result = self.launch("dossier-list", "--dossier-catalog", self.catalog, "--asset-id", wrong)
                self.assertEqual(json.loads(result.stdout)["count"], 0)
                result = self.launch("dossier-show", "--dossier-catalog", self.catalog, "--asset-id", wrong)
                self.assertEqual(result.returncode, 2)

    def test_missing_archive_is_visible_and_cannot_be_selected(self):
        self.register()
        self.source.archive_path.unlink()
        result = self.launch("dossier-list", *self.asset_args())
        self.assertEqual(json.loads(result.stdout)["items"][0]["availability"], "missing")
        result = self.launch("review-preflight", *self.asset_args())
        self.assertEqual(result.returncode, 2)

    def test_changed_input_blocks_fresh_selection(self):
        self.register()
        asset = self.source.directory / "inputs" / "asset.pdf"
        asset.write_bytes(asset.read_bytes() + b"changed")
        result = self.launch("dossier-show", *self.asset_args())
        self.assertEqual(result.returncode, 2)
        database = self.root / "absent.sqlite"
        result = self.launch("acquire-pdf", *self.asset_args(), "--database", database,
                             "--run-dir", self.root / "acquisition", "--apply")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(database.exists())

    def test_index_metadata_cannot_override_the_verified_archive(self):
        self.register()
        with closing(sqlite3.connect(self.catalog)) as connection, connection:
            raw = connection.execute("SELECT entry_json FROM dossier_archives").fetchone()[0]
            entry = json.loads(raw)
            entry["title"] = "Wrong title in index"
            connection.execute("UPDATE dossier_archives SET entry_json=?", (json.dumps(entry),))
        result = self.launch("review-preflight", *self.asset_args())
        self.assertEqual(result.returncode, 2)
        self.assertIn("changed since registration", result.stderr)

    def test_expired_decision_is_consultable_and_remains_blocked(self):
        expired = json.loads(self.source.source.read_bytes())
        expired.update(decision_at=(datetime.now(UTC) - timedelta(days=3)).isoformat(),
                       expires_at=(datetime.now(UTC) - timedelta(days=1)).isoformat())
        self.source.write_receipt(expired)
        archive = self.root / "expired"
        archive_decision(self.source.source, archive)
        register_dossier(archive / "decision-archive.json", self.catalog)
        self.assertEqual(self.launch("dossier-show", *self.asset_args()).returncode, 0)
        result = self.launch("review-preflight", *self.asset_args())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("expires_at_invalid", json.loads(result.stdout)["reasons"])

    def test_existing_evidence_database_is_refused_without_changes(self):
        SQLiteEvidenceStore(self.catalog).init_schema()
        before = self.catalog.read_bytes()
        result = self.launch("dossier-register", "--decision-receipt", self.source.archive_path,
                             "--dossier-catalog", self.catalog)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(before, self.catalog.read_bytes())

    def test_missing_index_is_not_created_by_read_commands(self):
        result = self.launch("dossier-list", "--dossier-catalog", self.catalog)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.catalog.exists())

    def test_incomplete_selection_flags_are_rejected(self):
        result = self.launch("review-preflight", "--asset-id", self.asset)
        self.assertEqual(result.returncode, 2)
        result = self.launch("review-preflight", "--decision-receipt", self.source.archive_path,
                             "--dossier-catalog", self.catalog)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.catalog.exists())
