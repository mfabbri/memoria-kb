"""Import of reviewed claims from the receipt alone, for documents already in the store."""
import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path

import test_research_import as fixtures
from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import _digest, _json_bytes
from caduti_fonti_report.document_analysis.local_source_registration import register_local_source_document
from caduti_fonti_report.document_analysis.research_import import (
    prepare_receipt_import,
    retrieve_recorded_claims,
    retrieve_unapplied_reviews,
)


class ReceiptImportTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ResearchImportTests("test_preview_apply_repeat_and_retrieval")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root, self.db, self.receipts = self.fixture.root, self.fixture.db, self.fixture.receipts

    def register(self):
        """The documents reach the store after the review, so the store is no longer the reviewed catalog."""
        for n, source in enumerate(("cidra", "istituto_parri")):
            register_local_source_document(
                database_path=self.db, file_path=self.root / f"source-{n}.txt", source_id=source,
                title=f"Fixture {n}", access_date="2026-12-21", sources_registry=self.fixture.registry,
                timestamp="2026-12-21T00:00:00Z", apply=True)

    def test_reviewed_catalog_that_grew_after_the_review(self):
        """The case the receipt-only import exists for: the reviewed catalog has been written since."""
        self.register()
        later = self.root / "later.txt"
        later.write_text("Added after the review.", encoding="utf-8")
        before = self.fixture.catalog.read_bytes()
        register_local_source_document(
            database_path=self.fixture.catalog, file_path=later, source_id="cidra", title="Later",
            access_date="2026-12-22", sources_registry=self.fixture.registry,
            timestamp="2026-12-22T00:00:00Z", apply=True)
        self.assertNotEqual(self.fixture.catalog.read_bytes(), before)
        with self.assertRaises(ValueError):
            self.fixture.run_import()  # the reconciliation path keeps the whole-catalog check
        self.assertEqual(self.run_import()["new_record_count"], 6)

    def run_import(self, **kwargs):
        return prepare_receipt_import(receipts=self.receipts, database=self.db, run_id="recovery", **kwargs)

    def rewrite_documents(self, **changes):
        with closing(sqlite3.connect(self.db)) as db, db:
            for document_id, raw in db.execute("SELECT document_id,payload_json FROM source_documents").fetchall():
                db.execute("UPDATE source_documents SET payload_json=? WHERE document_id=?",
                           (json.dumps({**json.loads(raw), **changes}), document_id))

    def refused(self, message):
        before = self.db.read_bytes()
        with self.assertRaisesRegex((ValueError, OSError), message):
            self.run_import(apply=True, expected_payload_hash="0" * 64)
        self.assertEqual(self.db.read_bytes(), before)

    def test_preview_apply_repeat_and_retrieval(self):
        self.register()
        before = self.db.read_bytes()
        preview = self.run_import()
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(preview["record_kind_counts"], {
            "candidate_claim_review_receipt": 2, "candidate_evidence_claim": 2, "historical_review_decision": 2})
        self.assertEqual(preview["documents_without_content_verification"], [])
        digest = preview["batch"]["payload_hash"]
        self.assertEqual(self.run_import(apply=True, expected_payload_hash=digest)["inserted_record_count"], 6)
        self.assertEqual(self.run_import(apply=True, expected_payload_hash=digest)["inserted_record_count"], 0)
        recorded = retrieve_recorded_claims(database=self.db)
        claims = recorded["profiles"][0]["fields"][0]["claims"]
        self.assertEqual(sorted(c["review_decision"] for c in claims), ["accept_candidate", "needs_more_evidence"])
        self.assertNotIn("unapplied_review_record_count", recorded)

    def test_review_without_a_claim_version_is_listed_without_writing(self):
        self.register()
        digest = self.run_import()["batch"]["payload_hash"]
        self.run_import(apply=True, expected_payload_hash=digest)
        self.assertEqual(retrieve_unapplied_reviews(database=self.db)["record_count"], 0)
        with closing(sqlite3.connect(self.db)) as db, db:
            record_id, raw = db.execute("SELECT record_id,payload_json FROM evidence_records "
                                        "WHERE record_kind='historical_review_decision' LIMIT 1").fetchone()
            payload = json.loads(raw)
            del payload.get("payload", payload)["decision"]["source_claim"]
            db.execute("UPDATE evidence_records SET payload_json=? WHERE record_id=?",
                       (json.dumps(payload), record_id))
        before = self.db.read_bytes()
        report = retrieve_unapplied_reviews(database=self.db)
        self.assertEqual([r["record_id"] for r in report["records"]], [record_id])
        self.assertEqual(retrieve_recorded_claims(database=self.db)["unapplied_review_record_count"], 1)
        self.assertEqual(self.db.read_bytes(), before)

    def test_empty_note_from_an_older_wizard_is_kept_and_listed(self):
        self.register()
        receipt = json.loads(self.receipts[1].read_text(encoding="utf-8"))
        receipt["decisions"][0]["note"] = ""
        receipt["decisions_source"]["sha256"] = _digest(_json_bytes({"decisions": receipt["decisions"]}))
        self.receipts[1].write_text(json.dumps(receipt), encoding="utf-8")
        self.assertEqual(self.run_import()["needs_more_evidence_without_note"], ["claim:fixture:1"])

    def test_queue_showing_another_claim_is_refused(self):
        self.register()
        receipt = json.loads(self.receipts[1].read_text(encoding="utf-8"))
        manifest_path = Path(receipt["preview_manifest"]["path"])
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        queue_path = Path(manifest["artifacts"]["review_queue"]["path"])
        queue = json.loads(queue_path.read_text(encoding="utf-8"))
        queue["items"][0]["evidence_span"] = receipt["decisions"][0]["evidence_span"] = "SHOWN"
        queue_path.write_bytes(_json_bytes(queue))
        manifest["artifacts"]["review_queue"]["sha256"] = _digest(queue_path.read_bytes())
        manifest_path.write_bytes(_json_bytes(manifest))
        receipt["preview_artifacts"] = manifest["artifacts"]
        receipt["preview_manifest"]["sha256"] = _digest(manifest_path.read_bytes())
        receipt["decisions_source"]["sha256"] = _digest(_json_bytes({"decisions": receipt["decisions"]}))
        self.receipts[1].write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Review queue items"):
            self.run_import()

    def test_copied_receipt_counts_once_and_disagreement_is_listed(self):
        self.register()
        copy = self.receipts[1].with_name("copy.json")
        copy.write_bytes(self.receipts[1].read_bytes())
        receipt = json.loads(self.receipts[1].read_text(encoding="utf-8"))
        receipt["decisions"][0]["decision"], receipt["decisions"][0]["note"] = "reject_candidate", "second look"
        receipt["decisions_source"]["sha256"] = _digest(_json_bytes({"decisions": receipt["decisions"]}))
        second = self.receipts[1].with_name("second.json")
        second.write_text(json.dumps(receipt), encoding="utf-8")
        first = self.receipts[1]
        self.receipts = [first, copy]
        self.assertEqual(self.run_import()["receipt_count"], 1)
        self.receipts = [first, second]
        listed = self.run_import()["claims_with_multiple_decisions"]
        self.assertEqual([len(v) for v in listed.values()], [2])

    def test_apply_requires_the_previewed_hash(self):
        self.register()
        self.refused("payload hash")

    def test_document_without_content_hash_is_imported_and_declared(self):
        self.register()
        self.rewrite_documents(content_hash="", local_path="")
        preview = self.run_import()
        self.assertEqual(len(preview["documents_without_content_verification"]), 2)

    def test_document_absent_from_store(self):
        self.refused("not in the store")

    def test_document_record_changed(self):
        self.register()
        self.rewrite_documents(title="Another title")
        self.refused("changed since the review")

    def test_document_content_changed(self):
        self.register()
        (self.root / "source-0.txt").write_text("changed", encoding="utf-8")
        self.refused("missing or changed")

    def test_claims_file_changed(self):
        self.register()
        self.fixture.claims[0].write_text("{}", encoding="utf-8")
        self.refused("claims input")

    def test_tampered_receipt(self):
        self.register()
        receipt = json.loads(self.receipts[0].read_text(encoding="utf-8"))
        receipt["decisions"][0]["decision"] = "reject_candidate"
        self.receipts[0].write_text(json.dumps(receipt), encoding="utf-8")
        self.refused("decision digest")


if __name__ == "__main__":
    unittest.main()
