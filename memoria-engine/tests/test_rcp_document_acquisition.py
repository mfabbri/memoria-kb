import hashlib
import io
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis import local_corpus, rcp_document_acquisition, research_state
from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    build_candidate_evidence_claim_review,
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.document_analysis.rcp_claim_proposals import track_claims
from caduti_fonti_report.document_analysis.rcp_document_acquisition import (
    document_identity,
    recover_public_document,
)
from caduti_fonti_report.document_analysis.research_import import prepare_receipt_import
from caduti_fonti_report.document_analysis.research_integration import (
    build_context_page,
    retrieve_document_context,
    validate_context_proposal,
)
from caduti_fonti_report.document_analysis.research_orchestrator import (
    native_runner_executors,
    run_campaign_cycle,
)
from caduti_fonti_report.document_analysis.research_track_review import review_track
from caduti_fonti_report.memoria_cli import build_parser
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

    def test_host_contract_runs_cli_cycle_and_retrieves_persisted_document_after_resume(self):
        original = ("Indaga sugli eventi di Purocielo nell'ottobre 1944. "
                    "Ti autorizzo a consultare al massimo quattro fonti pubbliche pertinenti.")
        digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
        contract = {
            "schema_version": 1,
            "original_mandate": original,
            "authorization_ref": "sha256:" + digest,
            "interpretation": {
                "objective": "Purocielo",
                "entities": {"people": [], "events": ["events of Purocielo"],
                             "places": ["Purocielo"], "periods": ["October 1944"]},
                "continuation": {"mode": "new", "parent_campaign_id": None},
                "budget": {"status": "explicit", "max_external_requests": 4},
                "sources": {"access": "public", "registry_source_ids": [self.SOURCE]},
                "source_permissions": {self.SOURCE: ["document_acquisition"]},
                "restrictions": ["Public pages only", "No authenticated access"],
                "expected_results": ["Persist identifiable source documents and open gaps"],
                "stop_conditions": ["Stop when every eligible track has an assessed outcome"],
            },
        }
        contract_path = self.root / "host-mandate.json"
        response_path = self.root / "host-evaluation.json"
        contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")

        def invoke(response=None):
            argv = ["research", "run", "--host-mandate-json", str(contract_path),
                    "--database", str(self.ledger), "--source-registry", str(self.registry)]
            if response is not None:
                response_path.write_text(json.dumps(response, ensure_ascii=False), encoding="utf-8")
                argv.extend(["--evaluation-response-json", str(response_path)])
            output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.data_root)}, clear=False), \
                    patch.object(rcp_document_acquisition, "run_consultation",
                                 side_effect=self.fake_consultation), redirect_stdout(output):
                args = build_parser().parse_args(argv)
                self.assertEqual(args.handler(args), 0, output.getvalue())
            return json.loads(output.getvalue())

        first = invoke()
        self.assertEqual(first["status"], "EVALUATION_REQUIRED")
        self.assertEqual(first["evaluation_request"]["context"]["host_mandate"]["original_mandate"], original)
        self.assertEqual(first["evaluation_request"]["response_schema"]["schema_version"], 1)
        mandate_id = first["mandate_id"]
        with closing(sqlite3.connect(self.ledger)) as db:
            saved = json.loads(db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id=?",
                                          (mandate_id,)).fetchone()[0])
        self.assertEqual(saved["host_contract"], contract)

        legacy_output = io.StringIO()
        legacy_args = build_parser().parse_args([
            "research", "run", "--prompt", "Prosegui la ricerca su Purocielo. Budget: 4 richieste esterne.",
            "--campaign-id", first["campaign_id"], "--database", str(self.ledger),
        ])
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.data_root)}, clear=False), \
                redirect_stdout(legacy_output):
            self.assertEqual(legacy_args.handler(legacy_args), 2)
        self.assertEqual(json.loads(legacy_output.getvalue())["blockers"],
                         ["host_campaign_requires_versioned_contract"])

        wrong_resume_output = io.StringIO()
        wrong_resume_args = build_parser().parse_args([
            "research", "run", "--host-mandate-json", str(contract_path),
            "--campaign-id", "unrelated-campaign", "--database", str(self.ledger),
            "--source-registry", str(self.registry),
        ])
        before_mandates = len(research_state.audit(self.ledger)["mandates"])
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.data_root)}, clear=False), \
                redirect_stdout(wrong_resume_output):
            self.assertEqual(wrong_resume_args.handler(wrong_resume_args), 2)
        self.assertEqual(json.loads(wrong_resume_output.getvalue())["status"], "BLOCKED")
        self.assertEqual(len(research_state.audit(self.ledger)["mandates"]), before_mandates)

        proposal = {"question": "Read the public CIDRA event record", "gaps": ["source text"],
                    "priority": 90, "rationale": "The opening context contains no acquired source text.",
                    "evidence_refs": []}
        proposed = invoke({"schema_version": 1, "base_context_sha256": first["context_sha256"],
                           "decision": "continue", "rationale": "Create a document retrieval track.",
                           "actions": [], "track_proposals": [proposal]})
        self.assertEqual(proposed["last_increment"]["status"], "TRACKS_PERSISTED")
        track_id = proposed["last_increment"]["tracks"][0]["track_id"]
        document_action = {"track_id": track_id, "capability": self.RUNNER, "runner": self.RUNNER,
                           "payload": {"source_id": self.SOURCE, "url": self.URL,
                                       "title": "Purocielo: scheda documentale"},
                           "reason": "Acquire an exact public registry page", "priority": 90,
                           "expected_gain": 0.8}
        acquired = invoke({"schema_version": 1, "base_context_sha256": proposed["context_sha256"],
                           "decision": "continue", "rationale": "The exact public page resolves a gap.",
                           "actions": [document_action]})
        self.assertEqual(acquired["last_increment"]["outcomes"][0]["status"], "SUCCEEDED", acquired)
        document_id = document_identity(self.SOURCE, self.URL)
        document = retrieve_document_context(self.evidence, document_id)
        self.assertEqual(document["status"], "READY")
        self.assertEqual(document["source_document"]["content_hash"],
                         acquired["last_increment"]["outcomes"][0]["result"]["capture_sha256"])
        self.assertFalse(document["source_document"]["payload"]["metadata"]["claim_eligible"])
        self.assertEqual(acquired["evaluation_request"]["context"]["prior_knowledge"]["source_document_id"],
                         document_id)
        self.assertEqual(acquired["evaluation_request"]["context"]["previous_increment"]["outcomes"][0]
                         ["result"]["source_document_id"], document_id)
        # Unlike a search, an acquired document is something a person can review: the track waits.
        self.assertEqual([item["status"] for item in acquired["evaluation_request"]["context"]["tracks"]
                          if item["track_id"] == track_id], ["awaiting_review"])

        suspended = invoke({"schema_version": 1, "base_context_sha256": acquired["context_sha256"],
                            "decision": "suspend", "suspension_reason_code": "human_review_pending",
                            "rationale": "Pause at a persisted checkpoint.",
                            "actions": []})
        self.assertEqual(suspended["status"], "SUSPENDED")
        resumed = invoke()
        self.assertEqual(resumed["status"], "EVALUATION_REQUIRED")
        self.assertEqual(resumed["evaluation_request"]["context"]["previous_increment"]
                         ["suspension_condition"]["reason"], "Human review remains pending.")
        self.assertEqual(research_state.audit(self.ledger, mandate_id)["mandates"][0]["budget_used"], 1)

        altered = json.loads(json.dumps(contract))
        altered["interpretation"]["budget"]["max_external_requests"] = 5
        altered_path = self.root / "altered-host-mandate.json"
        altered_path.write_text(json.dumps(altered), encoding="utf-8")
        altered_output = io.StringIO()
        args = build_parser().parse_args(["research", "run", "--host-mandate-json", str(altered_path),
                                          "--database", str(self.ledger), "--source-registry", str(self.registry)])
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.data_root)}, clear=False), \
                redirect_stdout(altered_output):
            self.assertEqual(args.handler(args), 2)
        altered_result = json.loads(altered_output.getvalue())
        self.assertEqual(altered_result["status"], "BLOCKED")
        self.assertEqual(altered_result["blockers"], ["host_mandate_identity_conflict"])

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

    def test_acquired_page_can_be_read_and_claimed_on_the_track_that_waits_for_it(self):
        runners = [self.RUNNER, "local-corpus-read", "local-claim-propose"]
        memory = {"database": str(self.evidence), "workspace_root": str(self.data_root),
                  "local_corpus_index": str(self.index)}
        mandate = research_state.create_mandate(
            self.ledger, mandate_id="m2", workspace_id=research_state.register_workspace(
                self.ledger, provider="local", workspace_ref=str(self.data_root),
                binding={"research_state_database": str(self.ledger),
                         "evidence_store_database": str(self.evidence)})["workspace_id"],
            objective_ref="Purocielo claims", consent_ref="fixture-consent",
            scope={"allowed_runners": runners, "allowed_sources": [self.SOURCE],
                   "document_acquisition_sources": [self.SOURCE], "memory": memory},
            budget_limit=1, actor="test")
        research_state.create_campaign(
            self.ledger, campaign_id="c2", mandate_id=mandate["mandate_id"], parent_campaign_id=None,
            config={"max_requests": 1, "memory": memory}, max_attempts=1)
        research_state.create_track(self.ledger, track_id="web", campaign_id="c2", question="Web page",
                                    scope={}, gaps=[])
        executors = native_runner_executors(
            self.data_root, evidence_store=self.evidence, campaign_id="c2",
            authorization_ref="fixture-consent", source_registry=self.registry)

        def cycle(runner, payload):
            action = {"track_id": "web", "capability": runner, "runner": runner, "payload": payload,
                      "reason": "fixture", "priority": 1, "expected_gain": 0.5}
            context = build_context_page(self.ledger, "c2")
            validation = validate_context_proposal(
                self.ledger, "c2", {"base_context_sha256": context["context_sha256"], "actions": [action]},
                evidence_store=self.evidence)
            result = run_campaign_cycle(
                self.ledger, "c2", [action], source_registry=self.registry, runtime_verified=True,
                apply=True, evidence_store=self.evidence, authorization_ref="fixture-consent",
                runner_executors=executors, proposal_validation=validation)
            outcome = result["outcomes"][0]
            self.assertEqual(outcome["status"], "SUCCEEDED", result)
            return outcome["result"]

        def track_status():
            with closing(sqlite3.connect(self.ledger)) as db:
                return db.execute("SELECT status FROM rcp_tracks WHERE track_id='web'").fetchone()[0]

        with patch("caduti_fonti_report.document_analysis.rcp_document_acquisition.run_consultation",
                   side_effect=self.fake_consultation):
            document_id = cycle(self.RUNNER, self.proposal["payload"])["source_document_id"]
        self.assertEqual(track_status(), "awaiting_review")
        page = cycle("local-corpus-read", {"document_id": document_id})["pages"][0]
        claim = cycle("local-claim-propose", {"claims": [{
            "new_entity": {"kind": "event", "name": "Purocielo 1944"}, "field": "description",
            "value": "Documento su Purocielo", "document_id": document_id, "page_id": page["page_id"],
            "quote": "Documento archivistico di prova"}]})["claims"][0]
        self.assertEqual((claim["source_document_id"], claim["source_id"]), (document_id, self.SOURCE))
        self.assertEqual(track_status(), "awaiting_review")
        preview = track_claims(self.ledger, self.evidence, self.index, self.data_root, "c2", "web")
        self.assertEqual((preview["status"], preview["documents_to_register"]), ("PREVIEW", []))
        imported = track_claims(self.ledger, self.evidence, self.index, self.data_root, "c2", "web",
                                apply=True, expected_payload_hash=preview["payload_hash"])
        self.assertEqual(imported["status"], "IMPORTED")
        # Imported is not reviewed: the track still waits for a person.
        review = review_track(self.ledger, self.evidence, "c2", "web")
        self.assertEqual(review["blockers"], ["claim_review_missing"])

        # The wizard answers are simulated on this fixture only.
        folder = self.data_root / "review"
        build_candidate_evidence_claim_review(claims_json=Path(imported["claims_json"]),
                                              source_documents_db=self.evidence, output_dir=folder)
        answers = iter(("fixture-reviewer", "a", "", "s"))
        receipt = run_candidate_evidence_claim_review_wizard(
            manifest_json=folder / "candidate_claim_review_manifest.json",
            input_fn=lambda _: next(answers), output_fn=lambda _: None)
        path = self.data_root / "receipt.json"
        path.write_text(json.dumps(receipt), encoding="utf-8")
        checked = prepare_receipt_import(receipts=[path], database=self.evidence, run_id="fixture-review")
        prepare_receipt_import(receipts=[path], database=self.evidence, run_id="fixture-review", apply=True,
                               expected_payload_hash=checked["batch"]["payload_hash"])
        self.assertEqual(review_track(self.ledger, self.evidence, "c2", "web", apply=True)["status"], "REOPENED")
        self.assertEqual(track_status(), "open")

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
