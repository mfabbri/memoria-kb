"""Selected claim comparison using real synthetic transcription-wizard artifacts."""
from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import unittest
from unittest.mock import patch

from tests import test_document_transcription_review as transcription_tests
from caduti_fonti_report.candidate_profile_updates import _validated_claim_review_receipt
from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    build_candidate_evidence_claim_review,
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.document_analysis.document_transcription_review import run_document_transcription_wizard
from caduti_fonti_report.memoria_cli import main
from tests.test_candidate_evidence_claim_review import claim, create_catalog, write_claims, write_quote_verification


class ClaimDocumentComparisonTests(unittest.TestCase):
    def setUp(self):
        fixture = transcription_tests.TranscriptionWizardTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.root = fixture.base
        self.receipt = fixture.output / "transcription-review-receipt.json"
        answers = iter(["synthetic-transcriber", "Campo Formazione recto", "p", "Formazione Alfa",
                        "synthetic-reviewer", "a", "", "s"])
        run_document_transcription_wizard(
            source_report=fixture.report, document_ids=[fixture.ids[0]], output_dir=fixture.output,
            input_fn=lambda _: next(answers), output_fn=lambda _: None,
        )
        self.claims = self.root / "claims.json"
        candidates = [claim(), claim(**{"@id": "claim:other", "value": "Altro comune"})]
        write_claims(self.claims, candidates)
        self.database = create_catalog(self.root)
        self.quotes = write_quote_verification(
            self.root, self.claims, candidates, {item["@id"]: "exact_match" for item in candidates},
        )
        self.preview = self.root / "preview"
        self.manifest = self.preview / "candidate_claim_review_manifest.json"
        self.kwargs = dict(
            claims_json=self.claims, source_documents_db=self.database, output_dir=self.preview,
            quote_verification_path=self.quotes, claim_ids=["claim:synthetic"],
            comparison_claim_id="claim:synthetic", transcription_receipt=self.receipt,
            transcription_document_id=fixture.ids[0],
        )

    def command(self):
        return [str(self.fixture.launcher), "review", "claims-preview", "--claims-json", str(self.claims),
                "--source-documents-db", str(self.database), "--output-dir", str(self.preview),
                "--quote-verification", str(self.quotes), "--claim-id", "claim:synthetic",
                "--comparison-claim-id", "claim:synthetic", "--transcription-receipt", str(self.receipt),
                "--transcription-document-id", self.fixture.ids[0]]

    def wizard(self, answers, output=None):
        choices = iter(answers)
        return run_candidate_evidence_claim_review_wizard(
            manifest_json=self.manifest, input_fn=lambda _: next(choices),
            output_fn=(output.append if output is not None else lambda _: None),
        )

    def test_installed_preview_launcher_and_wizard_entrypoint_keep_sources_distinct(self):
        protected = [self.claims, self.database, self.receipt, *self.fixture.images, *self.fixture.sidecars]
        original = {path: path.read_bytes() for path in protected}
        result = subprocess.run(self.command(), capture_output=True, text=True, encoding="utf-8",
                                env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads(self.manifest.read_bytes())
        self.assertEqual(manifest["schema_version"], "1.4")
        self.assertEqual(manifest["counts"]["claims"], 1)
        markdown = (self.preview / "candidate_claim_review_queue.md").read_text(encoding="utf-8")
        for expected in ("document:synthetic", self.fixture.ids[0], "synthetic:card", "partial",
                         "Formazione Alfa", "Nato a Comune sintetico.", "claim_eligible=false"):
            self.assertIn(expected, markdown)
        self.assertNotIn(self.fixture.ids[1], markdown)
        output = self.root / "claim-receipt.json"
        stdin = io.StringIO("synthetic-claim-reviewer\ne\nServe altra fonte\ns\n")
        with patch("sys.stdin", stdin), patch.object(stdin, "isatty", return_value=True), patch("sys.stdout", new_callable=io.StringIO) as stdout:
            code = main(["review", "claims-wizard", "--manifest", str(self.manifest), "--output", str(output)])
        self.assertEqual(code, 0)
        self.assertIn("Formazione Alfa", stdout.getvalue())
        receipt, _ = _validated_claim_review_receipt(output)
        self.assertEqual(receipt["decision_count"], 1)
        decision = receipt["decisions"][0]
        self.assertEqual(decision["source_document_id"], "document:synthetic")
        self.assertEqual(decision["document_comparison"]["source_document_id"], self.fixture.ids[0])
        self.assertFalse(decision["document_comparison"]["claim_eligible"])
        self.assertFalse(receipt["canonical_write_allowed"])
        self.assertEqual(original, {path: path.read_bytes() for path in protected})

    def test_cancel_and_decline_produce_no_decision(self):
        build_candidate_evidence_claim_review(**self.kwargs)
        for answers in (["q"], ["fixture", "q"], ["fixture", "a", "", "n"]):
            with self.subTest(answers=answers):
                self.assertIsNone(self.wizard(answers))

    def test_selection_without_comparison_and_legacy_preview(self):
        kwargs = {key: value for key, value in self.kwargs.items()
                  if key not in {"comparison_claim_id", "transcription_receipt", "transcription_document_id"}}
        build_candidate_evidence_claim_review(**kwargs)
        receipt = self.wizard(["fixture", "a", "", "s"])
        self.assertEqual(receipt["decision_count"], 1)
        self.assertNotIn("document_comparison", receipt["decisions"][0])

    def test_invalid_selection_or_incomplete_comparison_fails_before_output(self):
        variants = [dict(claim_ids=[]), dict(claim_ids=["missing"]),
                    dict(claim_ids=["claim:synthetic", "claim:synthetic"]),
                    dict(comparison_claim_id="claim:other"), dict(transcription_receipt=None),
                    dict(transcription_document_id=self.fixture.ids[1]), dict(quote_verification_path=None)]
        for variant in variants:
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                build_candidate_evidence_claim_review(**(self.kwargs | variant))
            self.assertFalse(self.preview.exists())

    def test_unconfirmed_or_eligible_transcription_is_rejected(self):
        original = self.receipt.read_bytes()
        for updates in ({"review_complete": False}, {"claim_eligible": True},
                        {"decision_counts": {"accept_transcription": 5}}):
            payload = json.loads(original)
            payload.update(updates)
            self.receipt.write_text(json.dumps(payload), encoding="utf-8")
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                build_candidate_evidence_claim_review(**self.kwargs)
            self.assertFalse(self.preview.exists())
        self.receipt.write_bytes(original)

    def test_tampered_transitive_inputs_fail_before_prompts(self):
        build_candidate_evidence_claim_review(**self.kwargs)
        paths = [self.receipt, self.fixture.output / "transcription-manifest.json",
                 self.fixture.output / "transcription-draft.json", self.fixture.output / "image-1.text.json",
                 self.fixture.images[0], self.fixture.sidecars[0], self.fixture.report, self.quotes]
        for path in paths:
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                self.wizard([])
            path.write_bytes(original)

    def test_rehashed_text_or_parent_cannot_disagree_with_reviewed_source(self):
        manifest_path = self.fixture.output / "transcription-manifest.json"
        text_path = self.fixture.output / "image-1.text.json"
        originals = {path: path.read_bytes() for path in (self.receipt, manifest_path, text_path)}
        for mutation in ("text", "parent", "rejected"):
            manifest = json.loads(originals[manifest_path])
            receipt = json.loads(originals[self.receipt])
            if mutation == "text":
                text = json.loads(originals[text_path])
                text["text"] = "Testo diverso"
                text["text_sha256"] = hashlib.sha256(text["text"].encode()).hexdigest()
                text_path.write_text(json.dumps(text), encoding="utf-8")
                manifest["processed_texts"][0]["sha256"] = hashlib.sha256(text_path.read_bytes()).hexdigest()
                receipt["decisions"][0]["processed_text"] = manifest["processed_texts"][0]
            elif mutation == "parent":
                manifest["images"][0]["parent_source_document_id"] = "different-parent"
            else:
                receipt["decisions"][0]["decision"] = "reject_transcription"
                receipt["decision_counts"] = {"reject_transcription": 1}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            receipt["manifest"]["sha256"] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
            self.receipt.write_text(json.dumps(receipt), encoding="utf-8")
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                build_candidate_evidence_claim_review(**self.kwargs)
            self.assertFalse(self.preview.exists())
            for path, raw in originals.items():
                path.write_bytes(raw)

    def test_changed_input_at_final_confirmation_prevents_receipt(self):
        build_candidate_evidence_claim_review(**self.kwargs)
        choices = iter(["fixture", "a", "", "s"])

        def answer(prompt):
            if prompt.startswith("Confermare"):
                self.fixture.images[0].write_bytes(b"modified-image")
            return next(choices)

        with self.assertRaises(ValueError):
            run_candidate_evidence_claim_review_wizard(
                manifest_json=self.manifest, input_fn=answer, output_fn=lambda _: None,
            )


if __name__ == "__main__":
    unittest.main()
