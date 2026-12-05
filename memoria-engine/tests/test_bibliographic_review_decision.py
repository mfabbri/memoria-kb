"""Synthetic launcher journeys from bibliographic dossier to decision and preview."""

import json
import sqlite3
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta

from caduti_fonti_report.document_analysis.bibliographic_review_decision import (
    _publish,
    acquire_bibliographic_decision,
    load_bibliographic_decision,
    preflight_bibliographic_decision,
    preview_bibliographic_decision,
    run_bibliographic_review_wizard,
)
from caduti_fonti_report.document_analysis.bibliographic_review_handoff import _digest, review_preflight
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore
from tests.test_bibliographic_institutional_evidence import LAUNCHER, InstitutionalEvidenceTests


class BibliographicDecisionTests(unittest.TestCase):
    def setUp(self):
        fixture = InstitutionalEvidenceTests(methodName="test_title_variant_access_and_missing_extent_stay_unqualified")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.root = fixture.root
        self.manifest = fixture.manifest
        self.manifest_path = self.root / "manifest.json"
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        self.output = self.root / "decision.json"

    def answers(self, decision="r", confirm="CONFERMO"):
        values = [decision, "fixture-historian", "Require independent extent and credits."]
        if decision == "a":
            values += ["si", (datetime.now(UTC) + timedelta(days=1)).isoformat()]
        return values + [confirm]

    def wizard(self, answers):
        values = iter(answers)
        return run_bibliographic_review_wizard(self.manifest, self.output,
                                              input_fn=lambda _: next(values), output_fn=lambda _: None)

    def launch_wizard(self, decision):
        return subprocess.run([str(LAUNCHER), "bibliography", "review-wizard", "--input",
                               str(self.manifest_path), "--output", str(self.output)],
                              input="\n".join(self.answers(decision)) + "\n",
                              capture_output=True, text=True, check=False)

    def test_launcher_defer_preserves_lacuna_and_binding(self):
        result = self.launch_wizard("r")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["decision"], "defer")
        receipt, handoff = load_bibliographic_decision(self.output)
        self.assertEqual(receipt["handoff_sha256"], handoff["handoff_sha256"])
        self.assertEqual(receipt["note"], "Require independent extent and credits.")
        self.assertIsNone(receipt["expires_at"])
        self.assertFalse(receipt["claim_eligible"])
        self.assertFalse(receipt["reviewer_identity_authenticated"])
        self.assertIn("expected_sha256", result.stderr)
        self.assertIn("publication_extent", result.stderr)

    def test_launcher_authorize_has_scope_expiry_and_no_acquisition(self):
        result = self.launch_wizard("a")
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt, _ = load_bibliographic_decision(self.output)
        self.assertEqual(receipt["decision"], "authorize")
        self.assertTrue(receipt["unresolved_items_acknowledged"])
        self.assertEqual(receipt["authorized_scope"], "register_unreviewed_source_document")
        self.assertIsNone(receipt["source_document_id"])
        self.assertFalse(json.loads(result.stdout)["applied"])

    def test_cancel_eof_and_unacknowledged_authorization_write_nothing(self):
        for answers in (["q"], self.answers(confirm="no"), ["a", "reviewer", "note", "no"]):
            with self.subTest(answers=answers):
                self.assertEqual(self.wizard(answers)["status"], "cancelled")
                self.assertFalse(self.output.exists())
        result = subprocess.run([str(LAUNCHER), "bibliography", "review-wizard", "--input",
                                 str(self.manifest_path), "--output", str(self.output)],
                                input="", capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "cancelled")
        self.assertFalse(self.output.exists())

    def test_changed_dossier_before_confirmation_blocks_publication(self):
        answers = iter(self.answers())

        def ask(prompt):
            answer = next(answers)
            if "CONFERMO" in prompt:
                self.fixture.page_path.write_bytes(self.fixture.page_path.read_bytes() + b' ')
            return answer

        with self.assertRaises(ValueError):
            run_bibliographic_review_wizard(self.manifest, self.output, input_fn=ask, output_fn=lambda _: None)
        self.assertFalse(self.output.exists())

    def test_receipt_tampering_and_existing_output_are_rejected(self):
        self.wizard(self.answers())
        raw = self.output.read_bytes()
        with self.assertRaises(ValueError):
            self.wizard(self.answers("a"))
        self.assertEqual(self.output.read_bytes(), raw)
        receipt = json.loads(raw)
        receipt["decision"] = "authorize"
        self.output.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_bibliographic_decision(self.output)

    def test_invalid_reviewer_note_or_expiry_writes_nothing(self):
        for answers in (["r", "", "note"], ["r", "reviewer", ""],
                        ["a", "reviewer", "note", "si", "2000-01-01T00:00:00+00:00"],
                        ["a", "reviewer", "note", "si", "2030-01-01T00:00:00"]):
            with self.subTest(answers=answers), self.assertRaises(ValueError):
                self.wizard(answers)
            self.assertFalse(self.output.exists())

    def test_receipt_preflight_and_pdf_preview_from_launcher_leave_database_unchanged(self):
        self.assertEqual(self.launch_wizard("a").returncode, 0)
        database = self.root / "catalog.sqlite"
        SQLiteEvidenceStore(database).init_schema()
        before = database.read_bytes()
        run_dir = self.root / "acquisition"
        preflight = subprocess.run([str(LAUNCHER), "bibliography", "review-preflight",
                                    "--decision-receipt", str(self.output)],
                                   capture_output=True, text=True, check=False)
        self.assertEqual(preflight.returncode, 0, preflight.stderr)
        self.assertEqual(json.loads(preflight.stdout)["status"], "ready_for_preview")
        args = [str(LAUNCHER), "bibliography", "acquire-pdf", "--decision-receipt", str(self.output),
                "--database", str(database), "--run-dir", str(run_dir)]
        preview = subprocess.run(args, capture_output=True, text=True, check=False)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        result = json.loads(preview.stdout)
        self.assertEqual(result["status"], "preview")
        self.assertFalse(result["applied"])
        self.assertEqual(result["receipt"]["original_sha256"],
                         json.loads(self.fixture.draft_path.read_bytes())["expected_sha256"])
        self.assertEqual(result["preflight"]["qualified_complete_monograph_count"], 0)
        self.assertFalse(result["receipt"]["claim_eligible"])
        self.assertEqual(database.read_bytes(), before)
        self.assertFalse(run_dir.exists())

    def test_explicit_apply_from_launcher_registers_unreviewed_once(self):
        self.assertEqual(self.launch_wizard("a").returncode, 0)
        database = self.root / "catalog.sqlite"
        SQLiteEvidenceStore(database).init_schema()
        run_dir = self.root / "acquisition"
        args = [str(LAUNCHER), "bibliography", "acquire-pdf", "--decision-receipt", str(self.output),
                "--database", str(database), "--run-dir", str(run_dir), "--apply"]
        results = []
        for expected in ("registered", "already_registered"):
            result = subprocess.run(args, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], expected)
            self.assertTrue(payload["applied"])
            self.assertTrue(payload["receipt"]["indexed"])
            self.assertEqual(payload["receipt"]["review_status"], "unreviewed")
            self.assertFalse(payload["receipt"]["claim_eligible"])
            self.assertEqual(payload["receipt"]["approval_id"],
                             "bibliographic-decision:" + payload["decision_receipt"]["receipt_sha256"])
            results.append(payload)
        self.assertEqual(results[0]["receipt"], results[1]["receipt"])
        with closing(sqlite3.connect(database)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM evidence_claims").fetchone()[0], 0)
        self.assertTrue((run_dir / "acquisition-receipt.json").exists())
        self.assertTrue((run_dir / "text-index.json").exists())

    def test_deferred_receipt_exposes_note_and_blocks_preview(self):
        self.wizard(self.answers())
        data = review_preflight({"decision_receipt_path": str(self.output)})
        self.assertEqual(data["status"], "blocked")
        self.assertEqual(data["reasons"], ["decision_deferred"])
        self.assertEqual(data["reviewer_note"], "Require independent extent and credits.")
        with self.assertRaisesRegex(ValueError, "decision_deferred"):
            preview_bibliographic_decision(self.output, self.root / "absent.sqlite", self.root / "run")
        with self.assertRaisesRegex(ValueError, "decision_deferred"):
            acquire_bibliographic_decision(self.output, self.root / "absent.sqlite", self.root / "run", apply=True)
        with self.assertRaises(ValueError):
            review_preflight({"decision_receipt_path": str(self.output), "approval": {}})
        self.assertFalse((self.root / "absent.sqlite").exists())

    def test_expired_receipt_is_consultable_and_cannot_preview(self):
        self.wizard(self.answers("a"))
        receipt = json.loads(self.output.read_bytes())
        receipt.update(decision_at=(datetime.now(UTC) - timedelta(days=2)).isoformat(),
                       expires_at=(datetime.now(UTC) - timedelta(days=1)).isoformat())
        receipt["receipt_sha256"] = _digest({k: v for k, v in receipt.items() if k != "receipt_sha256"})
        self.output.write_text(json.dumps(receipt), encoding="utf-8")
        self.assertEqual(preflight_bibliographic_decision(self.output)["status"], "blocked")
        with self.assertRaisesRegex(ValueError, "expires_at_invalid"):
            preview_bibliographic_decision(self.output, self.root / "absent.sqlite", self.root / "run")
        with self.assertRaisesRegex(ValueError, "expires_at_invalid"):
            acquire_bibliographic_decision(self.output, self.root / "absent.sqlite", self.root / "run", apply=True)

    def test_changed_asset_blocks_receipt_consumers(self):
        self.wizard(self.answers("a"))
        receipt = json.loads(self.output.read_bytes())
        from pathlib import Path
        draft = json.loads(Path(receipt["manifest"]["draft_path"]).read_bytes())
        source = Path(draft["local_path"])
        source.write_bytes(source.read_bytes() + b' changed')
        with self.assertRaises(ValueError):
            preflight_bibliographic_decision(self.output)
        with self.assertRaises(ValueError):
            preview_bibliographic_decision(self.output, self.root / "absent.sqlite", self.root / "run")
        with self.assertRaises(ValueError):
            acquire_bibliographic_decision(self.output, self.root / "absent.sqlite", self.root / "run", apply=True)

    def test_concurrent_publication_preserves_one_complete_receipt(self):
        def publish(value):
            try:
                _publish({"decision": value}, self.output)
                return "saved"
            except FileExistsError:
                return "collision"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(publish, ["authorize", "defer"]))
        self.assertCountEqual(results, ["saved", "collision"])
        self.assertIn(json.loads(self.output.read_bytes())["decision"], {"authorize", "defer"})
        self.assertEqual(sorted(path.name for path in self.root.iterdir() if path.name.startswith("tmp")), [])


if __name__ == "__main__":
    unittest.main()
