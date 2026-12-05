"""Synthetic registered citation journeys through the installed launcher."""

import hashlib
import json
import subprocess
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.document_analysis.entity_extraction import extract_document_entities
from tests import test_bibliographic_acquisition as fixtures


class CitationClaimTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.BibliographicAcquisitionTests(methodName="test_citation_packet_revalidates_exact_quote")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.root = fixture.root
        self.database = fixture.db
        self.quote = "Mario Rossi nato il 12 maggio 1920."
        pdf = self.root / "citation.pdf"
        pdf.write_bytes(fixture.pdf_bytes("Documento sintetico", self.quote))
        approved = {**fixture.approval, "local_path": str(pdf),
                    "expected_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
        result = fixture.call("acquire-pdf", "--run-dir", str(fixture.run_dir), "--apply", payload=approved)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = fixture.run_dir / "acquisition-receipt.json"
        match = self.launch("bibliography", "retrieve-matches", "--input", receipt,
                            "--database", self.database, "--query", self.quote)
        self.assertEqual(match.returncode, 0, match.stderr)
        locator = json.loads(match.stdout)["hits"][0]["locator"]
        self.selection = {"items": [{"receipt_path": str(receipt), "start": locator["start"],
                                      "end": locator["end"], "expected_quote": self.quote}]}
        self.selection_path = self.root / "selection.json"
        self.selection_path.write_text(json.dumps(self.selection), encoding="utf-8")
        result = self.launch("bibliography", "citation-packet", "--input", self.selection_path,
                             "--database", self.database)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.packet = json.loads(result.stdout)
        self.packet_path = self.root / "packet.json"
        self.packet_path.write_text(result.stdout, encoding="utf-8")
        self.request = {"subject_id": "person:fixture:mario-1", "subject_name": "Mario Rossi",
                        "field": "birth.date", "value": "12 maggio 1920", "confidence": 0.5,
                        "citation_selection": self.selection}
        self.request_path = self.root / "request.json"
        self.output = self.root / "new-candidate"

    def launch(self, *args, answers=None):
        return subprocess.run([str(fixtures.LAUNCHER), *map(str, args)], input=answers,
                              capture_output=True, text=True, check=False)

    def prepare(self, *, request=None, output=None):
        self.request_path.write_text(json.dumps(self.request if request is None else request), encoding="utf-8")
        return self.launch("review", "citation-prepare", "--input", self.request_path,
                           "--source-documents-db", self.database, "--output-dir", output or self.output)

    def prepared(self):
        result = self.prepare()
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_existing_claims_build_requires_a_source_report(self):
        result = self.launch("review", "claims-build", "--report-json", self.packet_path,
                             "--profile-id", "person:fixture:mario-1", "--source-document-id",
                             self.packet["passages"][0]["source_document_id"],
                             "--output-dir", self.root / "existing-build")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Expected a SourceResearchReport", result.stderr)
        self.assertFalse((self.root / "existing-build").exists())

    def test_existing_entity_extractor_keeps_the_eligibility_gate(self):
        processed = self.root / "processed"
        processed.mkdir()
        passage = self.packet["passages"][0]
        metadata_path = processed / "book.metadata.json"
        metadata_path.write_text(json.dumps({
            "source_document_id": passage["source_document_id"], "source_id": passage["source_id"],
            "claim_eligible": False, "document_class": "bibliographic_document"}), encoding="utf-8")
        (processed / "book.text.json").write_text(json.dumps({
            "source_document_id": passage["source_document_id"], "source_id": passage["source_id"],
            "text": self.quote, "text_status": "extracted", "metadata_file": str(metadata_path)}), encoding="utf-8")
        entities = extract_document_entities(text_dir=processed, metadata_dir=processed)
        self.assertEqual(entities["entity_count"], 0)
        self.assertEqual(entities["skipped_documents"][0]["reason"], "claim_not_eligible_metadata")

    def test_existing_review_requires_a_candidate_set_before_citation_comparison(self):
        result = self.launch("review", "claims-preview", "--claims-json", self.packet_path,
                             "--source-documents-db", self.database, "--output-dir", self.root / "existing-review")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Expected a CandidateEvidenceClaimSet", result.stderr)
        self.assertFalse((self.root / "existing-review").exists())

    def test_new_candidate_and_review_preserve_exact_provenance_without_catalog_writes(self):
        before = self.database.read_bytes()
        result = self.prepared()
        payload = json.loads(Path(result["candidate_claims_path"]).read_bytes())
        claim = payload["candidate_evidence_claims"][0]
        passage = self.packet["passages"][0]
        self.assertEqual(claim["subject_id"], self.request["subject_id"])
        self.assertEqual(claim["source_document_id"], passage["source_document_id"])
        self.assertEqual(claim["quote"], self.quote)
        self.assertEqual(claim["evidence_span"], self.quote)
        self.assertEqual(claim["confidence"], 0.5)
        self.assertEqual(claim["review_status"], "unreviewed")
        self.assertEqual(claim["provenance"]["locator"]["page"], 2)
        self.assertEqual(claim["provenance"]["locator"], passage["locator"])
        self.assertEqual(claim["provenance"]["original_sha256"], passage["original_sha256"])
        self.assertEqual(claim["provenance"]["identity_review_status"], "unreviewed")
        queue = json.loads((self.output / "review" / "candidate_claim_review_queue.json").read_bytes())
        self.assertEqual(queue["items"][0]["bibliographic_citation"], self.packet)
        self.assertFalse(queue["claim_promotion_allowed"])
        self.assertEqual(before, self.database.read_bytes())

    def test_omonimi_with_distinct_explicit_ids_remain_distinct(self):
        first = self.prepared()
        other_request = {**self.request, "subject_id": "person:fixture:mario-2"}
        result = self.prepare(request=other_request, output=self.root / "other-person")
        self.assertEqual(result.returncode, 0, result.stderr)
        second = json.loads(result.stdout)
        self.assertNotEqual(first["claim_id"], second["claim_id"])
        for result in (first, second):
            self.assertEqual(result["identity_review_status"], "unreviewed")
            self.assertFalse(result["canonical_write_allowed"])
            self.assertIsNone(run_candidate_evidence_claim_review_wizard(
                manifest_json=Path(result["review_manifest_path"]), input_fn=lambda _: "q", output_fn=lambda _: None))

    def test_exact_name_and_value_are_required_in_the_quote(self):
        for change in ({"subject_name": "Dino Andreoli"}, {"subject_name": "Mar"},
                       {"value": "12 maggio 1944"}, {"value": "920"}):
            with self.subTest(change=change):
                result = self.prepare(request={**self.request, **change})
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertFalse(self.output.exists())

    def test_invalid_confidence_and_review_flags_are_rejected(self):
        for confidence in (True, float("nan"), float("inf"), -1, 2):
            with self.subTest(confidence=confidence):
                self.assertEqual(self.prepare(request={**self.request, "confidence": confidence}).returncode, 1)
                self.assertFalse(self.output.exists())
        self.assertEqual(self.prepare(request={**self.request, "review_status": "verified"}).returncode, 1)

    def test_altered_quote_is_rejected_before_publication(self):
        self.selection["items"][0]["expected_quote"] = "Mario Rossi nato il 12 maggio 1944."
        result = self.prepare()
        self.assertEqual(result.returncode, 1)
        self.assertFalse(self.output.exists())

    def test_request_changes_block_existing_preview_and_wizard(self):
        result = self.prepared()
        stored_request = Path(result["request_path"])
        stored_request.write_bytes(stored_request.read_bytes() + b" ")
        preview = self.launch("review", "claims-preview", "--claims-json", result["candidate_claims_path"],
                              "--source-documents-db", self.database, "--output-dir", self.root / "new-preview")
        self.assertEqual(preview.returncode, 1)
        self.assertFalse((self.root / "new-preview").exists())
        with self.assertRaises(ValueError):
            run_candidate_evidence_claim_review_wizard(
                manifest_json=Path(result["review_manifest_path"]),
                input_fn=lambda _: self.fail("Changed input must fail before asking the reviewer"))

    def test_candidate_tampering_is_rejected_by_existing_preview(self):
        result = self.prepared()
        path = Path(result["candidate_claims_path"])
        payload = json.loads(path.read_bytes())
        payload["candidate_evidence_claims"][0]["subject_id"] = "person:fixture:unrelated"
        path.write_text(json.dumps(payload), encoding="utf-8")
        preview = self.launch("review", "claims-preview", "--claims-json", path,
                              "--source-documents-db", self.database, "--output-dir", self.root / "new-preview")
        self.assertEqual(preview.returncode, 1)
        self.assertFalse((self.root / "new-preview").exists())

    def test_identical_retry_and_partial_preparation_recover_without_overwriting(self):
        self.prepared()
        before = {str(p.relative_to(self.output)): p.read_bytes() for p in self.output.rglob("*") if p.is_file()}
        (self.output / "citation-selection.json").unlink()
        result = self.prepare()
        self.assertEqual(result.returncode, 0, result.stderr)
        after = {str(p.relative_to(self.output)): p.read_bytes() for p in self.output.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        result = self.prepare(request={**self.request, "confidence": 0.25})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(before, {str(p.relative_to(self.output)): p.read_bytes()
                                  for p in self.output.rglob("*") if p.is_file()})

    def test_catalog_cannot_be_an_output_target(self):
        before = self.database.read_bytes()
        result = self.prepare(output=self.database)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(before, self.database.read_bytes())

    def test_removing_original_proposal_keeps_the_review_reopenable(self):
        result = self.prepared()
        original = self.request_path.read_bytes()
        self.request_path.unlink()
        self.assertEqual(Path(result["request_path"]).read_bytes(), original)
        preview = self.launch("review", "claims-preview", "--claims-json", result["candidate_claims_path"],
                              "--source-documents-db", self.database, "--output-dir", self.root / "reopened-preview")
        self.assertEqual(preview.returncode, 0, preview.stderr)

    def test_changed_source_at_confirmation_blocks_the_fixture_decision(self):
        prepared = self.prepared()
        receipt = json.loads((self.fixture.run_dir / "acquisition-receipt.json").read_bytes())
        original = Path(receipt["original_path"])
        answers = iter(["fixture-reviewer", "e", "Fixture requires independent record", "s"])

        def ask(prompt):
            answer = next(answers)
            if "Confermare" in prompt:
                original.write_bytes(original.read_bytes() + b" changed")
            return answer

        with self.assertRaises(ValueError):
            run_candidate_evidence_claim_review_wizard(
                manifest_json=Path(prepared["review_manifest_path"]), input_fn=ask, output_fn=lambda _: None)

    def test_fixture_review_receipt_feeds_existing_feedback_actions(self):
        prepared = self.prepared()
        before = self.database.read_bytes()
        answers = iter(["fixture-reviewer", "e", "Fixture requires independent birth record", "s"])
        receipt = run_candidate_evidence_claim_review_wizard(
            manifest_json=Path(prepared["review_manifest_path"]), input_fn=lambda _: next(answers), output_fn=lambda _: None)
        self.assertEqual(receipt["decisions"][0]["decision"], "needs_more_evidence")
        self.assertEqual(receipt["decisions"][0]["bibliographic_citation"], self.packet)
        receipt_path = self.root / "fixture-review-receipt.json"
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        actions_path = self.root / "actions.json"
        result = self.launch("feedback", "actions", "--claim-review-receipt", receipt_path,
                             "--claim-id", prepared["claim_id"], "--suggested-source", "storia_memoria_bo",
                             "--output-json", actions_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        actions = json.loads(actions_path.read_bytes())
        self.assertEqual(actions["action_count"], 1)
        action = actions["documents"][0]["actions"][0]
        self.assertEqual(action["person_id"], self.request["subject_id"])
        self.assertEqual(action["claim_review"]["decision"]["bibliographic_citation"], self.packet)
        self.assertFalse(action["execution_allowed"])
        self.assertFalse(action["claim_promotion_allowed"])
        self.assertEqual(before, self.database.read_bytes())
