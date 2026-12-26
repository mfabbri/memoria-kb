import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis.research_orchestrator import (
    dispatch_ready_action,
    feedback_plan_candidates,
    run_campaign_cycle,
)


class ResearchOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ledger = self.root / "research.sqlite"
        self.registry = self.root / "sources.yaml"
        self.registry.write_text(
            "sources:\n  - id: open_library\n    bibliographic_capabilities:\n      search: true\n"
            "      endpoint: https://openlibrary.org/search.json\n", encoding="utf-8",
        )
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="fixture-workspace",
            binding={"kind": "fixture", "ref": "ledger"},
        )
        self.workspace_id = workspace["workspace_id"]

    def campaign(self, *, budget, scope=None):
        research_state.create_mandate(
            self.ledger, mandate_id="m1", workspace_id=self.workspace_id,
            objective_ref="T175 fixture", consent_ref="fixture-consent",
            scope=scope or {"allowed_runners": ["campaign-run", "local-deduplicate"],
                            "allowed_sources": ["open_library"]},
            budget_limit=budget, actor="test",
        )
        research_state.create_campaign(
            self.ledger, campaign_id="c1", mandate_id="m1", parent_campaign_id=None,
            config={"max_requests": budget}, max_attempts=budget,
        )

    def track(self, track_id):
        research_state.create_track(
            self.ledger, track_id=track_id, campaign_id="c1", question="fixture",
            scope={}, gaps=[],
        )

    def test_budget_and_review_block_only_their_actions_while_offline_continues(self):
        self.campaign(budget=1)
        for track in ("remote", "unknown", "review", "offline"):
            self.track(track)
        proposals = [
            {"track_id": "remote", "capability": "search", "runner": "campaign-run",
             "payload": {"source_id": "open_library", "query": "fixture", "max_requests": 2},
             "reason": "bounded fixture search"},
            {"track_id": "unknown", "capability": "search", "runner": "not-installed",
             "payload": {"source_id": "open_library", "query": "fixture", "max_requests": 1},
             "reason": "unknown capability"},
            {"track_id": "review", "capability": "search", "runner": "campaign-run",
             "payload": {"source_id": "open_library", "query": "fixture", "max_requests": 1},
             "review_status": "pending", "reason": "feedback plan requires review"},
            {"track_id": "offline", "capability": "local-deduplicate", "runner": "local-deduplicate",
             "payload": {"items": [{"id": 1}, {"id": 1}, {"id": 2}]}, "reason": "deterministic local dedup"},
        ]
        result = run_campaign_cycle(self.ledger, "c1", proposals, source_registry=self.registry,
                                    runtime_verified=True, apply=True)
        states = {item["track_id"]: item["status"] for item in result["outcomes"]}
        self.assertEqual(states, {"remote": "BUDGET_EXHAUSTED", "unknown": "BLOCKED",
                                  "review": "AWAITING_REVIEW", "offline": "SUCCEEDED"})
        offline = next(item for item in result["outcomes"] if item["track_id"] == "offline")
        self.assertEqual(offline["items"], [{"id": 1}, {"id": 2}])
        self.assertFalse(result["dispatch_allowed"])
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 0)
        replay = run_campaign_cycle(self.ledger, "c1", proposals, source_registry=self.registry,
                                    runtime_verified=True, apply=True)
        self.assertEqual(replay["status"], "REPLAYED")
        self.assertTrue(replay["idempotent"])

    def test_dispatch_requires_all_gates_and_never_replays_reserved_action(self):
        self.campaign(budget=3)
        self.track("remote")
        proposal = {"track_id": "remote", "capability": "search", "runner": "campaign-run",
                    "payload": {"source_id": "open_library", "query": "fixture", "max_requests": 1},
                    "reason": "fixture dispatch", "attempt_id": "fixture-attempt"}
        calls = []

        def executor(payload):
            calls.append(payload)
            return {"status": "completed", "records": []}

        blocked = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=False,
            resource_policy_verified=True, executor=executor,
        )
        self.assertEqual(blocked["blockers"], ["runtime_not_verified"])
        self.assertEqual(calls, [])
        review_blocked = dispatch_ready_action(
            self.ledger, "c1", proposal | {"review_status": "pending"}, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            resource_policy_verified=True, executor=executor,
        )
        self.assertEqual(review_blocked["blockers"], ["review_pending"])
        self.assertEqual(calls, [])
        completed = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            resource_policy_verified=True, executor=executor,
        )
        self.assertEqual(completed["status"], "SUCCEEDED")
        self.assertFalse(completed["claim_promotion"])
        replay = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            resource_policy_verified=True, executor=executor,
        )
        self.assertEqual(replay["blockers"], ["action_not_dispatchable"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 1)

    def test_preview_does_not_write_actions_or_checkpoints(self):
        self.campaign(budget=2)
        self.track("offline")
        result = run_campaign_cycle(
            self.ledger, "c1", [{"track_id": "offline", "capability": "local-deduplicate",
                                "runner": "local-deduplicate", "payload": {"items": [1, 1, 2]},
                                "reason": "preview"}],
            source_registry=self.registry,
        )
        self.assertEqual(result["outcomes"][0]["status"], "PREVIEW")
        self.assertFalse(result["persisted"])
        resumed = research_state.resume_campaign(self.ledger, "c1")
        self.assertIsNone(resumed["checkpoint"])
        self.assertEqual(resumed["status"], "CREATED")

    def test_feedback_preview_remains_pending_human_review(self):
        plan = {"@type": "FeedbackSearchPlanSet", "actions_sha256": "plan-digest", "plans": [
            {"action_id": "feedback-a", "source_plans": [{"source_id": "open_library", "status": "planned",
              "planned_attempts": [{"attempt_id": "p1", "query_text": "fixture title", "priority": 2}]}]},
        ]}
        candidates = feedback_plan_candidates(plan, track_by_action={"feedback-a": "track-a"})
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["review_status"], "pending")
        self.assertEqual(candidates[0]["payload"]["feedback_search_plan_id"], "plan-digest")

    def test_interrupted_dispatch_is_charged_indeterminate_and_not_replayed(self):
        self.campaign(budget=2)
        self.track("remote")
        proposal = {"track_id": "remote", "capability": "search", "runner": "campaign-run",
                    "payload": {"source_id": "open_library", "query": "fixture", "max_requests": 1},
                    "reason": "fixture interrupted dispatch", "attempt_id": "interrupted-attempt"}
        calls = []

        def interrupted(_payload):
            calls.append("called")
            raise TimeoutError("fixture timeout after reservation")

        result = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            resource_policy_verified=True, executor=interrupted,
        )
        self.assertEqual(result["status"], "INDETERMINATE")
        replay = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            resource_policy_verified=True, executor=interrupted,
        )
        self.assertEqual(replay["blockers"], ["action_not_dispatchable"])
        self.assertEqual(len(calls), 1)
        mandate = research_state.audit(self.ledger)["mandates"][0]
        self.assertEqual(mandate["budget_used"], 1)
        self.assertEqual(mandate["budget_remaining"], 1)


if __name__ == "__main__":
    unittest.main()
