import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import closing
from multiprocessing import get_context
from pathlib import Path

from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis.bibliographic_discovery import _digest as legacy_digest
from caduti_fonti_report.document_analysis.bibliographic_discovery import campaign_checkpoint
from caduti_fonti_report.document_analysis.campaign_recovery import _digest as recovery_digest


def reserve_in_child_process(args):
    ledger, action_id, attempt_id = args
    result = research_state.reserve_action(
        ledger, mandate_id="mandate-1", campaign_id="campaign-1",
        action_id=action_id, attempt_id=attempt_id,
    )
    return result["status"]


class ResearchStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = Path(self.temp.name) / "research.sqlite"
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="shared-workspace",
            binding={"kind": "sqlite", "ref": "research-ledger"},
        )
        self.workspace_id = workspace["workspace_id"]

    def mandate(self, limit=10):
        return research_state.create_mandate(
            self.ledger, mandate_id="mandate-1", workspace_id=self.workspace_id,
            objective_ref="rcp-certification", consent_ref="user-authorization",
            scope={"allowed_runners": ["campaign-run"], "allowed_sources": ["fixture-source"]},
            budget_limit=limit, actor="test-user",
        )

    def test_host_decision_is_append_only_and_idempotent(self):
        self.mandate()
        research_state.create_campaign(self.ledger, campaign_id="campaign-1", mandate_id="mandate-1",
                                       parent_campaign_id=None, config={"max_requests": 10}, max_attempts=10)
        refs = {"context_sha256": "a" * 64, "model": "fixture", "response_sha256": "b" * 64}
        first = research_state.record_decision(
            self.ledger, mandate_id="mandate-1", campaign_id="campaign-1", actor="host:ollama",
            decision="continue", rationale="test decision", evidence_refs=refs,
        )
        repeated = research_state.record_decision(
            self.ledger, mandate_id="mandate-1", campaign_id="campaign-1", actor="host:ollama",
            decision="continue", rationale="test decision", evidence_refs=refs,
        )
        self.assertEqual(first["status"], "recorded")
        self.assertEqual(repeated["status"], "already_recorded")
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_decisions").fetchone()[0], 1)

    def action(self, action_id, cost):
        research_state.create_track(
            self.ledger, track_id="track-" + action_id, campaign_id="campaign-1",
            question="fixture question", scope={}, gaps=[],
        )
        action = research_state.create_action(
            self.ledger, track_id="track-" + action_id, capability="catalog-search",
            runner="campaign-run", payload={"source_id": "fixture-source", "max_requests": cost},
            reason="offline bounded fixture",
        )
        research_state.mark_action_ready(
            self.ledger, action["action_id"], expected_payload_sha256=action["payload_sha256"],
            validated_scope={"capability": True, "source": True, "policy": True},
        )
        return action

    def campaign(self):
        self.mandate()
        return research_state.create_campaign(
            self.ledger, campaign_id="campaign-1", mandate_id="mandate-1",
            parent_campaign_id=None, config={"max_requests": 10}, max_attempts=10,
        )

    def test_missing_ledger_is_not_created_by_preflight(self):
        missing = Path(self.temp.name) / "absent.sqlite"
        self.assertEqual(research_state.preflight(missing)["status"], "BLOCKED")
        self.assertFalse(missing.exists())
        with self.assertRaisesRegex(ValueError, "explicit creation"):
            research_state.initialize(missing)

    def test_workspace_identity_is_stable_across_worktrees(self):
        self.assertEqual(
            research_state.stable_workspace_id("local", "Shared-Workspace"),
            research_state.stable_workspace_id("local", "shared-workspace"),
        )

    def test_workspace_binding_is_external_and_repeatable_across_worktrees(self):
        first = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="shared-workspace",
            binding={"kind": "sqlite", "ref": "research-ledger"},
        )
        second = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="shared-workspace",
            binding={"kind": "sqlite", "ref": "research-ledger"},
        )
        self.assertEqual(first["workspace_id"], second["workspace_id"])
        sidecar = self.ledger.with_suffix(".workspace.json")
        self.assertTrue(sidecar.is_file())
        with closing(sqlite3.connect(self.ledger)) as db:
            stored = db.execute("SELECT binding_json FROM rcp_workspaces WHERE workspace_id=?",
                                (first["workspace_id"],)).fetchone()[0]
        self.assertIn("binding_file", stored)

    def test_legacy_adoption_accepts_inspected_status_and_reconciles_child_remainder(self):
        def add_legacy(campaign_id, config):
            digest = legacy_digest(config)
            snapshot = {"campaign_id": campaign_id, "config_sha256": digest, "tracks": {}, "profiles": {}}
            snap_digest = recovery_digest(snapshot)
            with closing(sqlite3.connect(self.ledger)) as db:
                db.execute("CREATE TABLE IF NOT EXISTS campaign_memory (campaign_id TEXT, digest TEXT, payload TEXT)")
                db.execute("CREATE TABLE IF NOT EXISTS campaign_memory_versions (campaign_id TEXT, digest TEXT, payload TEXT)")
                db.execute("INSERT OR IGNORE INTO campaigns VALUES (?,?)", (campaign_id, digest))
                db.execute("INSERT OR IGNORE INTO campaign_mandates VALUES (?,?,?)",
                           (campaign_id, json.dumps(config, sort_keys=True), 10))
                db.execute("INSERT INTO campaign_memory VALUES (?,?,?)",
                           (campaign_id, snap_digest, json.dumps(snapshot, sort_keys=True)))
                db.execute("INSERT INTO campaign_memory_versions VALUES (?,?,?)",
                           (campaign_id, snap_digest, json.dumps(snapshot, sort_keys=True)))
                db.commit()

        parent_config = {"max_requests": 40, "dispatches": {
            "parent-attempt": {"runner": "sources-consult", "max_cost": 4},
        }, "approved_attempts": ["parent-attempt"]}
        campaign_checkpoint(self.ledger, "legacy-parent", parent_config, "parent-attempt", max_attempts=10)
        campaign_checkpoint(self.ledger, "legacy-parent", parent_config, "parent-attempt",
                            max_attempts=10, outcome="completed")
        add_legacy("legacy-parent", parent_config)
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("INSERT INTO attempts VALUES (?,?,?,?)",
                       ("legacy-parent", "pending-parent", "reserved", "2026-12-26T00:00:00+00:00"))
            db.execute("CREATE TABLE IF NOT EXISTS requests (campaign_id TEXT, request_id TEXT, attempt_id TEXT, PRIMARY KEY(campaign_id,request_id))")
            db.execute("CREATE TABLE IF NOT EXISTS dispatch_keys (campaign_id TEXT, resource_key TEXT, attempt_id TEXT, PRIMARY KEY(campaign_id,resource_key))")
            prefix = "dispatch:" + ("a" * 64) + ":"
            for index in range(4):
                db.execute("INSERT INTO requests VALUES (?,?,?)",
                           ("legacy-parent", prefix + str(index), "parent-attempt"))
            db.execute("INSERT INTO dispatch_keys VALUES (?,?,?)",
                       ("legacy-parent", "parent-resource", "parent-attempt"))
            db.commit()
        workspace_id = self.workspace_id
        imported = research_state.import_legacy_mandate_offline(
            self.ledger, mandate_id="linked-mandate", workspace_id=workspace_id,
            objective_ref="R23/R24", consent_ref="existing-consent-record#sha256=verified",
            consent_provenance={"source_file": "persisted-campaign-start.json", "sha256": "verified",
                                "authorization_text": "persisted original authorization"},
            scope={"allowed_runners": ["sources-consult"]}, budget_limit=40, actor="test",
        )
        self.assertEqual(imported["status"], "imported_offline")
        self.assertFalse(imported["new_requests_authorized"])
        adopted_parent = research_state.adopt_discovered_legacy_campaign(
            self.ledger, actor="test", confirm_quiescent=True,
        )
        self.assertEqual(adopted_parent["charged_cost"], 4)
        self.assertEqual(adopted_parent["unresolved_attempts"], ["pending-parent"])

        child_config = {"max_requests": 36}
        add_legacy("legacy-child", child_config)
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("INSERT INTO attempts VALUES (?,?,?,?)",
                       ("legacy-child", "pending-child", "reserved", "2026-12-26T00:00:01+00:00"))
            db.commit()
        child = research_state.adopt_discovered_legacy_campaign(
            self.ledger, actor="test", confirm_quiescent=True,
        )
        self.assertEqual(child["status"], "adopted_offline")
        self.assertEqual(child["unresolved_attempts"], ["pending-child"])
        repeated_parent = research_state.adopt_legacy_campaign(
            self.ledger, campaign_id="legacy-parent", mandate_id="linked-mandate",
            parent_campaign_id=None, actor="test", consent_ref="existing-consent-record#sha256=verified",
            confirm_quiescent=True,
        )
        self.assertEqual(repeated_parent["status"], "already_adopted_offline")
        resumed = research_state.resume_latest_campaign(self.ledger)
        self.assertEqual(resumed["campaign_id"], "legacy-child")
        self.assertEqual(resumed["checkpoint"]["payload"]["campaign_id"], "legacy-child")
        self.assertEqual(resumed["pending_reconciliation"][0]["attempt_id"], "pending-child")
        self.assertFalse(resumed["dispatch_allowed"])
        self.assertEqual(research_state.audit(self.ledger)["status"], "READY_OFFLINE")
        mandate = research_state.audit(self.ledger)["mandates"][0]
        self.assertEqual((mandate["budget_used"], mandate["budget_remaining"]), (4, 36))
        self.assertFalse(mandate["new_requests_authorized"])

    def test_mandate_revision_is_append_only_and_cannot_erase_charges(self):
        self.campaign()
        action = self.action("a", 7)
        reservation = research_state.reserve_action(
            self.ledger, mandate_id="mandate-1", campaign_id="campaign-1",
            action_id=action["action_id"], attempt_id="attempt-1",
        )
        self.assertEqual(reservation["status"], "reserved")
        with self.assertRaisesRegex(ValueError, "below already charged"):
            research_state.revise_mandate(
                self.ledger, "mandate-1", expected_revision=1, objective_ref="rcp-certification",
                consent_ref="user-authorization", scope={"allowed_runners": ["campaign-run"]},
                budget_limit=6, actor="test-user",
            )
        revised = research_state.revise_mandate(
            self.ledger, "mandate-1", expected_revision=1, objective_ref="rcp-certification",
            consent_ref="new-consent", scope={"allowed_runners": ["campaign-run"]},
            budget_limit=8, actor="test-user",
        )
        self.assertEqual(revised["revision"], 2)

    def test_atomic_cumulative_budget_and_attempt_replay(self):
        self.campaign()
        first = self.action("a", 6)
        second = self.action("b", 6)
        kwargs = {"mandate_id": "mandate-1", "campaign_id": "campaign-1"}
        one = research_state.reserve_action(self.ledger, **kwargs, action_id=first["action_id"], attempt_id="a1")
        replay = research_state.reserve_action(self.ledger, **kwargs, action_id=first["action_id"], attempt_id="a1")
        blocked = research_state.reserve_action(self.ledger, **kwargs, action_id=second["action_id"], attempt_id="a2")
        self.assertEqual(one["status"], "reserved")
        self.assertTrue(one["execution_allowed"])
        self.assertEqual(replay["status"], "already_reserved")
        self.assertFalse(replay["execution_allowed"])
        self.assertEqual(blocked["status"], "budget_exhausted")
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 6)

    def test_concurrent_reservations_cannot_overspend_mandate(self):
        self.campaign()
        actions = [self.action("a", 6), self.action("b", 6)]

        def reserve(item, attempt):
            return research_state.reserve_action(
                self.ledger, mandate_id="mandate-1", campaign_id="campaign-1",
                action_id=item["action_id"], attempt_id=attempt,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda pair: reserve(*pair), zip(actions, ("a1", "a2"), strict=True)))
        self.assertCountEqual([item["status"] for item in results], ["reserved", "budget_exhausted"])
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 6)

    def test_independent_processes_cannot_overspend_mandate(self):
        self.campaign()
        actions = [self.action("a", 6), self.action("b", 6)]
        inputs = [(self.ledger, actions[0]["action_id"], "process-a"),
                  (self.ledger, actions[1]["action_id"], "process-b")]
        with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as pool:
            statuses = list(pool.map(reserve_in_child_process, inputs))
        self.assertCountEqual(statuses, ["reserved", "budget_exhausted"])
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 6)

    def test_finish_attempt_is_idempotent_only_for_matching_outcome(self):
        self.campaign()
        action = self.action("a", 3)
        reservation = research_state.reserve_action(
            self.ledger, mandate_id="mandate-1", campaign_id="campaign-1",
            action_id=action["action_id"], attempt_id="attempt-1",
        )
        reservation_id = reservation["reservation_id"]

        completed = research_state.finish_attempt(self.ledger, reservation_id, outcome="SUCCEEDED")
        replay = research_state.finish_attempt(self.ledger, reservation_id, outcome="SUCCEEDED")
        self.assertEqual(completed["status"], "succeeded")
        self.assertEqual(replay, {"reservation_id": reservation_id, "status": "succeeded", "idempotent": True})

        with self.assertRaisesRegex(ValueError, "already reconciled"):
            research_state.finish_attempt(self.ledger, reservation_id, outcome="FAILED")

        with closing(sqlite3.connect(self.ledger)) as db:
            reservation_status = db.execute(
                "SELECT status FROM rcp_budget_reservations WHERE reservation_id=?", (reservation_id,),
            ).fetchone()[0]
            action_state = db.execute(
                "SELECT state FROM rcp_actions WHERE action_id=?", (action["action_id"],),
            ).fetchone()[0]
        self.assertEqual(reservation_status, "succeeded")
        self.assertEqual(action_state, "SUCCEEDED")
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 3)

    def test_checkpoint_resume_never_replays_reserved_action(self):
        self.campaign()
        action = self.action("a", 3)
        reservation = research_state.reserve_action(
            self.ledger, mandate_id="mandate-1", campaign_id="campaign-1",
            action_id=action["action_id"], attempt_id="attempt-1",
        )
        research_state.append_checkpoint(self.ledger, "campaign-1", {"track": "track-a"}, expected_version=0)
        resumed = research_state.resume_campaign(self.ledger, "campaign-1")
        self.assertFalse(resumed["dispatch_allowed"])
        self.assertEqual(resumed["pending_reconciliation"][0]["reservation_id"], reservation["reservation_id"])

    def test_linked_legacy_campaign_rejects_unreserved_parallel_dispatch(self):
        self.campaign()
        with self.assertRaises(sqlite3.IntegrityError):
            with closing(sqlite3.connect(self.ledger)) as db:
                db.execute("INSERT INTO requests VALUES ('campaign-1','request-1','attempt-1')")


if __name__ == "__main__":
    unittest.main()
