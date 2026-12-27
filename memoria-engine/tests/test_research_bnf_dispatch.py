from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis import research_bnf_dispatch, research_state

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "memoria-sources" / "registry" / "camalanca_fonti.yaml"


class ResearchBnfDispatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = self.root / "rcp.sqlite"
        self.run_dir = self.root / "bnf-run"
        self.prepared = research_bnf_dispatch.prepare(
            self.ledger, self.run_dir, REGISTRY, consent_ref=research_bnf_dispatch.CONSENT_REF,
            data_root=self.root)
        self.campaign = self.prepared["campaign_id"]

    def tearDown(self):
        self.temp.cleanup()

    def test_prepare_is_offline_and_persists_exact_scope_and_consent(self):
        audit = research_state.audit(self.ledger, self.prepared["mandate_id"])
        self.assertEqual(audit["status"], "GO")
        self.assertEqual(audit["mandates"][0]["status"], "active")
        self.assertEqual(audit["mandates"][0]["budget_limit"], 1)
        with self.assertRaises(ValueError):
            research_bnf_dispatch.prepare(self.root / "bad.sqlite", self.root / "bad-run", REGISTRY,
                                          consent_ref="", data_root=self.root)

    def test_prepare_blocks_exact_query_in_an_indeterminate_prior_attempt(self):
        prior = self.root / "risultati" / "runs" / "old-bnf"
        prior.mkdir(parents=True)
        (prior / "bnf-config.json").write_text(json.dumps(research_bnf_dispatch._payload()), encoding="utf-8")
        (prior / "bnf-ledger.json").write_text(
            json.dumps({"attempts": [{"url": "https://catalogue.bnf.fr/api/SRU"}]}), encoding="utf-8")
        ledger = self.root / "blocked.sqlite"
        result = research_bnf_dispatch.prepare(
            ledger, self.root / "blocked-run", REGISTRY,
            consent_ref=research_bnf_dispatch.CONSENT_REF, data_root=self.root)
        self.assertEqual(result["blockers"], ["query_already_attempted_or_indeterminate"])
        self.assertEqual(result["query_history"]["matches"][0]["status"], "indeterminate")
        self.assertFalse(ledger.exists())

    def test_prepare_blocks_invalid_bnf_registry_configuration(self):
        invalid_registry = self.root / "invalid-sources.yaml"
        content = REGISTRY.read_text(encoding="utf-8")
        invalid_registry.write_text(content.replace("https://catalogue.bnf.fr/api/SRU", "https://invalid.example/SRU"),
                                    encoding="utf-8")
        ledger = self.root / "invalid-config.sqlite"
        with self.assertRaises(ValueError):
            research_bnf_dispatch.prepare(
                ledger, self.root / "invalid-config-run", invalid_registry,
                consent_ref=research_bnf_dispatch.CONSENT_REF, data_root=self.root)
        self.assertFalse(ledger.exists())

    def test_apply_blocks_missing_consent_runtime_and_scope(self):
        blocked = research_bnf_dispatch.apply(self.ledger, self.campaign, self.run_dir, REGISTRY,
                                              consent_ref="", runtime_verified=True, data_root=self.root)
        self.assertEqual(blocked["blockers"], ["persisted_authorization_required"])
        blocked = research_bnf_dispatch.apply(self.ledger, self.campaign, self.run_dir, REGISTRY,
                                              consent_ref=research_bnf_dispatch.CONSENT_REF,
                                              runtime_verified=False, data_root=self.root)
        self.assertEqual(blocked["blockers"], ["runtime_not_verified"])
        mandate = research_state.audit(self.ledger, self.prepared["mandate_id"])["mandates"][0]
        research_state.revise_mandate(
            self.ledger, self.prepared["mandate_id"], expected_revision=mandate["revision"],
            objective_ref="T176.2: one BnF catalogue consultation via RCP",
            consent_ref=research_bnf_dispatch.CONSENT_REF,
            scope={"allowed_runners": ["bnf-search"], "allowed_sources": ["bnf_catalogue"],
                   "authorized_query": "different query"}, budget_limit=1, actor="test")
        blocked = research_bnf_dispatch.apply(self.ledger, self.campaign, self.run_dir, REGISTRY,
                                              consent_ref=research_bnf_dispatch.CONSENT_REF,
                                              runtime_verified=True, data_root=self.root)
        self.assertEqual(blocked["blockers"], ["persisted_scope_mismatch"])

    def test_one_native_dispatch_persists_compact_checkpoint_and_replays(self):
        report = {"status": "completed", "response_sha256": "a" * 64}
        audit = {"search_status": "completed", "records": [{"source_record_id": "FRBNF001"}],
                 "record_count": 1, "records_read": 1, "review_status": "unreviewed",
                 "artifact_sha256": {"bnf-report.json": "b" * 64}, "audit_sha256": "c" * 64}
        with patch.object(research_bnf_dispatch, "run_bnf_search", return_value=report) as runner, \
                patch.object(research_bnf_dispatch, "audit_bnf_run", return_value=audit):
            result = research_bnf_dispatch.apply(
                self.ledger, self.campaign, self.run_dir, REGISTRY,
                consent_ref=research_bnf_dispatch.CONSENT_REF, runtime_verified=True,
                data_root=self.root)
            replay = research_bnf_dispatch.apply(
                self.ledger, self.campaign, self.run_dir, REGISTRY,
                consent_ref=research_bnf_dispatch.CONSENT_REF, runtime_verified=True,
                data_root=self.root)
        self.assertEqual(result["status"], "SUCCEEDED")
        self.assertEqual(result["requests_accounted"], 1)
        self.assertEqual(result["checkpoint_payload"]["bibliographic_ids"], ["FRBNF001"])
        self.assertEqual(result["checkpoint_payload"]["review_status"], "unreviewed")
        self.assertEqual(replay["status"], "REPLAYED")
        self.assertEqual(runner.call_count, 1)
        resumed = research_state.resume_campaign(self.ledger, self.campaign)
        self.assertEqual(resumed["checkpoint"]["payload"]["query"], research_bnf_dispatch.QUERY)
        self.assertEqual(resumed["checkpoint"]["digest"], result["checkpoint"]["digest"])

    def test_existing_ready_action_returns_payload_digest(self):
        proposal = research_bnf_dispatch._payload()
        track = self.prepared["track_id"]
        first = research_state.create_action(self.ledger, track_id=track, capability="search",
                                             runner="bnf-search", payload=proposal, reason="test")
        research_state.mark_action_ready(
            self.ledger, first["action_id"], expected_payload_sha256=first["payload_sha256"],
            validated_scope={"capability": True, "source": True, "policy": True})
        second = research_state.create_action(self.ledger, track_id=track, capability="search",
                                              runner="bnf-search", payload=proposal, reason="test")
        self.assertEqual(first["payload_sha256"], second["payload_sha256"])
        self.assertEqual(second["state"], "READY")
        self.assertFalse(second["execution_allowed"])

    def test_budget_exhaustion_blocks_before_second_reservation(self):
        payload = research_bnf_dispatch._payload()
        action = research_state.create_action(
            self.ledger, track_id=self.prepared["track_id"], capability="search",
            runner="bnf-search", payload=payload, reason="budget gate test")
        research_state.mark_action_ready(
            self.ledger, action["action_id"], expected_payload_sha256=action["payload_sha256"],
            validated_scope={"capability": True, "source": True, "policy": True})
        reservation = research_state.reserve_action(
            self.ledger, mandate_id=self.prepared["mandate_id"], campaign_id=self.campaign,
            action_id=action["action_id"], attempt_id="attempt:budget-test")
        research_state.finish_attempt(self.ledger, reservation["reservation_id"], outcome="SUCCEEDED")
        research_state.create_track(
            self.ledger, track_id="t1762-second-track", campaign_id=self.campaign,
            question="budget gate", scope={"source_id": "bnf_catalogue"}, gaps=[], priority=0)
        another = research_state.create_action(
            self.ledger, track_id="t1762-second-track", capability="search",
            runner="bnf-search", payload=payload, reason="budget gate test")
        research_state.mark_action_ready(
            self.ledger, another["action_id"], expected_payload_sha256=another["payload_sha256"],
            validated_scope={"capability": True, "source": True, "policy": True})
        blocked = research_state.reserve_action(
            self.ledger, mandate_id=self.prepared["mandate_id"], campaign_id=self.campaign,
            action_id=another["action_id"], attempt_id="attempt:budget-test-2")
        self.assertEqual(blocked["status"], "budget_exhausted")
        self.assertFalse(blocked["execution_allowed"])


if __name__ == "__main__":
    unittest.main()
