import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from caduti_fonti_report.document_analysis.candidate_claim_reconciliation import prepare_claim_reconciliation
from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    build_candidate_evidence_claim_review,
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.document_analysis.evidence_store_import import import_document_analysis_evidence_to_db
from caduti_fonti_report.document_analysis.local_source_registration import register_local_source_document
from caduti_fonti_report.document_analysis.research_import import prepare_research_import, retrieve_research
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class ResearchImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = self.root / "operational.sqlite"
        self.catalog = self.root / "validation.sqlite"
        for db in (self.db, self.catalog):
            SQLiteEvidenceStore(db).init_schema()
        self.registry = Path(__file__).resolve().parents[2] / "memoria-sources/registry/camalanca_fonti.yaml"
        self.profile = self.root / "profile.jsonld"
        self.profile.write_text('{"@id":"person:fixture"}', encoding="utf-8")
        self.profile_before = self.profile.read_bytes()
        self.previews, self.claims, self.receipts = [], [], []
        for n, source in enumerate(("cidra", "istituto_parri")):
            file = self.root / f"source-{n}.txt"
            file.write_text(f"Testimony {n}", encoding="utf-8")
            options = dict(file_path=file, source_id=source, title=f"Fixture {n}", access_date="2026-12-21",
                           sources_registry=self.registry, timestamp="2026-12-21T00:00:00Z")
            register_local_source_document(database_path=self.catalog, apply=True, **options)
            preview = register_local_source_document(database_path=self.db, **options)
            doc_id = preview["source_document"]["document_id"]
            preview_path = self.root / f"doc-{n}.json"
            preview_path.write_text(json.dumps(preview), encoding="utf-8")
            self.previews.append(preview_path)
            claim = {"@type": "CandidateEvidenceClaim", "claim_id": f"claim:fixture:{n}",
                     "profile_id": "event:fixture", "source_id": source, "source_document_id": doc_id,
                     "field": "date", "value": str(n), "evidence_span": f"Testimony {n}",
                     "extraction_method": "manual", "confidence": 0.7, "review_status": "unreviewed"}
            claim_path = self.root / f"claims-{n}.json"
            claim_path.write_text(json.dumps({"@type": "CandidateEvidenceClaimSet",
                                              "candidate_evidence_claims": [claim]}), encoding="utf-8")
            self.claims.append(claim_path)
        request = self.root / "request.json"
        request.write_text(json.dumps({"profile_ids": ["event:fixture"], "inputs": [
            {"claims_json": str(path)} for path in self.claims]}), encoding="utf-8")
        prepare_claim_reconciliation(request_json=request, database=self.catalog, output_dir=self.root / "reconcile")
        self.reconciliation = self.root / "reconcile/claim-reconciliation.json"
        for n, claim in enumerate(self.claims):
            folder = self.root / f"review-{n}"
            build_candidate_evidence_claim_review(claims_json=claim, source_documents_db=self.catalog,
                output_dir=folder, reconciliation_json=self.reconciliation)
            answers = iter(("fixture-reviewer", "a" if n == 0 else "e", "missing original" if n else "", "s"))
            receipt = run_candidate_evidence_claim_review_wizard(
                manifest_json=folder / "candidate_claim_review_manifest.json",
                input_fn=lambda _, answers=answers: next(answers), output_fn=lambda _: None)
            receipt_path = self.root / f"receipt-{n}.json"
            receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
            self.receipts.append(receipt_path)

    def run_import(self, **kwargs):
        return prepare_research_import(reconciliation=self.reconciliation, validation_catalog=self.catalog,
            receipts=self.receipts, document_previews=self.previews, database=self.db, run_id="fixture-run", **kwargs)

    def test_preview_apply_repeat_and_retrieval(self):
        before = self.db.read_bytes()
        preview = self.run_import()
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(preview["new_document_count"], 2)
        self.assertEqual(preview["record_kind_counts"]["candidate_evidence_claim"], 2)
        self.assertEqual(preview["record_kind_counts"]["candidate_claim_reconciliation"], 1)
        self.assertEqual(preview["record_kind_counts"]["historical_review_decision"], 2)
        self.assertEqual(self.run_import(apply=True)["inserted_record_count"], len(preview["records"]))
        again = self.run_import(apply=True)
        self.assertFalse(again["batch_created"])
        self.assertEqual(again["inserted_record_count"], 0)
        view = retrieve_research(database=self.db, profile_id="event:fixture")
        groups = [r["payload"] for r in view["stored_records"] if r["record_kind"] == "candidate_claim_reconciliation"]
        self.assertEqual(groups[0]["status"], "different_values")
        self.assertEqual(len(view["conflicts"]), 1)
        self.assertEqual(len(view["claim_decisions"]), 2)
        decisions = [r["payload"]["decision"]["decision"] for r in view["stored_records"]
                     if r["record_kind"] == "historical_review_decision"]
        self.assertCountEqual(decisions, ["accept_candidate", "needs_more_evidence"])
        self.assertEqual(self.profile.read_bytes(), self.profile_before)
        launcher = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")
        result = subprocess.run([str(launcher), "consolidate", "research-retrieve", "--database", str(self.db),
                                 "--profile-id", "event:fixture"], check=True, capture_output=True, text=True,
                                encoding="utf-8")
        fresh_view = json.loads(result.stdout)
        self.assertEqual(fresh_view["record_count"], len(preview["records"]))
        self.assertEqual(len(fresh_view["conflicts"]), 1)

    def test_changed_document_rejected_without_writes(self):
        (self.root / "source-0.txt").write_text("changed", encoding="utf-8")
        before = self.db.read_bytes()
        with self.assertRaises(ValueError):
            self.run_import(apply=True)
        self.assertEqual(self.db.read_bytes(), before)

    def test_empty_bundle_and_atomic_failure(self):
        store = SQLiteEvidenceStore(self.db)
        before = self.db.read_bytes()
        with self.assertRaises(ValueError):
            store.import_research_bundle(batch={}, records=[], documents={}, apply=True)
        with self.assertRaises(ValueError):
            import_document_analysis_evidence_to_db(run_dir=self.root, db_path=self.db)
        self.assertEqual(self.db.read_bytes(), before)
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("CREATE TRIGGER fail_record BEFORE INSERT ON evidence_records "
                               "BEGIN SELECT RAISE(ABORT, 'fixture failure'); END")
        before = self.db.read_bytes()
        with self.assertRaises(sqlite3.IntegrityError):
            self.run_import(apply=True)
        self.assertEqual(self.db.read_bytes(), before)

    def test_tampered_receipt_rejected(self):
        receipt = json.loads(self.receipts[0].read_text(encoding="utf-8"))
        receipt["decisions"][0]["decision"] = "reject_candidate"
        self.receipts[0].write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_import(apply=True)
