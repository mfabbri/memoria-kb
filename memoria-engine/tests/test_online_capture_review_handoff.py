"""Offline launcher gate for a catalog-bound online report-to-review handoff."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
import uuid
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.document_analysis.document_transcription_review import run_document_transcription_wizard
from caduti_fonti_report.document_analysis.online_source_acquisition import (
    acquire_online_source_document,
    acquisition_summary,
)
from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class OnlineCaptureReviewHandoffTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1] / ".tmp-tests" / ("t91-" + uuid.uuid4().hex)
        self.root.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.database = self.root / "catalog.sqlite"
        SQLiteEvidenceStore(self.database).init_schema()
        self.registry = self.root / "sources.yml"
        self.registry.write_text("enabled_sources:\n  - partigiani_italia\n", encoding="utf-8")
        self.launcher = Path(sys.executable).with_name("memoria.exe")
        self.profile_id = "person:synthetic:omonimo"
        self.document_id = "partigiani_italia:detail:2"
        documents = []
        for index in (1, 2):
            documents.append(SourceDocument(
                document_id=f"partigiani_italia:detail:{index}", source_id="partigiani_italia",
                title="Persona Omonima", url=f"https://example.org/detail/{index}",
                access_date="2026-11-28",
                raw_text=f"Persona Omonima dettaglio {index}. Nato il 1900.\nSeconda riga.",
                metadata={"partigiani_italia_image_urls_json": json.dumps([
                    {"url": f"https://example.org/image/{index}.jpg", "alt": f"Scheda {index}"}
                ])},
            ))
        self.acquired = [acquire_online_source_document(
            document=document, root_dir=self.root / "acquired", profile_slug="omonimo",
            profile_id=self.profile_id, image_fetcher=lambda _: (b"\xff\xd8fixture\xff\xd9", "image/jpeg"),
        ) for document in documents]
        entries = []
        for index, (document, acquired) in enumerate(zip(documents, self.acquired, strict=True), start=1):
            claims = [{
                "claim_id": f"claim:synthetic:{index}:birth", "subject_id": self.profile_id,
                "field": "birth.year", "value": "1900", "normalized_value": "1900",
                "source_document_id": document.document_id, "source_url": document.url,
                "quote": "Nato il 1900.", "extraction_method": "synthetic_fixture",
                "confidence": 0.8, "review_status": "unreviewed",
                "created_at": "2026-11-28T21:00:00Z",
            }]
            if index == 2:
                claims.append({**claims[0], "claim_id": "claim:synthetic:2:absent",
                               "quote": "Citazione assente dal dettaglio."})
            entries.append({"profile_id": self.profile_id, "result": {"source_id": "partigiani_italia"},
                            "documents": [asdict(document)], "claims": claims,
                            "acquired_documents": [acquired]})
        report = {
            "input_mode": "person_profiles_jsonld",
            "source_selection": {"selected_source_ids": ["partigiani_italia"]},
            "acquired_documents_summary": acquisition_summary(self.acquired),
            "profiles": [{"profile_id": self.profile_id, "results": entries}],
        }
        self.report = self.root / "report.json"
        self.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    def _run(self, args: list[str], *, success: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run([str(self.launcher), *args], capture_output=True, text=True,
                                encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def _register_selected(self) -> None:
        self._run(["documents", "register-online-source", "--database", str(self.database),
                   "--sources-registry", str(self.registry), "--source-report", str(self.report),
                   "--profile-id", self.profile_id, "--document-id", self.document_id,
                   "--include-related-images", "--apply"])

    def _prepare_args(self, output_dir: Path) -> list[str]:
        return ["review", "claims-prepare", "--report-json", str(self.report),
                "--profile-id", self.profile_id, "--source-document-id", self.document_id,
                "--source-documents-db", str(self.database), "--output-dir", str(output_dir)]

    def test_t91a_registered_capture_prepares_selected_claims_and_review_queue(self) -> None:
        missing = self.root / "missing"
        self._run(self._prepare_args(missing), success=False)
        self.assertFalse(missing.exists())
        self._register_selected()
        output = self.root / "handoff"
        result = self._run(self._prepare_args(output))
        self.assertEqual(json.loads(result.stdout)["claim_count"], 2)
        handoff = json.loads((output / "review-handoff.json").read_text(encoding="utf-8"))
        self.assertEqual(handoff["source_document_id"], self.document_id)
        self.assertFalse(handoff["human_review_recorded"])
        queue = json.loads((output / "review" / "candidate_claim_review_queue.json").read_text(encoding="utf-8"))
        self.assertEqual({item["source_document_id"] for item in queue["items"]}, {self.document_id})
        self.assertNotIn("quote_verification", handoff)

    def test_wizard_handoff_validates_before_any_prompt(self) -> None:
        self._register_selected()
        output = self.root / "wizard-handoff"
        self._run(self._prepare_args(output) + ["--quote-check"])
        handoff = output / "review-handoff.json"
        original = handoff.read_bytes()
        prompts = []

        def cancel(prompt):
            prompts.append(prompt)
            return "q"

        self.assertIsNone(run_candidate_evidence_claim_review_wizard(
            manifest_json=handoff, handoff_json=handoff, input_fn=cancel, output_fn=lambda _: None))
        self.assertEqual(len(prompts), 1)
        from caduti_fonti_report.memoria_cli import main
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", return_value="q"):
            self.assertEqual(main(["review", "claims-wizard", "--handoff", str(handoff),
                                   "--output", str(self.root / "cancelled.json")]), 0)
        self.assertFalse((self.root / "cancelled.json").exists())
        payload = json.loads(original)
        for key in ("review_manifest", "candidate_claims", "source_report", "processed_text"):
            with self.subTest(missing=key):
                damaged = dict(payload)
                del damaged[key]
                handoff.write_text(json.dumps(damaged), encoding="utf-8")
                prompts.clear()
                with self.assertRaises((ValueError, KeyError)):
                    run_candidate_evidence_claim_review_wizard(
                        manifest_json=handoff, handoff_json=handoff, input_fn=cancel)
                self.assertEqual(prompts, [])
                with patch("sys.stdin.isatty", return_value=True), patch("builtins.input") as ask:
                    self.assertEqual(main(["review", "claims-wizard", "--handoff", str(handoff),
                                           "--output", str(self.root / "invalid.json")]), 1)
                    ask.assert_not_called()
                self.assertFalse((self.root / "invalid.json").exists())
        handoff.write_bytes(original)
        for key in ("review_manifest", "candidate_claims", "candidate_claims_manifest",
                    "source_report", "processed_text", "quote_verification"):
            target = Path(payload[key]["path"])
            saved = target.read_bytes()
            target.write_bytes(saved + b" ")
            prompts.clear()
            with self.assertRaises(ValueError):
                run_candidate_evidence_claim_review_wizard(
                    manifest_json=handoff, handoff_json=handoff, input_fn=cancel)
            self.assertEqual(prompts, [])
            target.write_bytes(saved)

    def test_handoff_receipt_and_change_during_review(self) -> None:
        self._register_selected()
        output = self.root / "receipt-handoff"
        self._run(self._prepare_args(output))
        handoff = output / "review-handoff.json"
        answers = iter(["synthetic-reviewer", "a", "", "r", "", "s"])
        receipt = run_candidate_evidence_claim_review_wizard(
            manifest_json=handoff, handoff_json=handoff,
            input_fn=lambda _: next(answers), output_fn=lambda _: None)
        self.assertEqual(receipt["review_handoff"]["path"], str(handoff.resolve()))
        self.assertEqual(receipt["decision_count"], 2)
        answers = iter(["synthetic-reviewer", "a", "", "r", "", "s"])

        def mutate(prompt):
            answer = next(answers)
            if answer == "s":
                handoff.write_bytes(handoff.read_bytes() + b" ")
            return answer

        with self.assertRaises(ValueError):
            run_candidate_evidence_claim_review_wizard(
                manifest_json=handoff, handoff_json=handoff, input_fn=mutate, output_fn=lambda _: None)

    def test_changed_report_and_incomplete_comparison_fail_before_output(self) -> None:
        self._register_selected()
        changed = json.loads(self.report.read_text(encoding="utf-8"))
        changed["profiles"][0]["results"][1]["claims"][0]["value"] = "1901"
        self.report.write_text(json.dumps(changed, ensure_ascii=False), encoding="utf-8")
        output = self.root / "changed-report"
        result = self._run(self._prepare_args(output), success=False)
        self.assertIn("differs from selected online capture", result.stderr)
        self.assertFalse(output.exists())
        incomplete = self.root / "incomplete"
        result = self._run([*self._prepare_args(incomplete), "--comparison-claim-id", "claim:synthetic:2:birth"],
                           success=False)
        self.assertIn("requires claim ID", result.stderr)
        self.assertFalse(incomplete.exists())

    def test_manual_catalog_alias_and_tampered_file_cannot_start_handoff(self) -> None:
        self._run(["documents", "register-online-source", "--database", str(self.database),
                   "--sources-registry", str(self.registry), "--source-id", "partigiani_italia",
                   "--document-id", self.document_id, "--title", "Persona Omonima",
                   "--url", "https://example.org/detail/2", "--access-date", "2026-11-28", "--apply"])
        manual_output = self.root / "manual-alias"
        result = self._run(self._prepare_args(manual_output), success=False)
        self.assertIn("differs from selected online capture", result.stderr)
        self.assertFalse(manual_output.exists())

        # Use a separate temporary catalog for a captured record, then alter its file.
        captured_db = self.root / "captured.sqlite"
        SQLiteEvidenceStore(captured_db).init_schema()
        self.database = captured_db
        self._register_selected()
        file_path = Path(self.acquired[1]["file"])
        file_path.write_bytes(file_path.read_bytes() + b"tampered")
        tampered_output = self.root / "tampered"
        result = self._run(self._prepare_args(tampered_output), success=False)
        self.assertIn("serialization", result.stderr)
        self.assertFalse(tampered_output.exists())

    def test_t91b_quotes_are_diagnostic_and_bounded_to_selected_capture(self) -> None:
        self._register_selected()
        output = self.root / "quotes-handoff"
        self._run([*self._prepare_args(output), "--quote-check"])
        handoff = json.loads((output / "review-handoff.json").read_text(encoding="utf-8"))
        self.assertEqual(handoff["quote_status_counts"], {"exact_match": 1, "not_exact": 1})
        queue = json.loads((output / "review" / "candidate_claim_review_queue.json").read_text(encoding="utf-8"))
        self.assertEqual({item["evidence_quote_status"] for item in queue["items"]},
                         {"exact_match", "not_exact"})
        self.assertFalse(queue["human_review_recorded"])

    def test_t91c_compares_only_a_registered_child_with_reviewed_receipt(self) -> None:
        self._register_selected()
        image_id = self.acquired[1]["related_documents"][0]["source_document_id"]
        answers = iter(["synthetic-transcriber", "Scheda lato", "p", "Testo trascritto sintetico",
                        "synthetic-reviewer", "a", "", "s"])
        transcript_dir = self.root / "transcription"
        run_document_transcription_wizard(
            source_report=self.report, document_ids=[image_id], output_dir=transcript_dir,
            input_fn=lambda _: next(answers), output_fn=lambda _: None,
        )
        receipt = transcript_dir / "transcription-review-receipt.json"
        output = self.root / "comparison-handoff"
        comparison = ["--comparison-claim-id", "claim:synthetic:2:birth",
                      "--transcription-receipt", str(receipt),
                      "--transcription-document-id", image_id]
        self._run([*self._prepare_args(output), *comparison])
        handoff = json.loads((output / "review-handoff.json").read_text(encoding="utf-8"))
        self.assertEqual(handoff["claim_count"], 1)
        self.assertEqual(handoff["transcription_document_id"], image_id)
        self.assertTrue(handoff["transcription_review_attested"])
        from caduti_fonti_report.document_analysis.online_capture_review_handoff import load_review_handoff
        load_review_handoff(output / "review-handoff.json")
        self.assertFalse(handoff["claim_review_recorded"])
        markdown = (output / "review" / "candidate_claim_review_queue.md").read_text(encoding="utf-8")
        self.assertIn("Testo trascritto sintetico", markdown)
        self.assertIn("Nato il 1900.", markdown)
        decisions = iter(["synthetic-claim-reviewer", "e", "Serve altra fonte indipendente.", "s"])
        receipt_preview = run_candidate_evidence_claim_review_wizard(
            manifest_json=output / "review" / "candidate_claim_review_manifest.json",
            input_fn=lambda _: next(decisions), output_fn=lambda _: None,
        )
        self.assertEqual(receipt_preview["decisions"][0]["decision"], "needs_more_evidence")
        self.assertFalse(receipt_preview["canonical_write_allowed"])
        wrong = self.root / "wrong-parent"
        other_image_id = self.acquired[0]["related_documents"][0]["source_document_id"]
        self._run([*self._prepare_args(wrong), *comparison[:-1], other_image_id], success=False)
        self.assertFalse(wrong.exists())
        payload = json.loads(receipt.read_text(encoding="utf-8"))
        payload["review_complete"] = False
        receipt.write_text(json.dumps(payload), encoding="utf-8")
        invalid = self.root / "invalid-receipt"
        self._run([*self._prepare_args(invalid), *comparison], success=False)
        self.assertFalse(invalid.exists())

    def test_t97_independent_comparison_binds_each_receipt_and_rechecks_wizard(self) -> None:
        self._register_selected()
        first_id = "partigiani_italia:detail:1"
        self._run(["documents", "register-online-source", "--database", str(self.database),
                   "--sources-registry", str(self.registry), "--source-report", str(self.report),
                   "--profile-id", self.profile_id, "--document-id", first_id,
                   "--include-related-images", "--apply"])
        inputs = []
        for index, document in enumerate((first_id, self.document_id), start=1):
            output = self.root / f"prepared-{index}"
            self._run(["review", "claims-prepare", "--report-json", str(self.report),
                       "--profile-id", self.profile_id, "--source-document-id", document,
                       "--source-documents-db", str(self.database), "--output-dir", str(output), "--quote-check"])
            handoff = json.loads((output / "review-handoff.json").read_bytes())
            image = self.acquired[index - 1]["related_documents"][0]["source_document_id"]
            answers = iter(["fixture-transcriber", f"Scope {index}", "p", f"Reading {index}",
                            "fixture-reviewer", "a", "", "s"])
            directory = self.root / f"reading-{index}"
            run_document_transcription_wizard(source_report=self.report, document_ids=[image], output_dir=directory,
                                              input_fn=lambda _, answers=answers: next(answers), output_fn=lambda _: None)
            inputs.append({"claims_json": handoff["candidate_claims"]["path"],
                           "quote_verification": handoff["quote_verification"]["path"],
                           "transcription_comparisons": [{"claim_id": f"claim:synthetic:{index}:birth",
                               "transcription_document_id": image,
                               "transcription_receipt": str(directory / "transcription-review-receipt.json")}]})
        request = self.root / "compare.json"
        request.write_text(json.dumps({"profile_ids": [self.profile_id], "inputs": inputs}), encoding="utf-8")
        output = self.root / "comparison"
        args = ["review", "claims-reconcile", "--input", str(request), "--source-documents-db", str(self.database),
                "--output-dir", str(output)]
        self._run(args)
        preview = output / "claim-reconciliation.json"
        payload = json.loads(preview.read_bytes())
        readings = [r for g in payload["groups"] for o in g["observations"]
                    for r in o.get("transcription_comparisons", [])]
        self.assertEqual({r["scope"] for r in readings}, {"Scope 1", "Scope 2"})
        self.assertTrue(all(not r["claim_eligible"] for r in readings))
        review = self.root / "review"
        self._run(["review", "claims-preview", "--claims-json", inputs[0]["claims_json"],
                   "--source-documents-db", str(self.database), "--reconciliation", str(preview),
                   "--output-dir", str(review)])
        messages = []
        answers = iter(["fixture-reviewer", "e", "Need independent source", "s"])
        manifest = review / "candidate_claim_review_manifest.json"
        run_candidate_evidence_claim_review_wizard(
            manifest_json=manifest, input_fn=lambda _: next(answers), output_fn=messages.append)
        self.assertIn("Scope 2", "\n".join(messages))
        bad = json.loads(request.read_bytes())
        bad["inputs"][0]["transcription_comparisons"][0]["transcription_receipt"] = (
            bad["inputs"][1]["transcription_comparisons"][0]["transcription_receipt"])
        bad["inputs"][0]["transcription_comparisons"][0]["transcription_document_id"] = (
            bad["inputs"][1]["transcription_comparisons"][0]["transcription_document_id"])
        request.write_text(json.dumps(bad), encoding="utf-8")
        self._run([*args[:-1], str(self.root / "wrong")], success=False)
        self.assertFalse((self.root / "wrong").exists())
        # An explicit comparison to a separately bound capture is allowed,
        # without asserting parentage or identity of the two sources.
        bad["inputs"][0]["transcription_comparisons"][0]["capture"] = {
            "source_report": str(self.report), "profile_id": self.profile_id,
            "source_document_id": self.document_id}
        request.write_text(json.dumps(bad), encoding="utf-8")
        cross = self.root / "cross"
        reading = bad["inputs"][0]["transcription_comparisons"][0]
        guided = ["review", "claims-reconcile", "--profile-id", self.profile_id,
                  "--source-documents-db", str(self.database), "--output-dir", str(cross)]
        for selected in inputs:
            guided += ["--candidate", selected["claims_json"], selected["quote_verification"]]
        guided += ["--comparison", inputs[0]["claims_json"], reading["claim_id"],
                   reading["transcription_receipt"], reading["transcription_document_id"],
                   str(self.report), self.profile_id, self.document_id]
        self._run(guided)
        cross_payload = json.loads((cross / "claim-reconciliation.json").read_bytes())
        cross_readings = [r for g in cross_payload["groups"] for o in g["observations"]
                          for r in o.get("transcription_comparisons", [])]
        self.assertTrue(all(r["identity_review_status"] == "unreviewed" for r in cross_readings))
        self.assertTrue(any(r["claim_id"] == "claim:synthetic:1:birth"
                            and r["source_document_id"] == self.document_id for r in cross_readings))
        receipt = Path(inputs[1]["transcription_comparisons"][0]["transcription_receipt"])
        receipt.write_bytes(receipt.read_bytes() + b" ")
        prompts = []
        with self.assertRaises(ValueError):
            run_candidate_evidence_claim_review_wizard(manifest_json=manifest,
                input_fn=lambda prompt: prompts.append(prompt), output_fn=lambda _: None)
        self.assertFalse(prompts)


if __name__ == "__main__":
    unittest.main()
