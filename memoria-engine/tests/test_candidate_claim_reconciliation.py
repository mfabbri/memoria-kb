"""Synthetic bibliographic and source-report candidates remain independently bound."""

import copy
import hashlib
import json
import unittest
from dataclasses import asdict
from pathlib import Path

from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore
from tests import test_bibliographic_citation_claims as citations


class ClaimReconciliationTests(unittest.TestCase):
    def setUp(self):
        citation = citations.CitationClaimTests(methodName="test_new_candidate_and_review_preserve_exact_provenance_without_catalog_writes")
        citation.setUp()
        self.addCleanup(citation.doCleanups)
        self.citation = citation
        self.root = citation.root
        self.database = citation.database
        self.bibliographic = citation.prepared()
        self.bib_claims = Path(self.bibliographic["candidate_claims_path"])
        self.subject = citation.request["subject_id"]
        self.other_claims, self.other_quote = self.other_source("13 maggio 1920", "other", self.subject)
        self.request_path = self.root / "reconciliation-input.json"
        self.output = self.root / "reconciliation"
        self.request = {"profile_ids": [self.subject], "inputs": [
            {"claims_json": str(self.bib_claims)},
            {"claims_json": str(self.other_claims), "quote_verification": str(self.other_quote)}]}

    def launch(self, *args, answers=None):
        return self.citation.launch(*args, answers=answers)

    def other_source(self, value, suffix, subject):
        text = f"Mario Rossi nato il {value}."
        document = SourceDocument(document_id="document:fixture:" + suffix, source_id="source:fixture:" + suffix,
                                  title="Registro sintetico " + suffix, url="https://example.invalid/" + suffix,
                                  access_date="2026-12-04", raw_text=text,
                                  content_hash=hashlib.sha256(text.encode()).hexdigest())
        SQLiteEvidenceStore(self.database).insert_source_document("run:fixture", document)
        claim = {"claim_id": "claim:fixture:" + suffix, "subject_id": subject, "field": "birth.date", "value": value,
                 "source_document_id": document.document_id, "source_url": document.url, "quote": text,
                 "extraction_method": "fixture_detail_extraction", "confidence": 0.7, "review_status": "unreviewed"}
        report = {"@type": "SourceResearchReport", "source_selection": {"selected_source_ids": [document.source_id]},
                  "profiles": [{"profile_id": subject, "results": [{"profile_id": subject,
                      "result": {"source_id": document.source_id}, "documents": [asdict(document)], "claims": [claim]}]}]}
        report_path = self.root / (suffix + "-report.json")
        report_path.write_text(json.dumps(report), encoding="utf-8")
        output = self.root / (suffix + "-claims")
        result = self.launch("review", "claims-build", "--report-json", report_path, "--profile-id", subject,
                             "--source-document-id", document.document_id, "--output-dir", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        claims = output / "candidate_evidence_claims.json"
        processed = self.root / (suffix + ".text.json")
        processed.write_text(json.dumps({"@type": "ProcessedDocumentText", "source_document_id": document.document_id,
                                         "source_id": document.source_id, "text": text,
                                         "text_sha256": hashlib.sha256(text.encode()).hexdigest()}), encoding="utf-8")
        quotes = self.root / (suffix + "-quotes")
        result = self.launch("review", "evidence-verify", "--claims-json", claims,
                             "--processed-text", processed, "--output-dir", quotes)
        self.assertEqual(result.returncode, 0, result.stderr)
        return claims, quotes / "quote-verification.json"

    def test_existing_previews_work_separately_and_merging_breaks_citation_binding(self):
        for index, claims in enumerate((self.bib_claims, self.other_claims)):
            result = self.launch("review", "claims-preview", "--claims-json", claims,
                                 "--source-documents-db", self.database, "--output-dir", self.root / f"preview-{index}")
            self.assertEqual(result.returncode, 0, result.stderr)
        merged = copy.deepcopy(json.loads(self.bib_claims.read_bytes()))
        merged["candidate_evidence_claims"].extend(json.loads(self.other_claims.read_bytes())["candidate_evidence_claims"])
        merged_path = self.root / "merged.json"
        merged_path.write_text(json.dumps(merged), encoding="utf-8")
        result = self.launch("review", "claims-preview", "--claims-json", merged_path,
                             "--source-documents-db", self.database, "--output-dir", self.root / "merged-preview")
        self.assertEqual(result.returncode, 1)
        self.assertIn("differ from their verified proposal", result.stderr)
        self.assertFalse((self.root / "merged-preview").exists())

    def reconcile(self, request=None):
        self.request_path.write_text(json.dumps(self.request if request is None else request), encoding="utf-8")
        return self.launch("review", "claims-reconcile", "--input", self.request_path,
                           "--source-documents-db", self.database, "--output-dir", self.output)

    def prepared(self):
        result = self.reconcile()
        self.assertEqual(result.returncode, 0, result.stderr)
        path = Path(json.loads(result.stdout)["reconciliation_path"])
        return path, json.loads(path.read_bytes())

    def preview(self, reconciliation, *, output=None):
        directory = output or self.root / "review-with-comparison"
        result = self.launch("review", "claims-preview", "--claims-json", self.bib_claims,
                             "--source-documents-db", self.database, "--reconciliation", reconciliation,
                             "--output-dir", directory)
        return result, directory / "candidate_claim_review_manifest.json"

    def test_different_values_preserve_both_proofs_without_catalog_writes(self):
        before = self.database.read_bytes()
        _path, payload = self.prepared()
        self.assertEqual(payload["claim_count"], 2)
        group = payload["groups"][0]
        self.assertEqual(group["status"], "different_values")
        self.assertEqual(group["profile_id"], self.subject)
        self.assertEqual(group["values"], ["12 maggio 1920", "13 maggio 1920"])
        self.assertEqual(group["source_document_count"], 2)
        self.assertEqual(group["source_independence"], "unassessed")
        items = [row["item"] for row in group["observations"]]
        self.assertEqual(len([item for item in items if "bibliographic_citation" in item]), 1)
        other = next(item for item in items if item["claim_id"] == "claim:fixture:other")
        self.assertEqual(other["evidence_quote_status"], "exact_match")
        self.assertEqual(other["source_claim"]["provenance"]["source_report"], payload["inputs"][1]["source_report"])
        self.assertFalse(payload["claim_promotion_allowed"])
        self.assertEqual(before, self.database.read_bytes())

    def test_same_value_keeps_source_independence_unassessed(self):
        claims, quote = self.other_source("12 maggio 1920", "agreement", self.subject)
        request = {"profile_ids": [self.subject], "inputs": [
            {"claims_json": str(self.bib_claims)}, {"claims_json": str(claims), "quote_verification": str(quote)}]}
        result = self.reconcile(request)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads((self.output / "claim-reconciliation.json").read_bytes())
        group = payload["groups"][0]
        self.assertEqual(group["status"], "same_value")
        self.assertEqual(group["source_independence"], "unassessed")
        self.assertNotIn("confidence", group)

    def test_omonimi_with_distinct_ids_are_never_combined(self):
        second = "person:fixture:mario-2"
        claims, quote = self.other_source("14 maggio 1920", "omonimo", second)
        request = copy.deepcopy(self.request)
        request["profile_ids"].append(second)
        request["inputs"].append({"claims_json": str(claims), "quote_verification": str(quote)})
        result = self.reconcile(request)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads((self.output / "claim-reconciliation.json").read_bytes())
        self.assertEqual(len(payload["groups"]), 2)
        groups = {row["profile_id"]: row for row in payload["groups"]}
        self.assertEqual(groups[self.subject]["values"], ["12 maggio 1920", "13 maggio 1920"])
        self.assertEqual(groups[second]["values"], ["14 maggio 1920"])
        self.assertTrue(all(row["identity_review_status"] == "unreviewed" for row in groups.values()))

    def test_identical_claim_copy_is_not_counted_as_an_additional_observation(self):
        cloned = self.root / "bibliographic-copy.json"
        cloned.write_bytes(self.bib_claims.read_bytes())
        request = copy.deepcopy(self.request)
        request["inputs"].append({"claims_json": str(cloned)})
        result = self.reconcile(request)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads((self.output / "claim-reconciliation.json").read_bytes())
        self.assertEqual(payload["claim_count"], 2)
        observation = next(row for row in payload["groups"][0]["observations"]
                           if row["item"]["claim_id"] == self.bibliographic["claim_id"])
        self.assertEqual(len(observation["input_references"]), 2)

    def test_conflicting_duplicate_claim_ids_are_rejected(self):
        payload = json.loads(self.other_claims.read_bytes())
        claim = payload["candidate_evidence_claims"][0]
        claim["@id"] = claim["claim_id"] = self.bibliographic["claim_id"]
        self.other_claims.write_text(json.dumps(payload), encoding="utf-8")
        request = copy.deepcopy(self.request)
        del request["inputs"][1]["quote_verification"]
        result = self.reconcile(request)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Conflicting duplicate claim ID", result.stderr)
        self.assertFalse(self.output.exists())

    def test_comparison_is_visible_in_existing_review_and_fixture_feedback(self):
        path, _payload = self.prepared()
        result, manifest_path = self.preview(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads(manifest_path.read_bytes())
        self.assertEqual(manifest["schema_version"], "1.5")
        messages = []
        answers = iter(["fixture-reviewer", "e", "Fixture requires a third independent birth record", "s"])
        before = self.database.read_bytes()
        receipt = run_candidate_evidence_claim_review_wizard(
            manifest_json=manifest_path, input_fn=lambda _: next(answers), output_fn=messages.append)
        self.assertIn("claim:fixture:other", "\n".join(messages))
        self.assertIn("13 maggio 1920", "\n".join(messages))
        comparison = receipt["decisions"][0]["candidate_reconciliation"]
        self.assertEqual(comparison["status"], "different_values")
        self.assertEqual(len(comparison["observations"]), 2)
        receipt_path = self.root / "fixture-review.json"
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        original_receipt = receipt_path.read_bytes()
        inventory = self.root / "inventory"
        result = self.launch("review", "memory-inventory", "--receipt", receipt_path,
                             "--output-dir", inventory)
        self.assertEqual(result.returncode, 0, result.stderr)
        view = self.root / "view"
        result = self.launch("review", "memory-view", "--inventory-json",
                             inventory / "research-memory-inventory.json", "--output-dir", view)
        self.assertEqual(result.returncode, 0, result.stderr)
        memory = json.loads((view / "research-memory-view.json").read_bytes())
        self.assertEqual(memory["claim_decisions"][0]["candidate_reconciliation"], comparison)
        self.assertEqual(memory["conflicts"], [])
        self.assertEqual(len(memory["claim_decisions"]), 1)
        self.assertFalse(memory["canonical_write_allowed"])
        self.assertFalse(memory["claim_promotion_allowed"])
        actions = self.root / "actions.json"
        actions_md = self.root / "actions.md"
        result = self.launch("feedback", "actions", "--claim-review-receipt", receipt_path,
                             "--claim-id", self.bibliographic["claim_id"], "--suggested-source", "storia_memoria_bo",
                             "--output-json", actions, "--output-md", actions_md)
        self.assertEqual(result.returncode, 0, result.stderr)
        action = json.loads(actions.read_bytes())["documents"][0]["actions"][0]
        self.assertEqual(action["claim_review"]["decision"]["candidate_reconciliation"], comparison)
        self.assertFalse(action["execution_allowed"])
        for path in (view / "research-memory-view.md", actions_md):
            with self.subTest(path=path.name):
                rendered = path.read_text(encoding="utf-8")
                for expected in (
                    "12 maggio 1920", "13 maggio 1920", "different_values", "unassessed", "unreviewed",
                    "person:fixture:mario-1", "claim:fixture:other", "document:fixture:other", "source:fixture:other",
                    "fixture_detail_extraction", "Confidence: `0.7`", "Mario Rossi nato il 13 maggio 1920.",
                    "pdf_page_character_offset", comparison["preview"]["sha256"],
                ):
                    self.assertIn(expected, rendered)
        original_outputs = (actions.read_bytes(), actions_md.read_bytes())
        result = self.launch("feedback", "actions", "--claim-review-receipt", receipt_path,
                             "--claim-id", self.bibliographic["claim_id"], "--suggested-source", "storia_memoria_bo",
                             "--output-json", actions, "--output-md", actions_md)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(original_outputs, (actions.read_bytes(), actions_md.read_bytes()))
        self.assertEqual(original_receipt, receipt_path.read_bytes())
        self.assertEqual(before, self.database.read_bytes())

    def test_quote_diagnostics_and_claim_selection_work_with_manifest_v15(self):
        path, _payload = self.prepared()
        output = self.root / "other-review"
        result = self.launch("review", "claims-preview", "--claims-json", self.other_claims,
                             "--quote-verification", self.other_quote, "--claim-id", "claim:fixture:other",
                             "--source-documents-db", self.database, "--reconciliation", path, "--output-dir", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        messages = []
        answers = iter(["fixture-reviewer", "q"])
        self.assertIsNone(run_candidate_evidence_claim_review_wizard(
            manifest_json=output / "candidate_claim_review_manifest.json",
            input_fn=lambda _: next(answers), output_fn=messages.append))
        self.assertIn("Locator bibliografico", "\n".join(messages))
        self.assertIn("exact_match", "\n".join(messages))

    def test_changed_peer_inputs_block_preview(self):
        path, _payload = self.prepared()
        for source in (self.other_claims, self.root / "other-report.json", self.root / "other.text.json"):
            with self.subTest(source=source.name):
                raw = source.read_bytes()
                source.write_bytes(raw + b" ")
                result, manifest = self.preview(path)
                self.assertEqual(result.returncode, 1)
                self.assertFalse(manifest.exists())
                source.write_bytes(raw)

    def test_peer_change_at_confirmation_prevents_fixture_decision(self):
        path, _payload = self.prepared()
        result, manifest = self.preview(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        answers = iter(["fixture-reviewer", "e", "Need independent evidence", "s"])

        def ask(prompt):
            answer = next(answers)
            if "Confermare" in prompt:
                report = self.root / "other-report.json"
                report.write_bytes(report.read_bytes() + b" ")
            return answer

        with self.assertRaises(ValueError):
            run_candidate_evidence_claim_review_wizard(manifest_json=manifest, input_fn=ask, output_fn=lambda _: None)

    def test_retry_and_removal_of_working_request_preserve_reopenability(self):
        path, _payload = self.prepared()
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        self.assertEqual(self.reconcile().returncode, 0)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.output.iterdir()})
        self.request_path.unlink()
        result, _manifest = self.preview(path)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_profile_selection_and_input_paths_must_be_explicit(self):
        for change in ({"profile_ids": ["person:fixture:missing"]}, {"profile_ids": [self.subject, self.subject]},
                       {"inputs": [self.request["inputs"][0], self.request["inputs"][0]]}):
            with self.subTest(change=change):
                result = self.reconcile({**self.request, **change})
                self.assertEqual(result.returncode, 1)
                self.assertFalse(self.output.exists())

    def test_source_and_subject_mismatches_are_rejected(self):
        original = self.other_claims.read_bytes()
        for change in ({"source_id": "source:unrelated"}, {"subject_id": "person:fixture:other"}):
            with self.subTest(change=change):
                payload = json.loads(original)
                payload["candidate_evidence_claims"][0].update(change)
                self.other_claims.write_text(json.dumps(payload), encoding="utf-8")
                request = copy.deepcopy(self.request)
                del request["inputs"][1]["quote_verification"]
                result = self.reconcile(request)
                self.assertEqual(result.returncode, 1)
                self.assertFalse(self.output.exists())
        self.other_claims.write_bytes(original)
