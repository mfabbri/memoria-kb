from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tests import test_claim_document_comparison as comparison_tests
from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.document_analysis.claim_review_feedback import build_claim_review_feedback_actions
from caduti_fonti_report.document_analysis.feedback_search_plan import build_feedback_search_plan
from caduti_fonti_report.document_analysis.research_feedback_triage import build_research_feedback_actions_review_table
from tests.test_candidate_evidence_claim_review import claim, prepare_preview
from tests.test_feedback_search_plan import write_actions_json, write_profile_index

ROOT = Path(__file__).resolve().parents[1]


class ClaimReviewFeedbackTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / ".tmp-tests"
        scratch.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="claim-feedback-", dir=scratch)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.index = write_profile_index(self.root)
        self.profile_id = json.loads(self.index.read_bytes())["profiles"][0]["@id"]
        claims = [claim(**{"@id": key, "profile_id": self.profile_id})
                  for key in ("claim:needs-a", "claim:rejected", "claim:needs-b")]
        self.claims, manifest = prepare_preview(self.root, claims)
        answers = iter(["fixture-reviewer", "e", "Precisare la fonte del campo A", "r", "", "e",
                        "Verificare il campo B", "s"])
        receipt = run_candidate_evidence_claim_review_wizard(
            manifest_json=manifest, input_fn=lambda _: next(answers), output_fn=lambda _: None,
        )
        self.receipt = self.root / "receipt.json"
        self.receipt.write_text(json.dumps(receipt), encoding="utf-8")
        self.actions = self.root / "actions.json"
        self.actions_md = self.root / "actions.md"
        self.plan = self.root / "plan.json"
        self.plan_md = self.root / "plan.md"
        self.registry = ROOT / "ricerche" / "camalanca_fonti.yaml"
        self.kwargs = dict(receipt_path=self.receipt, claim_ids=["claim:needs-a"],
                           suggested_sources=["storia_memoria_bo"], output_json=self.actions, output_md=self.actions_md)
        self.plan_kwargs = dict(actions_json=self.actions, profiles_index=self.index, sources_yaml=self.registry,
                                output_json=self.plan, output_md=self.plan_md)
        self.launcher = Path(sys.executable).parent / ("memoria.exe" if os.name == "nt" else "memoria")

    def run_cli(self, *arguments):
        return subprocess.run([str(self.launcher), *arguments], capture_output=True, text=True,
                              encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=30)

    def test_launcher_actions_and_existing_plan_reopen_without_duplicates(self):
        inputs = [self.receipt, self.claims, self.index, self.registry]
        before = {path: path.read_bytes() for path in inputs}
        actions_command = ["feedback", "actions", "--claim-review-receipt", str(self.receipt),
                           "--claim-id", "claim:needs-a", "--claim-id", "claim:needs-a",
                           "--suggested-source", "storia_memoria_bo", "--output-json", str(self.actions),
                           "--output-md", str(self.actions_md)]
        plan_command = ["feedback", "plan", "--actions-json", str(self.actions), "--profiles-index", str(self.index),
                        "--sources-yaml", str(self.registry), "--output-json", str(self.plan),
                        "--output-md", str(self.plan_md)]
        for command in (actions_command, plan_command):
            result = self.run_cli(*command)
            self.assertEqual(result.returncode, 0, result.stderr)
        outputs = {path: path.read_bytes() for path in (self.actions, self.actions_md, self.plan, self.plan_md)}
        for command in (actions_command, plan_command):
            result = self.run_cli(*command)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(outputs, {path: path.read_bytes() for path in outputs})
        self.assertEqual(before, {path: path.read_bytes() for path in inputs})
        actions, plans = json.loads(self.actions.read_bytes()), json.loads(self.plan.read_bytes())
        self.assertEqual(actions["action_count"], 1)
        self.assertEqual(plans["plan_count"], 1)
        action, plan = actions["documents"][0]["actions"][0], plans["plans"][0]
        self.assertEqual(plan["action_id"], action["action_id"])
        self.assertEqual(plan["profile_id"], self.profile_id)
        self.assertEqual(plan["claim_review"], action["claim_review"])
        self.assertEqual(plan["research_gap"]["note"], "Precisare la fonte del campo A")
        self.assertEqual(plan["status"], "ready_for_review")
        self.assertGreater(plan["source_plans"][0]["planned_attempt_count"], 0)
        for payload in (actions, plans, plan):
            self.assertFalse(payload["execution_allowed"])
            self.assertFalse(payload["profile_write_allowed"])
        self.assertFalse(plans["online_search_started"])
        self.assertIn("Precisare la fonte del campo A", self.plan_md.read_text(encoding="utf-8"))
        table = build_research_feedback_actions_review_table(actions_json=self.actions)
        self.assertIn("Precisare la fonte del campo A", table["rows"][0]["indizi"])
        self.assertIn(self.profile_id, table["rows"][0]["indizi"])

    def test_comparison_receipt_keeps_both_documents_in_feedback_and_plan(self):
        comparison = comparison_tests.ClaimDocumentComparisonTests()
        comparison.setUp()
        self.addCleanup(comparison.doCleanups)
        comparison_tests.build_candidate_evidence_claim_review(**comparison.kwargs)
        receipt = comparison.wizard(["fixture", "e", "Confrontare con altra attestazione", "s"])
        comparison.receipt = comparison.root / "claim-receipt.json"
        comparison.receipt.write_text(json.dumps(receipt), encoding="utf-8")
        actions = build_claim_review_feedback_actions(**(self.kwargs | {
            "receipt_path": comparison.receipt, "claim_ids": ["claim:synthetic"],
        }))
        plan = build_feedback_search_plan(**self.plan_kwargs)
        context = actions["documents"][0]["actions"][0]["claim_review"]["decision"]["document_comparison"]
        self.assertEqual(context["source_document_id"], comparison.fixture.ids[0])
        self.assertEqual(plan["plans"][0]["claim_review"]["decision"]["document_comparison"], context)
        self.assertFalse(context["claim_eligible"])

    def test_stable_ids_across_selection_order_and_different_outputs(self):
        first = build_claim_review_feedback_actions(**self.kwargs)
        second = build_claim_review_feedback_actions(**(self.kwargs | {
            "claim_ids": ["claim:needs-b", "claim:needs-a", "claim:needs-b"],
            "suggested_sources": ["partigiani_italia", "storia_memoria_bo", "storia_memoria_bo"],
            "output_json": self.root / "two-actions.json", "output_md": None,
        }))
        first_id = first["documents"][0]["actions"][0]["action_id"]
        ids = [row["action_id"] for row in second["documents"][0]["actions"]]
        self.assertEqual(len(set(ids)), 2)
        self.assertIn(first_id, ids)

    def test_launcher_plans_selected_source_with_modular_registry_and_manual_entries(self):
        build_claim_review_feedback_actions(**(self.kwargs | {"suggested_sources": ["partigiani_italia"]}))
        registry = ROOT.parent / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
        result = self.run_cli(
            "feedback", "plan", "--actions-json", str(self.actions), "--profiles-index", str(self.index),
            "--sources-yaml", str(registry), "--output-json", str(self.plan),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(self.plan.read_bytes())
        self.assertEqual(plan["skipped_count"], 0)
        self.assertEqual(plan["plans"][0]["status"], "ready_for_review")
        self.assertGreater(plan["plans"][0]["source_plans"][0]["planned_attempt_count"], 0)

    def test_selection_and_note_are_required(self):
        for variant in ({"claim_ids": []}, {"claim_ids": ["missing"]},
                        {"claim_ids": ["claim:rejected"]}, {"suggested_sources": []}):
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                build_claim_review_feedback_actions(**(self.kwargs | variant))
            self.assertFalse(self.actions.exists())
        receipt = json.loads(self.receipt.read_bytes())
        receipt["decisions"][0]["note"] = " "
        serialized = (json.dumps({"decisions": receipt["decisions"]}, sort_keys=True, indent=2) + "\n").encode()
        receipt["decisions_source"]["sha256"] = hashlib.sha256(serialized).hexdigest()
        self.receipt.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaises(ValueError):
            build_claim_review_feedback_actions(**self.kwargs)

    def test_tampered_receipt_or_original_claim_fails_before_action_and_plan_outputs(self):
        build_claim_review_feedback_actions(**self.kwargs)
        for path in (self.receipt, self.claims):
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            with self.subTest(path=path), self.assertRaises(ValueError):
                build_feedback_search_plan(**self.plan_kwargs)
            self.assertFalse(self.plan.exists())
            path.write_bytes(original)

    def test_action_changes_and_removed_root_marker_are_rejected(self):
        original = build_claim_review_feedback_actions(**self.kwargs)
        for mutation in ("note", "source", "duplicate", "root-marker"):
            payload = copy.deepcopy(original)
            action = payload["documents"][0]["actions"][0]
            if mutation == "note":
                action["research_gap"]["note"] = "invented"
            elif mutation == "source":
                action["suggested_sources"] = ["other"]
            elif mutation == "duplicate":
                payload["documents"][0]["actions"].append(copy.deepcopy(action))
            else:
                del payload["generation_method"], payload["claim_review_receipt"]
            self.actions.write_text(json.dumps(payload), encoding="utf-8")
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                build_feedback_search_plan(**self.plan_kwargs)
            self.assertFalse(self.plan.exists())

    def test_conflicting_outputs_are_preserved_before_publication(self):
        self.actions_md.write_text("existing", encoding="utf-8")
        with self.assertRaises(ValueError):
            build_claim_review_feedback_actions(**self.kwargs)
        self.assertFalse(self.actions.exists())
        self.assertEqual(self.actions_md.read_text(), "existing")

    def test_partial_publication_recovers_and_plan_refuses_different_inputs(self):
        build_claim_review_feedback_actions(**self.kwargs)
        expected = self.actions_md.read_bytes()
        self.actions_md.unlink()
        build_claim_review_feedback_actions(**self.kwargs)
        self.assertEqual(self.actions_md.read_bytes(), expected)
        first = build_feedback_search_plan(**self.plan_kwargs)
        self.plan_md.unlink()
        self.assertEqual(build_feedback_search_plan(**self.plan_kwargs), first)
        snapshot = self.plan.read_bytes()
        alternate = self.root / "other-registry.yaml"
        alternate.write_text("sources: []\nenabled_sources: []\n")
        with self.assertRaises(ValueError):
            build_feedback_search_plan(**(self.plan_kwargs | {"sources_yaml": alternate}))
        self.assertEqual(self.plan.read_bytes(), snapshot)

    def test_concurrent_action_retries_publish_one_request(self):
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: build_claim_review_feedback_actions(**self.kwargs), range(2)))
        self.assertEqual(results[0], results[1])
        self.assertEqual(json.loads(self.actions.read_bytes())["action_count"], 1)
        with ThreadPoolExecutor(max_workers=2) as executor:
            plans = list(executor.map(lambda _: build_feedback_search_plan(**self.plan_kwargs), range(2)))
        self.assertEqual(plans[0], plans[1])
        self.assertEqual(json.loads(self.plan.read_bytes())["plan_count"], 1)

    def test_legacy_identical_action_ids_produce_one_plan_and_conflicts_fail(self):
        self.actions = write_actions_json(self.root, person_id=self.profile_id)
        self.plan_kwargs["actions_json"] = self.actions
        payload = json.loads(self.actions.read_bytes())
        action = payload["documents"][0]["actions"][0]
        payload["documents"][0]["actions"].append(copy.deepcopy(action))
        self.actions.write_text(json.dumps(payload), encoding="utf-8")
        self.assertEqual(build_feedback_search_plan(**self.plan_kwargs)["plan_count"], 1)
        payload["documents"][0]["actions"][1]["value"] = "different"
        self.actions.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaises(ValueError):
            build_feedback_search_plan(**self.plan_kwargs)

    def test_launcher_rejects_mixed_inputs_and_missing_selection(self):
        for args in (["--mentions-dir", str(self.root), "--claim-review-receipt", str(self.receipt)],
                     ["--claim-review-receipt", str(self.receipt), "--suggested-source", "storia_memoria_bo"]):
            result = self.run_cli("feedback", "actions", *args, "--output-json", str(self.actions))
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(self.actions.exists())


if __name__ == "__main__":
    unittest.main()
