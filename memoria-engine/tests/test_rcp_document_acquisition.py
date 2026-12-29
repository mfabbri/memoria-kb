import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis import local_corpus, research_state
from caduti_fonti_report.document_analysis.rcp_document_acquisition import (
    document_identity,
    recover_public_document,
)
from caduti_fonti_report.document_analysis.research_integration import (
    retrieve_document_context,
    validate_context_proposal,
)
from caduti_fonti_report.document_analysis.research_orchestrator import (
    native_runner_executors,
    run_campaign_cycle,
)
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class RcpDocumentAcquisitionTests(unittest.TestCase):
    RUNNER = "rcp-public-document-acquire"
    SOURCE = "cidra"
    URL = "https://www.cidra.it/indice-36a-brigata-e-linea-gotica/9-purocielo-9-13-ottobre-1944/"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_root = self.root / "workspace"
        self.data_root.mkdir()
        self.ledger = self.data_root / "risultati" / "research.sqlite"
        self.ledger.parent.mkdir()
        self.evidence = self.data_root / "database" / "evidence.sqlite"
        SQLiteEvidenceStore(self.evidence).init_schema()
        self.index = self.data_root / "derived_indexes" / "ocr-search.sqlite"
        (self.data_root / "documenti_processati").mkdir()
        (self.data_root / "risultati").mkdir(exist_ok=True)
        local_corpus.update(self.data_root, self.index)
        self.registry = self.root / "sources.yaml"
        self.registry.write_text(
            f"enabled_sources: [cidra]\nsources:\n  - id: cidra\n    supports: [document_registration]\n"
            f"    public_consultation:\n      exact_urls: [{self.URL}]\n",
            encoding="utf-8",
        )
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref=str(self.data_root),
            binding={"research_state_database": str(self.ledger), "evidence_store_database": str(self.evidence)},
        )
        memory = {"database": str(self.evidence), "workspace_root": str(self.data_root),
                  "local_corpus_index": str(self.index)}
        research_state.create_mandate(
            self.ledger, mandate_id="m1", workspace_id=workspace["workspace_id"],
            objective_ref="Purocielo", consent_ref="fixture-consent",
            scope={"allowed_runners": [self.RUNNER], "allowed_sources": [self.SOURCE],
                   "document_acquisition_sources": [self.SOURCE], "memory": memory},
            budget_limit=4, actor="test",
        )
        research_state.create_campaign(
            self.ledger, campaign_id="c1", mandate_id="m1", parent_campaign_id=None,
            config={"max_requests": 4, "memory": memory}, max_attempts=4,
        )
        research_state.create_track(self.ledger, track_id="documents", campaign_id="c1",
                                    question="Acquire a primary document", scope={}, gaps=[])
        self.proposal = {"track_id": "documents", "capability": self.RUNNER,
                         "runner": self.RUNNER,
                         "payload": {"source_id": self.SOURCE, "url": self.URL,
                                     "title": "Purocielo: scheda documentale"},
                         "reason": "Acquire and index one source document", "priority": 100,
                         "expected_gain": 0.8}

    @staticmethod
    def fake_consultation(plan, ledger_path, *, capture_path, policies=None):
        body = "<html><body><h1>Purocielo 1944</h1><p>Documento archivistico di prova.</p></body></html>"
        capture_path.parent.mkdir(parents=True, exist_ok=True)
        capture_path.write_text(body, encoding="utf-8")
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(json.dumps({"plan_sha256": "fixture", "attempts": []}), encoding="utf-8")
        return {"status": "completed", "requests_used": 1,
                "results": [{"status": "success", "content": body,
                             "content_sha256": hashlib.sha256(body.encode()).hexdigest()}]}

    def test_authorized_document_is_registered_indexed_budgeted_and_replayed_from_checkpoint(self):
        context = __import__("caduti_fonti_report.document_analysis.research_integration",
                             fromlist=["build_context_page"]).build_context_page(self.ledger, "c1")
        validation = validate_context_proposal(
            self.ledger, "c1", {"base_context_sha256": context["context_sha256"],
                                 "actions": [self.proposal]}, evidence_store=self.evidence,
        )
        self.assertEqual(validation["actions"][0]["status"], "READY")
        self.assertEqual(validation["actions"][0]["max_cost"], 1)
        executors = native_runner_executors(
            self.data_root, evidence_store=self.evidence, campaign_id="c1",
            authorization_ref="fixture-consent", source_registry=self.registry,
        )
        altered_proposal = {**self.proposal,
                            "payload": {**self.proposal["payload"], "title": "Different validated title"}}
        altered_validation = validate_context_proposal(
            self.ledger, "c1", {"base_context_sha256": context["context_sha256"],
                                 "actions": [altered_proposal]}, evidence_store=self.evidence,
        )
        with patch("caduti_fonti_report.document_analysis.rcp_document_acquisition.run_consultation",
                   side_effect=self.fake_consultation) as consultation:
            mismatched = run_campaign_cycle(
                self.ledger, "c1", [self.proposal], source_registry=self.registry,
                runtime_verified=True, apply=True, evidence_store=self.evidence,
                authorization_ref="fixture-consent", runner_executors=executors,
                proposal_validation=altered_validation,
            )
            self.assertEqual(mismatched["status"], "BLOCKED")
            self.assertEqual(consultation.call_count, 0)
            result = run_campaign_cycle(
                self.ledger, "c1", [self.proposal], source_registry=self.registry,
                runtime_verified=True, apply=True, evidence_store=self.evidence,
                authorization_ref="fixture-consent", runner_executors=executors,
                proposal_validation=validation,
            )
            self.assertEqual(result["outcomes"][0]["status"], "SUCCEEDED", result)
            document_id = document_identity(self.SOURCE, self.URL)
            document = retrieve_document_context(self.evidence, document_id)
            self.assertEqual(document["status"], "READY")
            self.assertEqual(document["source_document"]["source_id"], self.SOURCE)
            self.assertEqual(document["source_document"]["payload"]["metadata"]["review_status"], "unreviewed")
            self.assertFalse(document["source_document"]["payload"]["metadata"]["claim_eligible"])
            self.assertEqual(result["outcomes"][0]["result"]["cost_external"], 1)
            self.assertEqual(research_state.audit(self.ledger, "m1")["mandates"][0]["budget_used"], 1)
            searchable = local_corpus.research(self.index, "Purocielo", [], self.evidence, "c1")
            self.assertTrue(searchable["hits"])
            self.assertEqual(searchable["hits"][0]["document_id"], document_id)
            self.assertEqual(result["outcomes"][0]["result"]["index_fingerprint"],
                             local_corpus.inventory(self.index)["fingerprint"])
            recovered = recover_public_document(
                self.proposal["payload"], data_root=self.data_root, evidence_store=self.evidence,
                index=self.index, campaign_id="c1",
            )
            self.assertTrue(recovered["recovered"])
            self.assertFalse(recovered["network_used"])
            replay = run_campaign_cycle(
                self.ledger, "c1", [self.proposal], source_registry=self.registry,
                runtime_verified=True, apply=True, evidence_store=self.evidence,
                authorization_ref="fixture-consent", runner_executors=executors,
                proposal_validation=validation,
            )
            self.assertEqual(replay["status"], "REPLAYED", replay)
            self.assertTrue(replay["idempotent"])
            self.assertEqual(consultation.call_count, 1)
            denied_validation = {**validation, "actions": [{**validation["actions"][0],
                                                               "status": "BLOCKED",
                                                               "blockers": ["test_scope_denied"]}]}
            denied_replay = run_campaign_cycle(
                self.ledger, "c1", [self.proposal], source_registry=self.registry,
                runtime_verified=True, apply=True, evidence_store=self.evidence,
                authorization_ref="fixture-consent", runner_executors=executors,
                proposal_validation=denied_validation,
            )
            self.assertEqual(denied_replay["status"], "BLOCKED")
            self.assertEqual(consultation.call_count, 1)
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT SUM(cost_charged) FROM rcp_budget_reservations").fetchone()[0], 1)
            checkpoint = db.execute("SELECT payload_json FROM rcp_checkpoints ORDER BY version DESC LIMIT 1").fetchone()[0]
        persisted = json.loads(checkpoint)["outcomes"][0]["result"]
        self.assertEqual(persisted["source_document_id"], document_id)
        self.assertTrue(Path(persisted["receipt_path"]).is_file())
        Path(persisted["receipt_path"]).unlink()
        invalid_replay = run_campaign_cycle(
            self.ledger, "c1", [self.proposal], source_registry=self.registry,
            runtime_verified=True, apply=True, evidence_store=self.evidence,
            authorization_ref="fixture-consent", runner_executors=executors,
            proposal_validation=validation,
        )
        self.assertNotEqual(invalid_replay["status"], "REPLAYED")
        self.assertEqual(invalid_replay["outcomes"][0]["status"], "BLOCKED")
        self.assertEqual(invalid_replay["outcomes"][0]["blockers"], ["document_acquisition_receipt_invalid"])

    def test_same_url_across_tracks_reuses_checkpointed_receipt_without_budget_charge(self):
        proposals = [self.proposal]
        for index in range(2, 5):
            track_id = f"documents-{index}"
            research_state.create_track(self.ledger, track_id=track_id, campaign_id="c1",
                                        question="Acquire the same source", scope={}, gaps=[])
            proposals.append({**self.proposal, "track_id": track_id,
                              "payload": {**self.proposal["payload"], "title": f"Variant {index}"}})
        executors = native_runner_executors(
            self.data_root, evidence_store=self.evidence, campaign_id="c1",
            authorization_ref="fixture-consent", source_registry=self.registry,
        )
        with patch("caduti_fonti_report.document_analysis.rcp_document_acquisition.run_consultation",
                   side_effect=self.fake_consultation) as consultation:
            result = run_campaign_cycle(
                self.ledger, "c1", proposals, source_registry=self.registry,
                runtime_verified=True, apply=True, evidence_store=self.evidence,
                authorization_ref="fixture-consent", runner_executors=executors,
            )
        self.assertEqual(consultation.call_count, 1)
        self.assertEqual([item["status"] for item in result["outcomes"]],
                         ["SUCCEEDED", "ALREADY_ACQUIRED", "ALREADY_ACQUIRED", "ALREADY_ACQUIRED"], result)
        self.assertEqual(result["planned_network_cost"], 1)
        self.assertEqual(research_state.audit(self.ledger, "m1")["mandates"][0]["budget_used"], 1)

    def test_scope_and_registry_url_policy_block_before_dispatch(self):
        from caduti_fonti_report.document_analysis.research_orchestrator import CapabilityResolver

        resolver = CapabilityResolver(self.registry)
        denied = resolver.resolve(self.proposal, {"allowed_runners": [self.RUNNER],
            "allowed_sources": [self.SOURCE], "document_acquisition_sources": []}, runtime_verified=True,
            campaign_config={"memory": {"database": str(self.evidence), "workspace_root": str(self.data_root),
                "local_corpus_index": str(self.index)}}, evidence_store=self.evidence)
        self.assertEqual(denied["blockers"], ["mandate_scope_denied"])
        bad_url = {**self.proposal, "payload": {**self.proposal["payload"], "url": "https://example.org/not-authorized"}}
        resolution = resolver.resolve(bad_url, {"allowed_runners": [self.RUNNER],
            "allowed_sources": [self.SOURCE], "document_acquisition_sources": [self.SOURCE],
            "memory": {"database": str(self.evidence), "workspace_root": str(self.data_root),
                "local_corpus_index": str(self.index)}}, runtime_verified=True,
            campaign_config={"memory": {"database": str(self.evidence), "workspace_root": str(self.data_root),
                "local_corpus_index": str(self.index)}}, evidence_store=self.evidence)
        self.assertEqual(resolution["blockers"], ["document_url_outside_source_policy"])

    def test_prompt_consent_adds_document_source_only_when_named(self):
        from caduti_fonti_report.memoria_cli_research_group import _prompt_consent_scope

        base = _prompt_consent_scope("Purocielo", "Ricerca su Purocielo. Budget: 4 richieste esterne",
                                     root=self.data_root,
                                     binding={"evidence_store_database": str(self.evidence)})
        self.assertNotIn(self.SOURCE, base["allowed_sources"])
        self.assertNotIn(self.RUNNER, base["allowed_runners"])
        authorized = _prompt_consent_scope(
            "Purocielo", "Ricerca su Purocielo. Budget: 4 richieste esterne\nDocument sources: cidra",
            root=self.data_root, binding={"evidence_store_database": str(self.evidence)},
        )
        self.assertIn(self.SOURCE, authorized["allowed_sources"])
        self.assertIn(self.SOURCE, authorized["document_acquisition_sources"])
        self.assertIn(self.RUNNER, authorized["allowed_runners"])


if __name__ == "__main__":
    unittest.main()
