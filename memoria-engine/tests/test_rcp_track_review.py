"""A track waiting for a document review reopens only on a human review recorded after the wait began."""
import io
import json
import os
import sqlite3
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import test_research_import as fixtures
from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis.research_integration import build_context_page
from caduti_fonti_report.document_analysis.research_track_review import review_track
from caduti_fonti_report.memoria_cli import build_parser
from caduti_fonti_report.memoria_cli_research_group import _complete_context, _validated_track_assessments

BEFORE_THE_REVIEWS = "2000-01-01T00:00:00+00:00"
AFTER_THE_REVIEWS = "2999-01-01T00:00:00+00:00"


class TrackReviewTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ResearchImportTests("test_preview_apply_repeat_and_retrieval")
        self.fixture.setUp()  # two documents, one claim each, both reviewed with the wizard
        self.addCleanup(self.fixture.doCleanups)
        self.root, self.store = self.fixture.root, self.fixture.db
        self.documents = [json.loads(path.read_text(encoding="utf-8"))["source_document"]["document_id"]
                          for path in self.fixture.previews]
        self.ledger = self.root / "research.sqlite"
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref=str(self.root), binding={"kind": "fixture"})
        research_state.create_mandate(
            self.ledger, mandate_id="m1", workspace_id=workspace["workspace_id"], objective_ref="fixture",
            consent_ref="fixture-consent", scope={"allowed_runners": [], "allowed_sources": []},
            budget_limit=0, actor="test")
        research_state.create_campaign(self.ledger, campaign_id="c1", mandate_id="m1", parent_campaign_id=None,
                                       config={"max_requests": 0}, max_attempts=1)
        research_state.create_track(self.ledger, track_id="t1", campaign_id="c1", question="Gap",
                                    scope={}, gaps=["gap"], priority=1)

    def wait_on(self, *results, at=BEFORE_THE_REVIEWS):
        outcomes = [{"track_id": "t1", "action_id": f"a{n}", "runner": "local-evidence-document",
                     "status": "SUCCEEDED", "result": result} for n, result in enumerate(results)]
        state = research_state.resume_campaign(self.ledger, "c1")
        version = state["checkpoint"]["version"] if state["checkpoint"] else 0
        with patch.object(research_state, "_timestamp", return_value=at):
            research_state.append_checkpoint(self.ledger, "c1", {"outcomes": outcomes}, expected_version=version)
        research_state.set_track_status(self.ledger, "t1", status="awaiting_review")

    def read_of(self, number):
        return {"source_document_id": self.documents[number], "source_document_review_status": "unreviewed"}

    def import_reviews(self):
        self.fixture.run_import(apply=True)

    def state(self):
        with closing(sqlite3.connect(self.ledger)) as db:
            return (db.execute("SELECT status FROM rcp_tracks").fetchone()[0],
                    db.execute("SELECT COUNT(*) FROM rcp_checkpoints").fetchone()[0])

    def refused(self, reason):
        before, store = self.state(), self.store.read_bytes()
        result = review_track(self.ledger, self.store, "c1", "t1", apply=True)
        self.assertEqual((result["status"], result["blockers"]), ("BLOCKED", [reason]), result)
        self.assertEqual((self.state(), self.store.read_bytes()), (before, store))
        return result

    def test_later_review_reopens_the_track_and_stop_can_resolve_it(self):
        # The second fixture decision asks for more evidence: a review all the same, nothing is promoted.
        self.wait_on(self.read_of(0), self.read_of(1))
        self.import_reviews()
        preview = review_track(self.ledger, self.store, "c1", "t1")
        self.assertEqual(preview["status"], "PREVIEW")
        self.assertEqual(self.state(), ("awaiting_review", 1))
        applied = review_track(self.ledger, self.store, "c1", "t1", apply=True)
        self.assertEqual((applied["status"], applied["claim_promotion"]), ("REOPENED", False))
        self.assertEqual(self.state(), ("open", 2))
        saved = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]["payload"]
        self.assertEqual(sorted(item["decision"] for item in saved["decisions"]),
                         ["accept_candidate", "needs_more_evidence"])
        self.assertEqual(research_state.audit(self.ledger, "m1")["status"], "GO")
        assessment = [{"track_id": "t1", "disposition": "resolved", "rationale": "Documents reviewed.",
                       "resource_refs": ["source-document:" + self.documents[0]], "evidence_refs": []}]
        self.assertIsNotNone(_validated_track_assessments(_complete_context(self.ledger, "c1"), assessment))
        again = review_track(self.ledger, self.store, "c1", "t1", apply=True)
        self.assertEqual(again["blockers"], ["track_not_awaiting_review"])
        self.assertEqual(self.state(), ("open", 2))

    def test_review_given_before_the_wait_does_not_count(self):
        self.import_reviews()
        self.wait_on(self.read_of(0), at=AFTER_THE_REVIEWS)
        result = self.refused("claim_review_missing")
        self.assertEqual(result["documents"][0]["claims_without_new_review"], ["claim:fixture:0"])

    def test_every_document_needs_claims_and_a_review(self):
        self.wait_on(self.read_of(0))
        self.refused("document_without_claims")  # reviewed with the wizard but never imported
        self.import_reviews()
        self.wait_on(self.read_of(0), {"source_document_id": "unknown", "source_document_review_status": "pending"})
        self.refused("document_without_claims")

    def test_decision_without_a_receipt_of_a_human_review_does_not_count(self):
        self.wait_on(self.read_of(0))
        self.import_reviews()
        with closing(sqlite3.connect(self.store)) as db, db:
            db.execute("DELETE FROM evidence_records WHERE record_kind='candidate_claim_review_receipt'")
        self.refused("claim_review_missing")

    def test_wait_without_a_document_cannot_be_reopened(self):
        self.import_reviews()
        research_state.set_track_status(self.ledger, "t1", status="awaiting_review")
        self.refused("no_reviewable_object")

    def test_interrupted_cycle_does_not_hide_a_second_document(self):
        self.wait_on(self.read_of(0))
        self.import_reviews()
        research_state.set_track_status(self.ledger, "t1", status="open")
        action = research_state.create_action(
            self.ledger, track_id="t1", capability="local-evidence-document", runner="local-evidence-document",
            payload={"source_document_id": "unreviewed-b"}, reason="Read")
        research_state.set_track_status(self.ledger, "t1", status="awaiting_review")
        # Interrupted before any checkpoint: the action alone says a second document is involved.
        self.refused("document_without_claims")
        # Interrupted before the final checkpoint: only the per-action one records the reading.
        version = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]["version"]
        research_state.append_checkpoint(self.ledger, "c1", {
            "increment_kind": "offline_action", "action_id": action["action_id"], "attempt_status": "SUCCEEDED",
            "result": {"source_document_id": "unreviewed-b", "source_document_review_status": "unreviewed"},
        }, expected_version=version)
        result = self.refused("document_without_claims")
        self.assertIn("unreviewed-b", [item["source_document_id"] for item in result["documents"]])

    def test_command_refuses_an_unbound_workspace(self):
        args = build_parser().parse_args(["research", "track-review", "--database", str(self.ledger),
                                          "--campaign-id", "c1", "--track-id", "t1", "--apply"])
        output = io.StringIO()
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False), redirect_stdout(output):
            self.assertEqual(args.handler(args), 2)
        self.assertEqual(json.loads(output.getvalue())["blockers"], ["workspace_database_binding_invalid"])


if __name__ == "__main__":
    unittest.main()
