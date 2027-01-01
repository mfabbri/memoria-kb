import io
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import caduti_fonti_report.memoria_cli_research_group as research_cli
from caduti_fonti_report.document_analysis import local_corpus, research_state
from caduti_fonti_report.document_analysis.research_integration import build_context_page, outcome_reference_tokens
from caduti_fonti_report.document_analysis.research_orchestrator import native_runner_executors
from caduti_fonti_report.memoria_cli import build_parser
from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class ResearchCycleEndToEndTests(unittest.TestCase):
    def test_host_mandate_uses_adaptive_public_queries_and_isolates_failed_track(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir(parents=True)
            evidence = root / "database" / "evidence.sqlite"
            evidence.parent.mkdir(parents=True)
            store = SQLiteEvidenceStore(evidence)
            store.init_schema()
            store.insert_source_document("isolated-fixture", SourceDocument(
                document_id="fixture:source-document", source_id="fixture-local",
                title="Purocielo local reference", access_date="2026-12-27",
                content_hash="fixture-content-sha256", metadata={"review_status": "unreviewed"},
            ))

            original = ("Continue the historical inquiry about Purocielo events in October 1944. "
                        "You may consult relevant publicly accessible sources up to two requests.")
            original_sha = __import__("hashlib").sha256(original.encode("utf-8")).hexdigest()
            contract = {
                "schema_version": 1,
                "original_mandate": original,
                "authorization_ref": "sha256:" + original_sha,
                "interpretation": {
                    "objective": "Purocielo",
                    "entities": {"people": [], "events": ["Purocielo events"],
                                 "places": ["Purocielo", "Ca' di Malanca"],
                                 "periods": ["October 1944"]},
                    "continuation": {"mode": "new", "parent_campaign_id": None},
                    "budget": {"status": "explicit", "max_external_requests": 2},
                    "sources": {"access": "public", "registry_source_ids": ["open_library", "internet_archive"]},
                    "source_permissions": {"open_library": ["search"], "internet_archive": ["search"]},
                    "restrictions": ["No authenticated access", "No claim promotion"],
                    "expected_results": ["Identify source records and unresolved gaps"],
                    "stop_conditions": ["Stop only after every eligible track has an assessed outcome"],
                },
            }
            contract_path = root / "host-mandate.json"
            response_path = root / "host-evaluation.json"
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            parser = build_parser()
            registry = REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"

            def invoke(response=None):
                argv = ["research", "run", "--host-mandate-json", str(contract_path),
                        "--database", str(ledger), "--source-registry", str(registry)]
                if response is not None:
                    response_path.write_text(json.dumps(response, ensure_ascii=False), encoding="utf-8")
                    argv.extend(["--evaluation-response-json", str(response_path)])
                args = parser.parse_args(argv)
                output = io.StringIO()
                with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                        redirect_stdout(output):
                    code = args.handler(args)
                return code, json.loads(output.getvalue())

            first_code, first = invoke()
            self.assertEqual(first_code, 0, first)
            self.assertEqual(first["status"], "EVALUATION_REQUIRED")
            self.assertEqual(first["evaluation_request"]["context"]["prior_knowledge"]["source_document_id"],
                             "fixture:source-document")
            self.assertEqual(first["evaluation_request"]["context"]["authorized_sources"],
                             ["open_library", "internet_archive"])

            tracks = [
                {"question": "Search an independent bibliographic catalogue for the local event",
                 "gaps": ["independent title and edition"], "priority": 90,
                 "rationale": "The local record has not identified an edition.",
                 "evidence_refs": ["source-document:fixture:source-document"]},
                {"question": "Check a second public catalogue for a contemporaneous title",
                 "gaps": ["independent catalogue coverage"], "priority": 80,
                 "rationale": "A second catalogue can test the first query.",
                 "evidence_refs": ["source-document:fixture:source-document"]},
                {"question": "Try an alternate title after the independent lookup",
                 "gaps": ["alternate title coverage"], "priority": 70,
                 "rationale": "A distinct query can cover a different catalogue title form.",
                 "evidence_refs": ["source-document:fixture:source-document"]},
            ]
            track_result_code, track_result = invoke({
                "schema_version": 1, "base_context_sha256": first["context_sha256"],
                "decision": "continue", "rationale": "Create two independent catalog tracks.",
                "actions": [], "track_proposals": tracks,
            })
            self.assertEqual(track_result_code, 0, track_result)
            track_ids = [item["track_id"] for item in track_result["last_increment"]["tracks"]]
            self.assertEqual(len(track_ids), 3)

            failed_calls, successful_calls = [], []

            def failed_open_library(_url):
                failed_calls.append("called")
                raise OSError("fixture transport failure")

            def successful_archive(_url):
                successful_calls.append("called")
                return {"response": {"numFound": 1,
                                      "docs": [{"identifier": "fixture-item", "title": "Purocielo"}]}}

            proposals = [
                {"track_id": track_ids[0], "capability": "search", "runner": "campaign-run",
                 "payload": {"authorized": True, "source_id": "open_library",
                             "queries": ["Ca di Malanca 36th Brigade October 1944"],
                             "max_requests": 1, "max_pages": 1},
                 "reason": "Adapt the catalogue query to the place and unit.", "priority": 90},
                {"track_id": track_ids[1], "capability": "search", "runner": "archive-title-search",
                 "payload": {"authorized": True, "source_id": "internet_archive",
                             "titles": ["Purocielo 9-13 October 1944"],
                             "max_requests": 1, "max_metadata_requests": 0},
                 "reason": "Check an independent title index.", "priority": 80},
                {"track_id": track_ids[2], "capability": "search", "runner": "archive-title-search",
                 "payload": {"authorized": True, "source_id": "internet_archive",
                             "titles": ["Ca di Malanca partisan history 1944"],
                             "max_requests": 1, "max_metadata_requests": 0},
                 "reason": "Use a distinct query only while the remaining budget permits.", "priority": 70},
            ]

            def native_factory(data_root, **kwargs):
                return native_runner_executors(
                    data_root, fetch_by_runner={"campaign-run": failed_open_library,
                                                "internet_archive": successful_archive}, **kwargs,
                )

            second_response_path = root / "host-actions.json"
            second_response_path.write_text(json.dumps({
                "schema_version": 1, "base_context_sha256": track_result["context_sha256"],
                "decision": "continue", "rationale": "Run both authorized catalogue tracks.",
                "actions": proposals,
            }), encoding="utf-8")
            action_args = parser.parse_args([
                "research", "run", "--host-mandate-json", str(contract_path),
                "--database", str(ledger), "--evaluation-response-json", str(second_response_path),
                "--source-registry", str(registry),
            ])
            action_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    patch.object(research_cli, "native_runner_executors", side_effect=native_factory), \
                    redirect_stdout(action_output):
                action_code = action_args.handler(action_args)
            self.assertEqual(action_code, 0, action_output.getvalue())
            action_result = json.loads(action_output.getvalue())
            outcomes = {item["track_id"]: item for item in action_result["last_increment"]["outcomes"]}
            self.assertEqual(len(failed_calls), 1)
            self.assertEqual(len(successful_calls), 1)
            self.assertEqual(outcomes[track_ids[0]]["status"], "FAILED")
            self.assertEqual(outcomes[track_ids[1]]["status"], "SUCCEEDED")
            self.assertEqual(outcomes[track_ids[2]]["status"], "BUDGET_EXHAUSTED")
            self.assertEqual(action_result["last_increment"]["budget_used"], 2)
            self.assertEqual(action_result["last_increment"]["budget_remaining"], 0)
            self.assertEqual(action_result["evaluation_request"]["context"]["previous_increment"]
                             ["outcomes"], action_result["last_increment"]["outcomes"])

            resumed_code, resumed = invoke()
            self.assertEqual(resumed_code, 0, resumed)
            self.assertEqual(resumed["evaluation_request"]["context"]["budget_remaining"], 0)
            self.assertEqual(research_state.audit(ledger, action_result["mandate_id"])
                             ["mandates"][0]["budget_used"], 2)
            self.assertEqual(len(failed_calls), 1)
            self.assertEqual(len(successful_calls), 1)

            invalid = invoke({
                "schema_version": 1, "base_context_sha256": resumed["context_sha256"],
                "decision": "continue", "rationale": "Try an unpermitted source.",
                "actions": [{"track_id": track_ids[0], "capability": "search", "runner": "google-books-search",
                             "payload": {"authorized": True, "source_id": "google_books",
                                         "queries": ["unapproved source"], "max_requests": 1},
                             "reason": "Must be rejected by the persisted source scope."}],
            })[1]
            self.assertIn(invalid["status"], {"EVALUATION_REQUIRED", "BLOCKED"})
            self.assertEqual(invalid["last_increment"]["outcomes"][0]["status"], "BLOCKED")
            self.assertEqual(invalid["last_increment"]["budget_used"], 2)
            self.assertEqual(len(failed_calls), 1)
            self.assertEqual(len(successful_calls), 1)

    def test_host_continuation_creates_child_mandate_without_budget_transfer(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir(parents=True)
            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger)},
            )
            research_state.create_mandate(
                ledger, mandate_id="parent-mandate", workspace_id=workspace["workspace_id"],
                objective_ref="Prior historical inquiry", consent_ref="prior-user-consent",
                scope={"allowed_runners": ["local-deduplicate"], "allowed_sources": []},
                budget_limit=40, actor="fixture-parent",
            )
            research_state.create_campaign(
                ledger, campaign_id="parent-campaign", mandate_id="parent-mandate",
                parent_campaign_id=None, config={"max_requests": 40}, max_attempts=40,
            )
            research_state.create_track(
                ledger, track_id="parent-open-track", campaign_id="parent-campaign",
                question="Locate the original event record", scope={"evidence_refs": ["fixture:source-document"]},
                gaps=["original page not checked"], priority=70,
            )
            original = "Esamina la comunità di Monte Battaglia nel 1945; il tetto è di sette richieste."
            digest = __import__("hashlib").sha256(original.encode("utf-8")).hexdigest()
            contract = {
                "schema_version": 1, "original_mandate": original, "authorization_ref": "sha256:" + digest,
                "interpretation": {
                    "objective": "Monte Battaglia community in 1945",
                    "entities": {"people": [], "events": ["community history"],
                                 "places": ["Monte Battaglia"], "periods": ["1945"]},
                    "continuation": {"mode": "from_campaign", "parent_campaign_id": "parent-campaign"},
                    "budget": {"status": "explicit", "max_external_requests": 7},
                    "sources": {"access": "public", "registry_source_ids": ["open_library"]},
                    "source_permissions": {"open_library": ["search"]},
                    "restrictions": [], "expected_results": ["Identify sources"],
                    "stop_conditions": ["Stop after eligible tracks are assessed"],
                },
            }
            mandate_file = root / "host-mandate.json"
            missing_parent_contract = json.loads(json.dumps(contract))
            missing_parent_contract["interpretation"]["continuation"]["parent_campaign_id"] = "missing-parent"
            mandate_file.write_text(json.dumps(missing_parent_contract, ensure_ascii=False), encoding="utf-8")
            blocked_args = build_parser().parse_args([
                "research", "run", "--host-mandate-json", str(mandate_file),
                "--database", str(ledger),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])
            blocked_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(blocked_output):
                self.assertEqual(blocked_args.handler(blocked_args), 2)
            self.assertEqual(json.loads(blocked_output.getvalue())["blockers"],
                             ["continuation_parent_unavailable"])
            self.assertNotIn("mandate:workspace-prompt-sha256:",
                             [item["mandate_id"] for item in research_state.audit(ledger)["mandates"]])
            mandate_file.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            args = build_parser().parse_args([
                "research", "run", "--host-mandate-json", str(mandate_file),
                "--database", str(ledger),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])
            output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), redirect_stdout(output):
                self.assertEqual(args.handler(args), 0)
            result = json.loads(output.getvalue())
            parent_context = result["evaluation_request"]["context"]["continuation_context"]
            self.assertEqual(parent_context["campaign_id"], "parent-campaign")
            self.assertEqual(parent_context["tracks"][0]["track_id"], "parent-open-track")
            self.assertIn("fixture:source-document", json.dumps(parent_context["tracks"][0]))
            self.assertEqual(result["evaluation_request"]["context"]["budget_remaining"], 7)
            proposal_file = root / "child-track-proposal.json"
            proposal_file.write_text(json.dumps({
                "schema_version": 1, "base_context_sha256": result["context_sha256"],
                "decision": "continue", "rationale": "Open a child inquiry under new consent.",
                "actions": [], "track_proposals": [{
                    "question": "Search the public catalog for the 1945 community record",
                    "gaps": ["public catalog reference"], "priority": 60,
                    "rationale": "The parent checkpoint identifies this unresolved source gap.",
                    "evidence_refs": ["fixture:source-document"],
                }],
            }), encoding="utf-8")
            proposal_args = build_parser().parse_args([
                "research", "run", "--host-mandate-json", str(mandate_file),
                "--evaluation-response-json", str(proposal_file), "--database", str(ledger),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])
            proposal_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(proposal_output):
                self.assertEqual(proposal_args.handler(proposal_args), 0)
            proposed = json.loads(proposal_output.getvalue())
            child_track_id = proposed["last_increment"]["tracks"][0]["track_id"]
            research_state.create_track(
                ledger, track_id="parent-updated-track", campaign_id="parent-campaign",
                question="Check an additional original page", scope={},
                gaps=["page reference"], priority=50,
            )
            action_file = root / "child-action.json"
            action_file.write_text(json.dumps({
                "schema_version": 1, "base_context_sha256": proposed["context_sha256"],
                "decision": "continue", "rationale": "Run one authorized child search.",
                "actions": [{"track_id": child_track_id, "capability": "search",
                             "runner": "campaign-run", "payload": {"authorized": True,
                                                                         "source_id": "open_library",
                                                                         "queries": ["Monte Battaglia 1945"],
                                                                         "max_requests": 1, "max_pages": 1},
                             "reason": "Resolve the carried-forward source gap.",
                             "priority": 60, "expected_gain": 0.6}],
            }), encoding="utf-8")
            stale_args = build_parser().parse_args([
                "research", "run", "--host-mandate-json", str(mandate_file),
                "--evaluation-response-json", str(action_file), "--database", str(ledger),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])
            stale_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(stale_output):
                self.assertEqual(stale_args.handler(stale_args), 2)
            self.assertEqual(json.loads(stale_output.getvalue())["status"], "STALE")
            refresh_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(refresh_output):
                self.assertEqual(args.handler(args), 0)
            refreshed = json.loads(refresh_output.getvalue())
            self.assertIn("parent-updated-track",
                          json.dumps(refreshed["evaluation_request"]["context"]["continuation_context"]))
            response = json.loads(action_file.read_text(encoding="utf-8"))
            response["base_context_sha256"] = refreshed["context_sha256"]
            action_file.write_text(json.dumps(response), encoding="utf-8")
            action_args = build_parser().parse_args([
                "research", "run", "--host-mandate-json", str(mandate_file),
                "--evaluation-response-json", str(action_file), "--database", str(ledger),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])

            def open_library(_url):
                return {"response": {"numFound": 1,
                                      "docs": [{"identifier": "child-fixture",
                                                "title": "Monte Battaglia record"}]}}

            action_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    patch.object(research_cli, "native_runner_executors",
                                 side_effect=lambda data_root: native_runner_executors(
                                     data_root, fetch_by_runner={"campaign-run": open_library})), \
                    redirect_stdout(action_output):
                self.assertEqual(action_args.handler(action_args), 0)
            action_result = json.loads(action_output.getvalue())
            self.assertNotEqual(action_result["last_increment"]["outcomes"][0]["status"], "BLOCKED", action_result)
            self.assertEqual(action_result["last_increment"]["budget_used"], 1)
            child_id = result["campaign_id"]
            self.assertNotEqual(child_id, "parent-campaign")
            with closing(sqlite3.connect(ledger)) as db:
                parent = db.execute("SELECT parent_campaign_id FROM rcp_campaigns WHERE campaign_id=?",
                                    (child_id,)).fetchone()[0]
            self.assertEqual(parent, "parent-campaign")
            parent_audit = research_state.audit(ledger, "parent-mandate")["mandates"][0]
            child_audit = research_state.audit(ledger, result["mandate_id"])["mandates"][0]
            self.assertEqual(parent_audit["budget_limit"], 40)
            self.assertEqual(child_audit["budget_limit"], 7)
            self.assertEqual(child_audit["budget_used"], 1)
            self.assertEqual(research_state.resume_campaign(ledger, "parent-campaign")["status"], "CREATED")

    def test_research_run_validates_local_corpus_against_the_bound_store_before_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir(parents=True)
            evidence = root / "database" / "evidence.sqlite"
            evidence.parent.mkdir(parents=True)
            SQLiteEvidenceStore(evidence).init_schema()
            processed = root / "documenti_processati"
            processed.mkdir()
            text = "Purocielo Dino Andreoli local fixture"
            (processed / "fixture.text.json").write_text(json.dumps({
                "@type": "ProcessedDocumentText", "source_document_id": "fixture:andreoli",
                "transcription_method": "fixture_ocr_unreviewed", "text": text,
                "text_sha256": __import__("hashlib").sha256(text.encode()).hexdigest(),
                "review_status": "unreviewed",
            }), encoding="utf-8")
            (root / "risultati").mkdir(exist_ok=True)
            index = root / "derived_indexes" / "ocr-search.sqlite"
            index.parent.mkdir()
            local_corpus.update(root, index)

            research_state.initialize(ledger, create=True)
            research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger), "evidence_store_database": str(evidence)},
            )
            prompt = "Prosegui la ricerca documentale su Purocielo. Budget: 0 richieste esterne."
            started = research_cli._ensure_prompt_campaign(
                root, ledger, objective="Purocielo", budget=0, prompt=prompt,
            )
            campaign_id = started["campaign_id"]
            research_state.create_track(ledger, track_id="t-local-corpus-run", campaign_id=campaign_id,
                                        question="Dino Andreoli", scope={}, gaps=[], priority=1)
            proposal = {"track_id": "t-local-corpus-run", "capability": "local-corpus-research",
                        "runner": "local-corpus-research",
                        "payload": {"goal": "Dino Andreoli", "variants": [], "limit": 5,
                                    "index_fingerprint": local_corpus.inventory(index)["fingerprint"]},
                        "reason": "Check the local Andreoli document", "priority": 1, "expected_gain": 0.5}
            proposal_file = root / "proposal.json"
            proposal_file.write_text(json.dumps({
                "base_context_sha256": build_context_page(ledger, campaign_id)["context_sha256"],
                "actions": [proposal],
            }), encoding="utf-8")
            args = build_parser().parse_args([
                "research", "run", "--prompt", prompt, "--database", str(ledger),
                "--campaign-id", campaign_id, "--proposals-json", str(proposal_file),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])
            output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), redirect_stdout(output):
                self.assertEqual(args.handler(args), 0, output.getvalue())
            result = json.loads(output.getvalue())
            self.assertEqual(result["proposal_validation"]["actions"][0]["status"], "READY")
            self.assertEqual(result["outcomes"][0]["status"], "SUCCEEDED")
            self.assertEqual(result["outcomes"][0]["budget_charged"], 0)

    def test_research_cycle_passes_bound_evidence_store_to_local_corpus_runner(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir(parents=True)
            evidence = root / "database" / "evidence.sqlite"
            evidence.parent.mkdir(parents=True)
            store = SQLiteEvidenceStore(evidence)
            store.init_schema()
            store.insert_source_document("fixture", SourceDocument(
                document_id="fixture:corpus-source", source_id="fixture-local",
                title="Purocielo local", access_date="2026-12-27", content_hash="fixture-content",
            ))
            (root / "documenti_processati").mkdir()
            text = "Purocielo local corpus evidence"
            (root / "documenti_processati" / "fixture.text.json").write_text(json.dumps({
                "@type": "ProcessedDocumentText", "source_document_id": "fixture:corpus-source",
                "transcription_method": "fixture_ocr_unreviewed", "text": text,
                "text_sha256": __import__("hashlib").sha256(text.encode()).hexdigest(),
                "review_status": "unreviewed",
            }), encoding="utf-8")
            (root / "risultati").mkdir(exist_ok=True)
            index = root / "derived_indexes" / "ocr-search.sqlite"
            index.parent.mkdir()
            local_corpus.update(root, index)

            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger), "evidence_store_database": str(evidence)},
            )
            memory = {"database": str(evidence), "workspace_root": str(root),
                      "local_corpus_index": str(index)}
            research_state.create_mandate(
                ledger, mandate_id="m-local-corpus-cli", workspace_id=workspace["workspace_id"],
                objective_ref="Purocielo", consent_ref="fixture-consent",
                scope={"allowed_runners": ["local-corpus-research"], "allowed_sources": [],
                       "memory": {"database": str(evidence), "local_corpus_index": str(index),
                                  "workspace_root": str(root)}},
                budget_limit=0, actor="fixture",
            )
            research_state.create_campaign(
                ledger, campaign_id="c-local-corpus-cli", mandate_id="m-local-corpus-cli",
                parent_campaign_id=None, config={"max_requests": 0, "memory": memory}, max_attempts=0,
            )
            research_state.create_track(ledger, track_id="t-local-corpus-cli", campaign_id="c-local-corpus-cli",
                                        question="Purocielo", scope={}, gaps=[], priority=1)
            proposal_file = root / "proposals.json"
            proposal_file.write_text(json.dumps([{
                "track_id": "t-local-corpus-cli", "capability": "local-corpus-research",
                "runner": "local-corpus-research", "payload": {"goal": "Purocielo", "variants": []},
            }]), encoding="utf-8")
            args = build_parser().parse_args([
                "research", "cycle", "--database", str(ledger), "--campaign-id", "c-local-corpus-cli",
                "--proposals-json", str(proposal_file), "--source-registry",
                str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"), "--apply",
            ])
            output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), redirect_stdout(output):
                self.assertEqual(args.handler(args), 0, output.getvalue())
            result = json.loads(output.getvalue())
            self.assertEqual(result["outcomes"][0]["status"], "SUCCEEDED")
            self.assertEqual(result["outcomes"][0]["budget_charged"], 0)
            self.assertGreater(result["outcomes"][0]["result"]["hit_count"], 0)

    def test_prompt_mandate_identity_binds_exact_consent_and_workspace(self):
        prompt = "Prosegui la ricerca storica su Purocielo. Budget: 40 richieste esterne."
        first = research_cli._prompt_consent_identity("workspace-a", prompt)
        self.assertEqual(first, research_cli._prompt_consent_identity("workspace-a", prompt))
        self.assertNotEqual(first[2], research_cli._prompt_consent_identity("workspace-b", prompt)[2])
        self.assertNotEqual(first[2], research_cli._prompt_consent_identity("workspace-a", prompt + " ")[2])

    def test_new_prompt_mandate_persists_workspace_bound_local_corpus_scope(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir(parents=True)
            evidence = root / "database" / "evidence.sqlite"
            evidence.parent.mkdir(parents=True)
            SQLiteEvidenceStore(evidence).init_schema()
            research_state.initialize(ledger, create=True)
            research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger), "evidence_store_database": str(evidence)},
            )
            prompt = "Prosegui la ricerca storica su Purocielo. Budget: 0 richieste esterne."
            result = research_cli._ensure_prompt_campaign(
                root, ledger, objective="Purocielo", budget=0, prompt=prompt,
            )
            self.assertEqual(result["status"], "CREATED")
            with closing(sqlite3.connect(ledger)) as db:
                scope = json.loads(db.execute("SELECT payload_json FROM rcp_mandates").fetchone()[0])["scope"]
                campaign_config = json.loads(db.execute(
                    "SELECT payload FROM campaign_mandates WHERE campaign_id=?", (result["campaign_id"],)
                ).fetchone()[0])
            self.assertIn("local-corpus-research", scope["allowed_runners"])
            self.assertEqual(scope["memory"]["database"], str(evidence.resolve()))
            self.assertEqual(scope["memory"]["workspace_root"], str(root.resolve()))
            self.assertEqual(scope["memory"]["local_corpus_index"],
                             str((root / "derived_indexes" / "ocr-search.sqlite").resolve()))
            self.assertEqual(campaign_config["memory"], scope["memory"])

    def test_existing_prompt_mandate_is_resumed_without_budget_reset(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir()
            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger)},
            )
            prompt = "Prosegui la ricerca storica su Purocielo. Budget: 4 richieste esterne."
            objective = "Purocielo"
            prompt_sha, consent_ref, _ = research_cli._prompt_consent_identity(
                workspace["workspace_id"], prompt
            )
            previous_id = "mandate:prompt-sha256:" + prompt_sha[:32]
            previous_scope = research_cli._prompt_consent_scope(objective, prompt)
            previous_scope["historical_query_provenance"] = {}
            research_state.create_mandate(
                ledger, mandate_id=previous_id, workspace_id=workspace["workspace_id"],
                objective_ref=objective, consent_ref=consent_ref,
                scope=previous_scope,
                budget_limit=4, actor="prior-prompt-fixture",
            )
            research_state.create_campaign(
                ledger, campaign_id="existing-prompt-campaign", mandate_id=previous_id,
                parent_campaign_id=None, config={"max_requests": 4}, max_attempts=4,
            )

            resumed = research_cli._ensure_prompt_campaign(
                root, ledger, objective=objective, budget=4, prompt=prompt
            )

            self.assertEqual(resumed["campaign_id"], "existing-prompt-campaign")
            self.assertEqual(resumed["mandate_id"], previous_id)
            self.assertEqual(research_state.audit(ledger, previous_id)["mandates"][0]["budget_used"], 0)
            with closing(sqlite3.connect(ledger)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_mandates").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_campaigns").fetchone()[0], 1)

    def test_existing_cycle_apply_does_not_dispatch_external_actions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir()
            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger)},
            )
            research_state.create_mandate(
                ledger, mandate_id="m-local-cycle", workspace_id=workspace["workspace_id"],
                objective_ref="Purocielo", consent_ref="exact-test-consent",
                scope={"allowed_runners": ["campaign-run"], "allowed_sources": ["open_library"],
                       "manual_queries": {"open_library": ["Purocielo"]}},
                budget_limit=2, actor="test",
            )
            research_state.create_campaign(
                ledger, campaign_id="c-local-cycle", mandate_id="m-local-cycle", parent_campaign_id=None,
                config={"max_requests": 2}, max_attempts=2,
            )
            research_state.create_track(
                ledger, track_id="t-local-cycle", campaign_id="c-local-cycle", question="Purocielo",
                scope={}, gaps=[], priority=1,
            )
            proposals = root / "proposals.json"
            proposals.write_text(json.dumps([{
                "track_id": "t-local-cycle", "capability": "search", "runner": "campaign-run",
                "payload": {"authorized": True, "source_id": "open_library", "queries": ["Purocielo"],
                            "max_requests": 1, "max_pages": 1}, "reason": "legacy preview boundary",
            }]), encoding="utf-8")
            args = build_parser().parse_args([
                "research", "cycle", "--database", str(ledger), "--campaign-id", "c-local-cycle",
                "--proposals-json", str(proposals), "--source-registry",
                str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"), "--apply",
            ])
            output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(output):
                self.assertEqual(args.handler(args), 0, output.getvalue())
            result = json.loads(output.getvalue())
            self.assertEqual(result["outcomes"][0]["status"], "READY")
            self.assertFalse(result["outcomes"][0]["dispatch_allowed"])
            self.assertEqual(research_state.audit(ledger, "m-local-cycle")["mandates"][0]["budget_used"], 0)
            with closing(sqlite3.connect(ledger)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_budget_reservations").fetchone()[0], 0)

    def test_minimal_prompt_drives_dynamic_incremental_research_to_completion(self):
        """The host answers each model request from current state; actions are not pre-seeded."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir(parents=True)
            evidence = root / "database" / "evidence.sqlite"
            evidence.parent.mkdir(parents=True)
            store = SQLiteEvidenceStore(evidence)
            store.init_schema()
            store.insert_source_document("isolated-fixture", SourceDocument(
                document_id="fixture:source-document", source_id="fixture-local",
                title="Purocielo local reference", access_date="2026-12-27",
                content_hash="fixture-content-sha256", metadata={"review_status": "reviewed"},
            ))
            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger),
                         "evidence_store_database": str(evidence)},
            )
            old_mandates = (
                ("R23", 38, {"allowed_sources": ["open_library"],
                             "allowed_runners": ["campaign-run"],
                             "manual_queries": {"open_library": ["Purocielo 1944"]}}),
                ("R24", 40, {"allowed_sources": ["internet_archive"],
                             "allowed_runners": ["archive-title-search"],
                             "manual_queries": {"internet_archive": ["Purocielo village"]}}),
                ("legacy-mandate:prior-purocielo", 40,
                 {"allowed_sources": ["open_library"], "allowed_runners": ["campaign-run"],
                  "manual_queries": {"open_library": ["Purocielo legacy query"]}}),
            )
            for mandate_id, historical_budget, historical_scope in old_mandates:
                research_state.import_legacy_mandate_offline(
                    ledger, mandate_id=mandate_id, workspace_id=workspace["workspace_id"],
                    objective_ref="Purocielo historical campaign", consent_ref=f"legacy:{mandate_id}",
                    consent_provenance={"source_file": f"isolated:{mandate_id}", "sha256": mandate_id.lower()},
                    scope=historical_scope,
                    budget_limit=historical_budget, actor="isolated-historical-fixture",
                )
            research_state.create_mandate(
                ledger, mandate_id="unrelated-active-mandate", workspace_id=workspace["workspace_id"],
                objective_ref="Different historical objective", consent_ref="different-active-consent",
                scope={"allowed_runners": ["local-deduplicate"], "allowed_sources": []},
                budget_limit=7, actor="isolated-active-fixture",
            )
            research_state.create_campaign(
                ledger, campaign_id="adopted-unrelated-campaign", mandate_id="unrelated-active-mandate",
                parent_campaign_id=None, config={"max_requests": 7}, max_attempts=7,
            )
            with closing(sqlite3.connect(ledger)) as db:
                db.execute("INSERT INTO rcp_legacy_adoptions VALUES (?,?,?,?,?,?,?)",
                           ("adopted-unrelated-campaign", "unrelated-active-mandate", 1,
                            "fixture-adoption-audit-sha", "isolated-fixture", "different-active-consent",
                            "2026-12-28T00:00:00Z"))
                db.commit()
            prompt = "Prosegui la ricerca storica su Purocielo. Budget: 40 richieste esterne."
            parser = build_parser()
            before_preview = ledger.read_bytes()
            preview_args = parser.parse_args(["research", "run", "--prompt", prompt, "--preview"])
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(io.StringIO()) as preview_output:
                self.assertEqual(preview_args.handler(preview_args), 0)
                preview = json.loads(preview_output.getvalue())
            self.assertEqual(ledger.read_bytes(), before_preview)
            self.assertFalse(preview["writes"])
            self.assertEqual(preview["evaluation_request"]["context"]["objective"], "Purocielo")
            args = parser.parse_args(["research", "run", "--prompt", prompt])
            outputs = []
            model_responses = []
            native_calls = []
            response_number = 0

            def invoke(current_args):
                output = io.StringIO()
                with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                        redirect_stdout(output):
                    code = current_args.handler(current_args)
                outputs.append((code, json.loads(output.getvalue())))
                return outputs[-1][1]

            # First invocation is only the user prompt. It should produce a minimal,
            # context-bound evaluation request rather than requiring a prebuilt campaign.
            first = invoke(args)
            self.assertEqual(first["status"], "EVALUATION_REQUIRED", first)
            self.assertIn("context", first["evaluation_request"])
            self.assertEqual(first["evaluation_request"]["context"]["objective"], "Purocielo")
            self.assertEqual(first["evaluation_request"]["context"]["prior_knowledge"]["source_document_id"],
                             "fixture:source-document")
            self.assertEqual(first["evaluation_request"]["context"]["authorized_queries"]["open_library"],
                             ["Purocielo"])
            self.assertEqual(first["evaluation_request"]["context"]["authorized_queries"]["internet_archive"],
                             ["Purocielo"])

            # A controlled host/model responder creates the next action from each current
            # request. Negative Open Library evidence selects Internet Archive next.
            while response_number < 5:
                request = outputs[-1][1]["evaluation_request"]
                context = request["context"]
                previous = context.get("previous_increment", {}).get("outcomes", [])
                tracks = context.get("tracks", [])
                track_id = next((item["track_id"] for item in tracks
                                 if item.get("status") in {"open", "ready"}), None)
                decision = "continue"
                rationale = "continue while an independent useful action remains"
                if not previous:
                    runner = "local-evidence-document"
                    source = None
                    payload = {"source_document_id": "fixture:source-document"}
                elif any(item.get("runner") == "local-evidence-document" and item.get("status") == "SUCCEEDED"
                         for item in previous):
                    runner = "campaign-run"
                    source = "open_library"
                    query = context["authorized_queries"][source][0]
                    payload = {"authorized": True, "source_id": source, "queries": [query],
                               "max_requests": 1, "max_pages": 1}
                elif any(item.get("runner") == "campaign-run" and item.get("status") == "NO_RESULT"
                         for item in previous):
                    runner = "archive-title-search"
                    source = "internet_archive"
                    query = context["authorized_queries"][source][0]
                    payload = {"authorized": True, "source_id": source, "titles": [query],
                               "max_requests": 1, "max_metadata_requests": 0}
                elif any(item.get("runner") == "local-deduplicate" and item.get("status") == "SUCCEEDED"
                         for item in previous):
                    decision = "stop"
                    rationale = "the controlled source comparison and local duplicate check are complete"
                    runner = source = None
                    payload = None
                elif any(item.get("runner") == "archive-title-search" and item.get("status") == "SUCCEEDED"
                         for item in previous):
                    runner = "local-deduplicate"
                    source = None
                    payload = {"items": ["purocielo-fixture"]}
                else:
                    break
                if decision == "continue" and track_id is None:
                    break
                action = ({"track_id": track_id,
                           "capability": runner if runner == "local-evidence-document" else
                           "local-deduplicate" if source is None else "search",
                           "runner": runner, "payload": payload,
                           "reason": "controlled hypothesis derived from current checkpoint",
                           "priority": 10 - response_number, "expected_gain": 0.8}
                          if decision == "continue" else None)
                if action:
                    model_responses.append(action)
                response_number += 1
                response_file = root / f"host-response-{response_number}.json"
                response_file.write_text(json.dumps({
                    "base_context_sha256": request["context_sha256"], "decision": decision,
                    "rationale": rationale, "actions": [action] if action else [],
                }), encoding="utf-8")
                next_args = parser.parse_args([
                    "research", "run", "--prompt", prompt,
                    "--evaluation-response-json", str(response_file),
                ])

                def controlled_executors(data_root):
                    def open_library(_url):
                        native_calls.append("open_library")
                        return {"docs": []}

                    def internet_archive(_url):
                        native_calls.append("internet_archive")
                        return {"response": {"numFound": 1,
                                              "docs": [{"identifier": "purocielo-controlled",
                                                        "title": "Purocielo"}]}}

                    return native_runner_executors(
                        data_root, fetch_by_runner={"campaign-run": open_library,
                                                    "internet_archive": internet_archive},
                    )

                with patch.object(research_cli, "native_runner_executors", side_effect=controlled_executors):
                    output = io.StringIO()
                    with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                            redirect_stdout(output):
                        code = next_args.handler(next_args)
                    result = json.loads(output.getvalue())
                outputs.append((code, result))
                if decision == "continue":
                    replay_output = io.StringIO()
                    with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                            redirect_stdout(replay_output):
                        replay_code = next_args.handler(next_args)
                    replay = json.loads(replay_output.getvalue())
                    self.assertEqual(replay_code, 2)
                    self.assertEqual(replay["status"], "STALE")
                if result.get("status") != "EVALUATION_REQUIRED":
                    break

            self.assertGreaterEqual(response_number, 3)
            self.assertEqual(native_calls[:2], ["open_library", "internet_archive"])
            self.assertEqual(len(model_responses), 4)
            self.assertEqual(model_responses[1]["payload"]["queries"], ["Purocielo"])
            self.assertEqual(model_responses[2]["payload"]["titles"], ["Purocielo"])
            increment_runners = [outputs[index][1]["last_increment"]["outcomes"][0]["runner"]
                                 for index in range(1, 5)]
            self.assertEqual(increment_runners,
                             ["local-evidence-document", "campaign-run", "archive-title-search",
                              "local-deduplicate"])
            mandates = research_state.audit(ledger)["mandates"]
            self.assertEqual(len(mandates), 5)
            mandate = next(item for item in mandates
                           if item["mandate_id"].startswith("mandate:workspace-prompt-sha256:"))
            self.assertEqual(mandate["budget_limit"], 40)
            self.assertEqual(mandate["budget_used"], 2)
            self.assertEqual(mandate["budget_remaining"], 38)
            resumed = research_state.resume_latest_campaign(ledger)
            self.assertGreaterEqual(resumed["checkpoint"]["version"], response_number)
            self.assertEqual(resumed["checkpoint"]["payload"]["budget_remaining"], 38)
            self.assertEqual(outputs[-1][1]["status"], "BLOCKED", outputs[-1][1])
            # Searches open no review wait: this stop fails only because it assesses no track.
            self.assertEqual(outputs[-1][1]["blockers"], ["track_assessment_evidence_unresolved"])
            stopped_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(stopped_output):
                self.assertEqual(args.handler(args), 0)
            self.assertEqual(json.loads(stopped_output.getvalue())["status"], "EVALUATION_REQUIRED")
            self.assertEqual(research_state.resume_campaign(ledger, resumed["campaign_id"])
                             ["checkpoint"]["version"], resumed["checkpoint"]["version"])
            with closing(sqlite3.connect(ledger)) as db:
                track_statuses = {row[0]: row[1] for row in db.execute(
                    "SELECT track_id,status FROM rcp_tracks")}
                historical = dict(db.execute("SELECT mandate_id,status FROM rcp_mandates "
                                              "WHERE mandate_id IN ('R23','R24','legacy-mandate:prior-purocielo',"
                                              "'unrelated-active-mandate')"))
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_campaigns").fetchone()[0], 2)
                adopted_record = db.execute(
                    "SELECT campaign_id,mandate_id,charged_cost,audit_sha256,actor,consent_ref "
                    "FROM rcp_legacy_adoptions WHERE campaign_id='adopted-unrelated-campaign'"
                ).fetchone()
            self.assertEqual(historical, {"R23": "paused", "R24": "paused",
                                          "legacy-mandate:prior-purocielo": "paused",
                                          "unrelated-active-mandate": "active"})
            self.assertEqual(adopted_record, ("adopted-unrelated-campaign", "unrelated-active-mandate", 1,
                                              "fixture-adoption-audit-sha", "isolated-fixture",
                                              "different-active-consent"))
            audited_mandates = {item["mandate_id"]: item for item in research_state.audit(ledger)["mandates"]}
            self.assertEqual(audited_mandates["R23"]["budget_limit"], 38)
            self.assertEqual(audited_mandates["R24"]["budget_limit"], 40)
            self.assertEqual(audited_mandates["R23"]["budget_used"], 0)
            self.assertEqual(audited_mandates["R24"]["budget_used"], 0)
            self.assertEqual(audited_mandates["legacy-mandate:prior-purocielo"]["budget_used"], 0)
            self.assertEqual(audited_mandates["unrelated-active-mandate"]["budget_used"], 1)
            self.assertNotIn("awaiting_review", track_statuses.values())
            # The final stop was rejected, so successful actions must not have closed any track.
            self.assertNotIn("resolved", track_statuses.values())

    def test_run_with_different_consent_creates_independent_mandate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            results = root / "risultati"
            results.mkdir()
            ledger = results / "research-state.sqlite"
            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger)},
            )
            research_state.create_mandate(
                ledger, mandate_id="m-persisted-start", workspace_id=workspace["workspace_id"],
                objective_ref="Purocielo", consent_ref="existing-consent-ref",
                scope={"allowed_runners": ["local-deduplicate"], "allowed_sources": []},
                budget_limit=2, actor="prior-authorized-session",
            )
            actions_file = root / "actions.json"
            actions_file.write_text(json.dumps({"actions": []}), encoding="utf-8")
            args = build_parser().parse_args([
                "research", "run", "--prompt",
                "Prosegui la ricerca storica su Purocielo. Budget: 2 richieste esterne.",
                "--proposals-json", str(actions_file),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])
            output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), redirect_stdout(output):
                self.assertEqual(args.handler(args), 0, output.getvalue())
            result = json.loads(output.getvalue())
            self.assertEqual(result["outcomes"], [])
            self.assertEqual(research_state.audit(ledger, "m-persisted-start")["mandates"][0]["budget_remaining"], 2)
            resumed = research_state.resume_latest_campaign(ledger)
            self.assertNotEqual(resumed["mandate_id"], "m-persisted-start")
            self.assertEqual(len(resumed["checkpoint"]["payload"]["outcomes"]), 0)
            with closing(sqlite3.connect(ledger)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_mandates").fetchone()[0], 2)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_campaigns").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_tracks").fetchone()[0], 3)
                persisted = db.execute("SELECT status,budget_limit FROM rcp_mandates "
                                       "WHERE mandate_id='m-persisted-start'").fetchone()
            self.assertEqual(persisted, ("active", 2))

    def test_adopted_legacy_campaign_is_protected_by_adoption_record(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir()
            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger)},
            )
            research_state.create_mandate(
                ledger, mandate_id="legacy-imported-mandate", workspace_id=workspace["workspace_id"],
                objective_ref="Purocielo", consent_ref="legacy-consent",
                scope={"allowed_runners": ["local-deduplicate"], "allowed_sources": []},
                budget_limit=4, actor="legacy-fixture",
            )
            research_state.create_campaign(
                ledger, campaign_id="legacy-imported-campaign", mandate_id="legacy-imported-mandate",
                parent_campaign_id=None, config={"max_requests": 4}, max_attempts=4,
            )
            with closing(sqlite3.connect(ledger)) as db:
                db.execute("INSERT INTO rcp_legacy_adoptions VALUES (?,?,?,?,?,?,?)",
                           ("legacy-imported-campaign", "legacy-imported-mandate", 1,
                            "fixture-audit-sha", "fixture-actor", "legacy-consent", "2026-12-28T00:00:00Z"))
                db.commit()
            args = build_parser().parse_args([
                "research", "run", "--prompt",
                "Prosegui la ricerca storica su Purocielo. Budget: 4 richieste esterne.",
                "--campaign-id", "legacy-imported-campaign",
            ])
            output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    redirect_stdout(output):
                self.assertEqual(args.handler(args), 2)
            result = json.loads(output.getvalue())
            self.assertEqual(result["blockers"], ["legacy_adopted_campaign_not_resumable"])
            with closing(sqlite3.connect(ledger)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_budget_reservations").fetchone()[0], 0)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_campaigns").fetchone()[0], 1)

    def test_minimal_prompt_entry_runs_controlled_native_cycle_and_resumes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            ledger = root / "risultati" / "research-state.sqlite"
            ledger.parent.mkdir()
            evidence = root / "database" / "evidence.sqlite"
            evidence.parent.mkdir()
            research_state.initialize(ledger, create=True)
            workspace = research_state.register_workspace(
                ledger, provider="local", workspace_ref=str(root),
                binding={"research_state_database": str(ledger), "evidence_store_database": str(evidence)},
            )
            sources = ["open_library", "internet_archive"]
            exact_query = "Purocielo"
            research_state.create_mandate(
                ledger, mandate_id="m-purocielo", workspace_id=workspace["workspace_id"],
                objective_ref="Purocielo", consent_ref="prompt:controlled-e2e",
                scope={"allowed_runners": ["campaign-run", "archive-title-search",
                                            "local-evidence-document", "local-deduplicate"],
                       "allowed_sources": sources,
                       "manual_queries": {source: [exact_query] for source in sources}},
                budget_limit=40, actor="test-control-plane",
            )
            research_state.create_campaign(
                ledger, campaign_id="c-purocielo", mandate_id="m-purocielo", parent_campaign_id=None,
                config={"objective": "Purocielo", "max_requests": 40}, max_attempts=40,
            )
            for track in ("local-memory", "open-library", "internet-archive", "invalid-payload", "manual-denied"):
                research_state.create_track(
                    ledger, track_id=track, campaign_id="c-purocielo", question=track,
                    scope={}, gaps=[], priority=1,
                )
            research_state.append_checkpoint(
                ledger, "c-purocielo",
                {"outcomes": [{"track_id": "local-memory", "status": "previously_retrieved"}],
                 "budget_remaining": 40, "next_action": "compare catalogues"}, expected_version=0,
            )

            store = SQLiteEvidenceStore(evidence)
            store.init_schema()
            store.insert_source_document("isolated-fixture", SourceDocument(
                document_id="fixture:source-document", source_id="fixture-local",
                title="Purocielo local reference", access_date="2026-12-27",
                content_hash="fixture-content-sha256", metadata={"review_status": "unreviewed"},
            ))

            proposals = [
                {"track_id": "open-library", "capability": "search", "runner": "campaign-run",
                 "payload": {"authorized": True, "source_id": "open_library", "queries": [exact_query],
                             "max_requests": 1, "max_pages": 1},
                 "priority": 4, "attempt_id": "open-library-1", "reason": "first catalogue hypothesis"},
                {"track_id": "open-library", "capability": "search", "runner": "campaign-run",
                 "payload": {"authorized": True, "source_id": "open_library", "queries": [exact_query],
                             "max_requests": 1, "max_pages": 1},
                 "priority": 1, "attempt_id": "open-library-duplicate", "reason": "duplicate hypothesis"},
                {"track_id": "internet-archive", "capability": "search", "runner": "archive-title-search",
                 "payload": {"authorized": True, "source_id": "internet_archive", "titles": [exact_query],
                             "max_requests": 1, "max_metadata_requests": 0},
                 "priority": 3, "attempt_id": "internet-archive-1", "reason": "independent catalogue comparison"},
                {"track_id": "local-memory", "capability": "local-evidence-document",
                 "runner": "local-evidence-document", "payload": {"source_document_id": "fixture:source-document"},
                 "priority": 2, "reason": "retrieve registered prior knowledge"},
                {"track_id": "invalid-payload", "capability": "search", "runner": "archive-title-search",
                 "payload": {"authorized": True, "source_id": "internet_archive", "titles": [exact_query],
                             "max_requests": 0, "max_metadata_requests": 0},
                 "priority": 1, "reason": "must fail before reservation"},
                {"track_id": "manual-denied", "capability": "search", "runner": "archive-title-search",
                 "payload": {"authorized": True, "source_id": "internet_archive", "titles": ["different query"],
                             "max_requests": 1, "max_metadata_requests": 0},
                 "priority": 0, "reason": "manual_only query is outside persisted consent"},
            ]
            proposal_file = root / "structured-actions.json"
            prior_context = build_context_page(ledger, "c-purocielo")
            proposal_file.write_text(json.dumps({"base_context_sha256": prior_context["context_sha256"],
                                                 "actions": proposals}), encoding="utf-8")
            open_library_calls = []
            archive_calls = []

            def open_library_fetch(_url):
                open_library_calls.append("called")
                return {"docs": []}

            def archive_fetch(_url):
                archive_calls.append("called")
                return {"response": {"numFound": 1,
                                      "docs": [{"identifier": "purocielo-fixture", "title": "Purocielo"}]}}

            parser = build_parser()
            args = parser.parse_args([
                "research", "run", "--prompt",
                "Prosegui la ricerca storica su Purocielo. Budget: 40 richieste esterne.",
                "--campaign-id", "c-purocielo",
                "--proposals-json", str(proposal_file),
                "--source-registry", str(REPOSITORY_ROOT / "memoria-sources/registry/camalanca_fonti.yaml"),
            ])
            output = io.StringIO()
            def native_factory(data_root):
                return native_runner_executors(
                    data_root, fetch_by_runner={"campaign-run": open_library_fetch,
                                                "internet_archive": archive_fetch},
                )
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    patch.object(research_cli, "native_runner_executors", side_effect=native_factory), \
                    redirect_stdout(output):
                self.assertEqual(args.handler(args), 0, output.getvalue())
            result = json.loads(output.getvalue())
            self.assertEqual(len(open_library_calls), 1)
            self.assertEqual(len(archive_calls), 1, output.getvalue())
            outcomes = {item["track_id"]: item for item in result["outcomes"]}
            self.assertEqual(outcomes["open-library"]["status"], "NO_RESULT")
            self.assertEqual(outcomes["internet-archive"]["status"], "SUCCEEDED")
            self.assertEqual(outcomes["local-memory"]["status"], "SUCCEEDED")
            self.assertEqual(outcomes["invalid-payload"]["blockers"], ["invalid_runner_payload"])
            self.assertEqual(outcomes["manual-denied"]["blockers"], ["manual_query_authorization_required"])
            self.assertEqual(result["budget_used"], 2)
            self.assertEqual(result["budget_remaining"], 38)
            self.assertEqual(result["proposal_validation"]["status"], "VALIDATED_FOR_REVIEW")
            self.assertEqual(research_state.audit(ledger, "m-purocielo")["mandates"][0]["budget_used"], 2)
            self.assertTrue(outcomes["internet-archive"]["result"]["artifact_sha256"])
            with closing(sqlite3.connect(ledger)) as db:
                reservations = db.execute(
                    "SELECT runner,status,cost_charged FROM rcp_budget_reservations ORDER BY created_at,reservation_id"
                ).fetchall()
                checkpoints = [json.loads(row[0]) for row in db.execute(
                    "SELECT payload_json FROM rcp_checkpoints WHERE campaign_id='c-purocielo' ORDER BY version"
                )]
            self.assertEqual(len(reservations), 2)
            self.assertTrue(all(row[2] == 1 for row in reservations))
            self.assertEqual([item.get("increment_kind") for item in checkpoints[1:4]],
                             ["network_attempt", "network_attempt", "offline_action"])

            resumed = research_state.resume_campaign(ledger, "c-purocielo")
            self.assertEqual(resumed["checkpoint"]["version"], 5)
            self.assertEqual(resumed["checkpoint"]["payload"]["budget_remaining"], 38)
            self.assertEqual(research_state.audit(ledger, "m-purocielo")["mandates"][0]["budget_remaining"], 38)
            context = build_context_page(ledger, "c-purocielo")
            self.assertEqual(context["previous_increment"]["checkpoint_version"], 5)
            self.assertEqual(context["previous_increment"]["budget_remaining"], 38)
            self.assertEqual(context["previous_increment"]["outcomes"], resumed["checkpoint"]["payload"]["outcomes"])
            with closing(sqlite3.connect(ledger)) as db:
                track_states = dict(db.execute("SELECT track_id,status FROM rcp_tracks"))
            self.assertEqual(track_states["internet-archive"], "open")
            search_refs = set()
            for outcome in context["previous_increment"]["outcomes"]:
                if outcome["track_id"] == "internet-archive":
                    search_refs |= outcome_reference_tokens(outcome)
            self.assertTrue([ref for ref in search_refs if ref.startswith("record:")], sorted(search_refs))
            self.assertEqual(track_states["local-memory"], "awaiting_review")

            proposal_file.write_text(json.dumps({"base_context_sha256": context["context_sha256"],
                                                 "actions": proposals}), encoding="utf-8")

            replay_output = io.StringIO()
            with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                    patch.object(research_cli, "native_runner_executors", side_effect=native_factory), \
                    redirect_stdout(replay_output):
                self.assertEqual(args.handler(args), 0, replay_output.getvalue())
            self.assertEqual(len(open_library_calls), 1)
            self.assertEqual(len(archive_calls), 1)
            self.assertEqual(research_state.audit(ledger, "m-purocielo")["mandates"][0]["budget_used"], 2)


if __name__ == "__main__":
    unittest.main()
