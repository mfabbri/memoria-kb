from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis import (
    bibliographic_discovery,
    research_state,
)
from caduti_fonti_report.document_analysis import research_bnf_dispatch as dispatch

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
QUERY = 'bib.title all "I partigiani in casa"'
XML = b'''<?xml version="1.0"?><sru:searchRetrieveResponse xmlns:sru="http://www.loc.gov/zing/srw/"><sru:numberOfRecords>0</sru:numberOfRecords><sru:records/></sru:searchRetrieveResponse>'''


class ResearchBnfDispatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.run, self.ledger, self.receipt = dispatch._canonical_paths(self.root, "auth-test")
        self.manifest_path = self.root / "risultati" / "authorizations" / "auth-test.json"
        self.manifest_path.parent.mkdir(parents=True)
        self.evidence = self.root / "evidence.sqlite"
        self.index = self.root / "index.sqlite"
        self.scientific_config = {"memory": {"database": str(self.evidence),
            "local_corpus_index": str(self.index), "profiles_index": str(self.root / "profiles.json"),
            "tracks": {"scientific-track": ["profile-1"]}}, "max_requests": 1}
        for path in (self.evidence, self.index):
            path.touch()
        payload = {"authorized": True, "source_id": "bnf_catalogue", "query": QUERY, "max_requests": 1,
                   "max_records": 10, "timeout_seconds": 20}
        self.manifest = {"type": "BnFDispatchAuthorization", "schema_version": 1,
            "authorization_id": "auth-test", "status": "authorized", "authorization_ref": "signed-ref-2026-12-27",
            "source_id": "bnf_catalogue", "query": QUERY, "budget": 1, "max_records": 10,
            "timeout_seconds": 20, "retry": 0, "data_root": str(self.root),
            "payload_sha256": dispatch._digest(payload), "mandate_id": "mandate-test",
            "campaign_id": "campaign-test", "track_id": "track-test", "scientific_campaign_id": "campaign-test",
            "scientific_track_id": "scientific-track", "campaign_config_sha256": bibliographic_discovery._digest(self.scientific_config),
            "campaign_ledger_database": str(self.ledger), "evidence_store_database": str(self.evidence),
            "corpus_index": str(self.index)}
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        manifest_sha = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()
        self.ledger.parent.mkdir(parents=True)
        research_state.initialize(self.ledger, create=True)
        binding = {"research_state_database": str(self.ledger), "bnf_run_directory": str(self.receipt)}
        research_state.register_workspace(self.ledger, provider="local", workspace_ref=str(self.run), binding=binding)
        research_state.create_mandate(self.ledger, mandate_id="mandate-test",
            workspace_id=research_state.stable_workspace_id("local", str(self.run)), objective_ref="T176.2 test",
            consent_ref=self.manifest["authorization_ref"], scope=dispatch._scope(self.manifest, manifest_sha, self.receipt),
            budget_limit=1, actor="test")
        research_state.create_campaign(self.ledger, campaign_id="campaign-test", mandate_id="mandate-test",
            parent_campaign_id=None, config={"max_requests": 1}, max_attempts=1)
        research_state.create_track(self.ledger, track_id="track-test", campaign_id="campaign-test",
            question=QUERY, scope={"source_id": "bnf_catalogue"}, gaps=[], priority=1)

    def tearDown(self):
        self.temp.cleanup()

    def _scientific_mocks(self, *, config=None, memory=True):
        selected = config or self.scientific_config
        memory_result = {"campaign_id": "campaign-test", "tracks": selected["memory"]["tracks"],
                         "config_sha256": bibliographic_discovery._digest(selected),
                         "checkpoint_sha256": "d" * 64}
        return (patch.object(bibliographic_discovery, "campaign_configuration", return_value=selected),
                patch.object(bibliographic_discovery, "campaign_status", return_value={
                    "campaign_id": "campaign-test", "config_sha256": bibliographic_discovery._digest(selected)}),
                patch.object(bibliographic_discovery, "campaign_memory",
                    return_value=memory_result if memory else {"campaign_id": "campaign-test", "tracks": {}}),
                patch.object(dispatch.local_corpus, "check_checkpoint", return_value=None))

    def test_prepare_requires_external_manifest_and_rejects_alternate_paths(self):
        result = dispatch.prepare(self.manifest_path, self.root, REGISTRY)
        self.assertEqual(result["status"], "READY")
        with self.assertRaisesRegex(ValueError, "canonical"):
            dispatch._manifest(self.root / "elsewhere.json", self.root)
        altered = dict(self.manifest, data_root=str(self.root / "other"))
        self.manifest_path.write_text(json.dumps(altered), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "data root"):
            dispatch._manifest(self.manifest_path, self.root)

    def test_native_runner_controlled_xml_persists_checkpoint_and_read_only_replay(self):
        mocks = self._scientific_mocks()
        fetches = []
        def controlled_fetch(url, timeout):
            fetches.append((url, timeout))
            return XML
        with mocks[0], mocks[1], mocks[2], mocks[3] as checkpoint_check:
            result = dispatch.apply(self.manifest_path, self.root, REGISTRY,
                                    runtime_verified=True, fetch=controlled_fetch)
            self.assertEqual(result["status"], "SUCCEEDED")
            self.assertEqual(result["checkpoint_payload"]["search_status"], "completed")
            self.assertEqual(result["checkpoint_payload"]["bibliographic_ids"], [])
            self.assertEqual(result["requests_accounted"], 1)
            self.assertEqual(len(fetches), 1)
            self.assertEqual(research_state.audit(self.ledger, "mandate-test")["mandates"][0]["budget_used"], 1)
            self.assertTrue(checkpoint_check.called)
            replay = dispatch.apply(self.manifest_path, self.root, REGISTRY,
                                    runtime_verified=True, fetch=lambda *_: self.fail("replay called runner"))
        self.assertEqual(replay["status"], "READ_ONLY_REPLAY")
        self.assertTrue(replay["read_only"])
        resumed = research_state.resume_campaign(self.ledger, "campaign-test")
        self.assertEqual(resumed["checkpoint"]["digest"], result["checkpoint"]["digest"])
        self.assertEqual(replay["native_audit"]["search_status"], "completed")

    def test_missing_or_stale_memory_and_wrong_track_block_before_reservation(self):
        config, status, memory, corpus = self._scientific_mocks(memory=False)
        with config, status, memory, corpus:
            with self.assertRaisesRegex(ValueError, "memory retrieval"):
                dispatch.apply(self.manifest_path, self.root, REGISTRY, runtime_verified=True,
                               fetch=lambda *_: self.fail("network must not run"))
        self.assertEqual(research_state.audit(self.ledger, "mandate-test")["mandates"][0]["budget_used"], 0)
        changed = dict(self.manifest, scientific_track_id="other-track")
        self.manifest_path.write_text(json.dumps(changed), encoding="utf-8")
        manifest_sha = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()
        research_state.revise_mandate(self.ledger, "mandate-test", expected_revision=1,
            objective_ref="T176.2 test", consent_ref=changed["authorization_ref"],
            scope=dispatch._scope(changed, manifest_sha, self.receipt), budget_limit=1, actor="test")
        config, status, memory, corpus = self._scientific_mocks()
        with config, status, memory, corpus:
            with self.assertRaisesRegex(ValueError, "association mismatch"):
                dispatch.apply(self.manifest_path, self.root, REGISTRY, runtime_verified=True,
                               fetch=lambda *_: self.fail("network must not run"))

    def test_scientific_memory_checkpoint_hash_mismatch_blocks(self):
        config, status, memory, corpus = self._scientific_mocks()
        with config, status, memory as memory_mock, corpus:
            memory_mock.return_value["config_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "memory retrieval"):
                dispatch.apply(self.manifest_path, self.root, REGISTRY, runtime_verified=True,
                               fetch=lambda *_: self.fail("network must not run"))
        self.assertEqual(research_state.audit(self.ledger, "mandate-test")["mandates"][0]["budget_used"], 0)

    def test_track_from_another_rcp_campaign_is_rejected(self):
        research_state.create_campaign(self.ledger, campaign_id="other-campaign", mandate_id="mandate-test",
            parent_campaign_id=None, config={"max_requests": 1}, max_attempts=1)
        research_state.create_track(self.ledger, track_id="other-track", campaign_id="other-campaign",
            question="unrelated", scope={}, gaps=[])
        changed = dict(self.manifest, track_id="other-track")
        self.manifest_path.write_text(json.dumps(changed), encoding="utf-8")
        manifest_sha = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()
        research_state.revise_mandate(self.ledger, "mandate-test", expected_revision=1,
            objective_ref="T176.2 test", consent_ref=changed["authorization_ref"],
            scope=dispatch._scope(changed, manifest_sha, self.receipt), budget_limit=1, actor="test")
        with self.assertRaisesRegex(ValueError, "does not belong"):
            dispatch.apply(self.manifest_path, self.root, REGISTRY, runtime_verified=True)

    def test_manifest_consent_payload_and_runtime_mismatches_block(self):
        with self.assertRaisesRegex(ValueError, "runtime"):
            dispatch.apply(self.manifest_path, self.root, REGISTRY, runtime_verified=False)
        legacy = dict(self.manifest, authorization_ref=dispatch.REVOKED_LEGACY_AUTHORIZATION_REF)
        self.manifest_path.write_text(json.dumps(legacy), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "scope is invalid"):
            dispatch.prepare(self.manifest_path, self.root, REGISTRY)
        changed = dict(self.manifest, authorization_ref="different-consent")
        self.manifest_path.write_text(json.dumps(changed), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "consent or RCP scope"):
            dispatch.prepare(self.manifest_path, self.root, REGISTRY)

    def test_budget_one_of_one_blocks_second_reservation(self):
        action = research_state.create_action(self.ledger, track_id="track-test", capability="search",
            runner="bnf-search", payload={"source_id": "bnf_catalogue", "query": QUERY,
                "max_requests": 1, "max_records": 10, "timeout_seconds": 20}, reason="test")
        research_state.mark_action_ready(self.ledger, action["action_id"],
            expected_payload_sha256=action["payload_sha256"], validated_scope={"capability": True})
        reserved = research_state.reserve_action(self.ledger, mandate_id="mandate-test", campaign_id="campaign-test",
            action_id=action["action_id"], attempt_id="first")
        research_state.finish_attempt(self.ledger, reserved["reservation_id"], outcome="SUCCEEDED")
        audit = research_state.audit(self.ledger, "mandate-test")["mandates"][0]
        self.assertEqual((audit["budget_used"], audit["budget_limit"]), (1, 1))
        self.assertEqual(audit["budget_remaining"], 0)
        with self.assertRaisesRegex(ValueError, "budget"):
            dispatch._validate_rcp(self.ledger, self.manifest, hashlib.sha256(self.manifest_path.read_bytes()).hexdigest(),
                                   self.run, self.receipt)


if __name__ == "__main__":
    unittest.main()
