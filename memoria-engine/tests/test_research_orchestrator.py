import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis.bibliographic_discovery import _digest as legacy_digest
from caduti_fonti_report.document_analysis.bibliographic_discovery import campaign_checkpoint
from caduti_fonti_report.document_analysis.campaign_recovery import _digest as recovery_digest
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

    def track(self, track_id, campaign_id="c1"):
        research_state.create_track(
            self.ledger, track_id=track_id, campaign_id=campaign_id, question="fixture",
            scope={}, gaps=[],
        )

    def test_ready_offline_paused_mandate_allows_local_cycle_only(self):
        self.campaign(budget=40)
        self.track("offline")
        self.track("remote")
        research_state.create_campaign(
            self.ledger, campaign_id="c2", mandate_id="m1", parent_campaign_id=None,
            config={"max_requests": 40}, max_attempts=40,
        )
        self.track("foreign", campaign_id="c2")
        legacy_config = {"max_requests": 2, "offline_fixture": True}
        campaign_checkpoint(self.ledger, "legacy-offline", legacy_config,
                            "fixture-completed-attempt", max_attempts=2)
        campaign_checkpoint(self.ledger, "legacy-offline", legacy_config,
                            "fixture-completed-attempt", max_attempts=2, outcome="completed")
        snapshot = {"campaign_id": "legacy-offline", "config_sha256": legacy_digest(legacy_config),
                    "tracks": {}, "profiles": {}}
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("CREATE TABLE campaign_memory (campaign_id TEXT, digest TEXT, payload TEXT)")
            db.execute("CREATE TABLE campaign_memory_versions (campaign_id TEXT, digest TEXT, payload TEXT)")
            db.execute("INSERT INTO campaign_memory VALUES (?,?,?)",
                       ("legacy-offline", recovery_digest(snapshot), json.dumps(snapshot, sort_keys=True)))
            db.execute("INSERT INTO campaign_memory_versions VALUES (?,?,?)",
                       ("legacy-offline", recovery_digest(snapshot), json.dumps(snapshot, sort_keys=True)))
            db.execute(
                "INSERT INTO rcp_legacy_adoptions VALUES (?,?,?,?,?,?,?)",
                ("c1", "m1", 38, "fixture-audit-sha", "fixture", "fixture-consent", "fixture-time"),
            )
            db.commit()
        research_state.adopt_legacy_campaign(
            self.ledger, campaign_id="legacy-offline", mandate_id="m1", parent_campaign_id=None,
            actor="fixture", consent_ref="fixture-consent", confirm_quiescent=True,
        )
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("UPDATE rcp_mandates SET status='paused' WHERE mandate_id='m1'")
            db.commit()
        proposals = [
            {"track_id": "offline", "capability": "local-deduplicate", "runner": "local-deduplicate",
             "payload": {"items": [{"id": 1}, {"id": 1}, {"id": 2}]}, "reason": "local fixture"},
            {"track_id": "remote", "capability": "search", "runner": "campaign-run",
             "payload": {"source_id": "open_library", "query": "fixture", "max_requests": 1},
             "reason": "external fixture", "attempt_id": "new-external-attempt"},
            {"track_id": "foreign", "capability": "local-deduplicate", "runner": "local-deduplicate",
             "payload": {"items": ["foreign"]}, "reason": "other campaign fixture"},
        ]
        offline_audit = research_state.audit(self.ledger, "m1")
        self.assertEqual(offline_audit["status"], "READY_OFFLINE")
        self.assertEqual(offline_audit["mandates"][0]["status"], "paused")
        self.assertEqual(offline_audit["mandates"][0]["budget_used"], 38)
        result = run_campaign_cycle(self.ledger, "c1", proposals, source_registry=self.registry,
                                    runtime_verified=True, apply=True)
        states = {item["track_id"]: item["status"] for item in result["outcomes"]}
        self.assertEqual(states["offline"], "SUCCEEDED")
        self.assertEqual(states["remote"], "BLOCKED")
        self.assertEqual(states["foreign"], "BLOCKED")
        self.assertFalse(result["dispatch_allowed"])
        offline = next(item for item in result["outcomes"] if item["track_id"] == "offline")
        self.assertEqual(offline["items"], [{"id": 1}, {"id": 2}])
        checkpoint = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]["payload"]
        self.assertEqual(checkpoint["outcomes"], result["outcomes"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute(
                "SELECT state FROM rcp_actions WHERE runner='local-deduplicate'"
            ).fetchone()[0], "SUCCEEDED")
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM rcp_actions WHERE track_id='foreign'"
            ).fetchone()[0], 0)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 38)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["status"], "paused")
        calls = []
        external = next(item for item in proposals if item["track_id"] == "remote")
        dispatched = dispatch_ready_action(
            self.ledger, "c1", external, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            resource_policy_verified=True, executor=lambda payload: calls.append(payload),
        )
        self.assertEqual(dispatched["status"], "BLOCKED")
        self.assertEqual(calls, [])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_budget_reservations").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions WHERE runner='campaign-run'").fetchone()[0], 0)
        replay = run_campaign_cycle(self.ledger, "c1", proposals, source_registry=self.registry,
                                    runtime_verified=True, apply=True)
        self.assertEqual(replay["status"], "REPLAYED")
        self.assertTrue(replay["idempotent"])

    def test_blocked_no_go_and_mandate_status_mismatch_remain_fail_closed(self):
        self.campaign(budget=40)
        self.track("offline")
        proposal = {"track_id": "offline", "capability": "local-deduplicate", "runner": "local-deduplicate",
                    "payload": {"items": [1, 1]}, "reason": "local fixture"}
        for audit_status, mandate_status in (("BLOCKED", "paused"), ("NO-GO", "paused"),
                                             ("READY_OFFLINE", "active")):
            with self.subTest(audit_status=audit_status, mandate_status=mandate_status):
                audit = {"status": audit_status, "mandates": [{"mandate_id": "m1",
                        "status": mandate_status, "budget_used": 0, "budget_limit": 40,
                        "budget_remaining": 40}]}
                with patch.object(research_state, "audit", return_value=audit):
                    result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry)
                self.assertEqual(result["status"], "BLOCKED")
                self.assertEqual(result["outcomes"], [])
                self.assertFalse(result["dispatch_allowed"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_checkpoints").fetchone()[0], 0)

    def test_ready_offline_does_not_expand_local_runner_scope(self):
        self.campaign(budget=40, scope={"allowed_runners": ["campaign-run"],
                                        "allowed_sources": ["open_library"]})
        self.track("offline")
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("UPDATE rcp_mandates SET status='paused' WHERE mandate_id='m1'")
            db.commit()
        audit = {"status": "READY_OFFLINE", "mandates": [{"mandate_id": "m1", "revision": 1,
                "status": "paused", "budget_used": 0, "budget_limit": 40, "budget_remaining": 40}]}
        proposal = {"track_id": "offline", "capability": "local-deduplicate", "runner": "local-deduplicate",
                    "payload": {"items": [1, 1]}, "reason": "out-of-scope local fixture"}
        with patch.object(research_state, "audit", return_value=audit):
            result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry, apply=True)
        self.assertEqual(result["outcomes"][0]["status"], "BLOCKED")
        self.assertEqual(result["outcomes"][0]["blockers"], ["mandate_scope_denied"])
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["status"], "paused")
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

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
