import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis import bibliographic_discovery
from caduti_fonti_report.document_analysis.research_integration import (
    build_context_page,
    resolve_registered_resource,
    retrieve_document_context,
    retrieve_profile_context,
    validate_context_proposal,
)
from caduti_fonti_report.memoria_cli import build_parser
from caduti_fonti_report.memoria_cli_research_group import _resume_research_context
from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class ResearchIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ledger = self.root / "research.sqlite"
        self.registry = self.root / "sources.yaml"
        self.registry.write_text(
            "sources:\n  - id: fixture_source\n    public_consultation:\n"
            "      exact_urls: [https://example.org/catalogue]\n"
            "      url_prefixes: [https://example.org/archive/]\n"
            "    bibliographic_capabilities:\n"
            "      search: true\n      endpoint: https://api.example.org/search\n",
            encoding="utf-8",
        )
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="integration-workspace",
            binding={"kind": "fixture", "ref": "ledger"},
        )
        research_state.create_mandate(
            self.ledger, mandate_id="m1", workspace_id=workspace["workspace_id"],
            objective_ref="T176 fixture", consent_ref="test-consent",
            scope={"allowed_runners": ["local-deduplicate"], "allowed_sources": []},
            budget_limit=2, actor="test",
        )
        research_state.create_campaign(
            self.ledger, campaign_id="c1", mandate_id="m1", parent_campaign_id=None,
            config={"max_requests": 2}, max_attempts=2,
        )
        research_state.create_track(self.ledger, track_id="t1", campaign_id="c1",
                                    question="first track", scope={}, gaps=["one"])

    def test_context_is_model_independent_paginated_and_rejects_stale_proposals(self):
        research_state.create_track(self.ledger, track_id="t2", campaign_id="c1",
                                    question="second track", scope={}, gaps=[])
        first = build_context_page(self.ledger, "c1", offset=0, limit=1)
        second = build_context_page(self.ledger, "c1", offset=1, limit=1)
        self.assertEqual(first["status"], "READY")
        self.assertEqual(first["next_offset"], 1)
        self.assertEqual(first["context_sha256"], second["context_sha256"])
        proposal = {"base_context_sha256": first["context_sha256"], "actions": [{"track_id": "t1"}]}
        self.assertEqual(validate_context_proposal(self.ledger, "c1", proposal)["status"], "VALIDATED_FOR_REVIEW")
        research_state.append_checkpoint(self.ledger, "c1", {"next_action": "changed"}, expected_version=0)
        stale = validate_context_proposal(self.ledger, "c1", proposal)
        self.assertEqual(stale["status"], "STALE")
        self.assertFalse(stale["execution_allowed"])

    def test_context_preserves_host_track_rationale_and_evidence_references(self):
        research_state.create_track(
            self.ledger, track_id="t-derived", campaign_id="c1",
            question="Check an independent event record", scope={
                "host_rationale": "A local document leaves the event date unresolved.",
                "evidence_refs": ["source-document:fixture-1"],
            }, gaps=["independent date source"], priority=75,
        )
        context = build_context_page(self.ledger, "c1", offset=0, limit=100)
        track = next(item for item in context["items"] if item.get("track_id") == "t-derived")
        self.assertEqual(track["rationale"], "A local document leaves the event date unresolved.")
        self.assertEqual(track["evidence_refs"], ["source-document:fixture-1"])

    def test_registered_urls_are_checked_without_network_or_dynamic_policy_widening(self):
        exact = resolve_registered_resource(self.registry, "fixture_source", "https://example.org/catalogue")
        prefix = resolve_registered_resource(self.registry, "fixture_source", "https://example.org/archive/item/1")
        unknown = resolve_registered_resource(self.registry, "fixture_source", "https://example.org/other")
        traversal = resolve_registered_resource(self.registry, "fixture_source",
                                                "https://example.org/archive/%2e%2e/other")
        insecure = resolve_registered_resource(self.registry, "fixture_source", "http://example.org/catalogue")
        self.assertEqual(exact["status"], "AUTHORIZED_RESOURCE")
        self.assertEqual(prefix["rule"], "prefix")
        self.assertEqual(unknown["reason"], "url_not_registered_by_exact_policy")
        self.assertEqual(traversal["reason"], "url_not_registered_by_exact_policy")
        self.assertEqual(insecure["reason"], "unsafe_or_non_https_url")
        self.assertFalse(exact["network_started"])

    def test_evidence_context_uses_existing_store_read_only(self):
        database = self.root / "evidence.sqlite"
        SQLiteEvidenceStore(database).init_schema()
        before = database.read_bytes()
        result = retrieve_profile_context(database, "event:fixture", limit=5)
        self.assertEqual(result["status"], "READY")
        self.assertFalse(result["claim_promotion"])
        self.assertEqual(result["result"]["record_count"], 0)
        self.assertEqual(database.read_bytes(), before)

    def test_cli_preflight_is_fail_closed_and_never_creates_missing_ledger(self):
        missing = self.root / "missing.sqlite"
        args = build_parser().parse_args(["research", "state", "preflight", "--database", str(missing)])
        output = io.StringIO()
        with redirect_stdout(output):
            code = args.handler(args)
        self.assertEqual(code, 2)
        self.assertIn("research_state_missing", output.getvalue())
        self.assertFalse(missing.exists())

    def test_cli_explicit_init_and_cycle_preview(self):
        new_ledger = self.root / "cli-created.sqlite"
        init_args = build_parser().parse_args([
            "research", "state", "init", "--database", str(new_ledger), "--create",
        ])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(init_args.handler(init_args), 0)
        self.assertEqual(research_state.preflight(new_ledger)["status"], "READY")

        proposals = self.root / "proposals.json"
        proposals.write_text(json.dumps([{
            "track_id": "t1", "capability": "local-deduplicate", "runner": "local-deduplicate",
            "payload": {"items": ["a", "a", "b"]}, "reason": "CLI preview",
        }]), encoding="utf-8")
        cycle_args = build_parser().parse_args([
            "research", "cycle", "--database", str(self.ledger), "--campaign-id", "c1",
            "--proposals-json", str(proposals), "--source-registry", str(self.registry),
        ])
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(cycle_args.handler(cycle_args), 0)
        self.assertIn('"persisted": false', output.getvalue())
        self.assertIsNone(research_state.resume_campaign(self.ledger, "c1")["checkpoint"])

    def test_cli_resolves_evidence_store_from_workspace_without_database_argument(self):
        database = self.root / "database" / "evidence.sqlite"
        database.parent.mkdir()
        SQLiteEvidenceStore(database).init_schema()
        before = database.read_bytes()
        args = build_parser().parse_args(["research", "evidence-context", "--profile-id", "event:fixture"])
        output = io.StringIO()
        with patch.dict("os.environ", {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False):
            with redirect_stdout(output):
                self.assertEqual(args.handler(args), 0)
        self.assertIn('"status": "READY"', output.getvalue())
        self.assertEqual(database.read_bytes(), before)

    def test_cli_uses_verified_external_workspace_database_binding(self):
        state = self.root / "state.sqlite"
        research_state.initialize(state, create=True)
        bound_evidence = self.root / "bound" / "existing-evidence.sqlite"
        bound_evidence.parent.mkdir()
        SQLiteEvidenceStore(bound_evidence).init_schema()
        workspace = research_state.register_workspace(
            state, provider="local", workspace_ref=str(self.root),
            binding={"research_state_database": str(state),
                     "evidence_store_database": str(bound_evidence)},
        )
        research_state.create_mandate(
            state, mandate_id="bound-mandate", workspace_id=workspace["workspace_id"],
            objective_ref="binding resolver test", consent_ref="persisted-test-consent",
            scope={"allowed_runners": []}, budget_limit=0, actor="test",
        )
        args = build_parser().parse_args(["research", "evidence-context", "--profile-id", "event:fixture"])
        output = io.StringIO()
        with patch.dict("os.environ", {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False):
            with redirect_stdout(output):
                self.assertEqual(args.handler(args), 0)
        self.assertIn('"status": "READY"', output.getvalue())
        preflight_args = build_parser().parse_args(["research", "state", "preflight"])
        output = io.StringIO()
        with patch.dict("os.environ", {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False):
            with redirect_stdout(output):
                self.assertEqual(preflight_args.handler(preflight_args), 0)
        self.assertIn('"status": "READY"', output.getvalue())
        audit_args = build_parser().parse_args(["research", "state", "audit"])
        output = io.StringIO()
        with patch.dict("os.environ", {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False):
            with redirect_stdout(output):
                self.assertEqual(audit_args.handler(audit_args), 0)
        self.assertIn('"mandate_id": "bound-mandate"', output.getvalue())

    def test_scientific_resume_reuses_legacy_checkpoint_without_materializing_tracks(self):
        root = self.root / "resume-workspace"
        root.mkdir()
        ledger, evidence = root / "research.sqlite", root / "evidence.sqlite"
        index = root / "derived_indexes" / "ocr-search.sqlite"
        index.parent.mkdir()
        index.touch()
        evidence.touch()
        research_state.initialize(ledger, create=True)
        workspace = research_state.register_workspace(
            ledger, provider="local", workspace_ref=str(root),
            binding={"research_state_database": str(ledger), "evidence_store_database": str(evidence)},
        )
        research_state.create_mandate(
            ledger, mandate_id="m-resume", workspace_id=workspace["workspace_id"],
            objective_ref="offline fixture", consent_ref="persisted fixture",
            scope={"allowed_runners": [], "allowed_sources": []}, budget_limit=4, actor="test",
        )
        research_state.create_campaign(ledger, campaign_id="c-resume", mandate_id="m-resume",
                                       parent_campaign_id=None, config={"max_requests": 4}, max_attempts=4)
        tracks = {"legacy-track": ["event:resume"]}
        config = {"research_objective": "Compare local evidence", "cumulative_budget": {
                      "total_requests": 4, "parent_requests_consumed": 3, "successor_limit": 1},
                  "memory": {"database": str(evidence), "local_corpus_index": str(index), "tracks": tracks}}
        config_sha = bibliographic_discovery._digest(config)
        research_state.append_checkpoint(ledger, "c-resume", {
            "campaign_id": "c-resume", "tracks": tracks,
            "profiles": {"event:resume": {"record_ids": ["rec-1"], "view_sha256": "view-sha", "record_count": 1}},
            "config_sha256": config_sha,
        }, expected_version=0)
        resumed = research_state.resume_campaign(ledger, "c-resume")
        audit = {"status": "READY_OFFLINE", "mandates": [{"mandate_id": "m-resume",
                 "budget_used": 3, "budget_remaining": 1}], "issues": [], "execution_allowed": False}
        inventory = {"settings": {"root": str(root), "scope": "full"},
                     "totals": {"originals": 1, "text_artifacts": 2}, "kinds": {"ProcessedDocumentText": 2},
                     "quality_or_review": {"unreviewed": 2}, "fingerprint": "corpus-fingerprint"}
        recovered = {"status": "RECOVERED", "campaign_id": "c-resume", "checkpoint_count": 2,
                     "checkpoint_digests": ["doc-checkpoint-1", "doc-checkpoint-2"],
                     "corpus_fingerprint": "corpus-fingerprint", "hit_count": 1,
                     "hits": [{"document_id": "local_docx:tozzi", "metadata": {"review_status": "unreviewed"},
                               "checkpoint_provenance": [{"checkpoint_sha256": "doc-checkpoint-1"}]}],
                     "network_used": False, "writes": False, "claim_eligible": False}
        with patch.object(bibliographic_discovery, "campaign_configuration", return_value=config) as configuration, \
             patch.object(research_state, "audit", return_value=audit), \
             patch("caduti_fonti_report.document_analysis.local_corpus.inventory", return_value=inventory), \
             patch("caduti_fonti_report.document_analysis.local_corpus.recover_research",
                   return_value=recovered) as recover, \
             patch("caduti_fonti_report.document_analysis.local_corpus.research",
                   side_effect=AssertionError("resume must not run local discovery queries")), \
             patch("caduti_fonti_report.memoria_cli_research_group.retrieve_profile_context",
                   return_value={"status": "READY", "result": {"context_sha256": "retrieval-sha",
                                                                  "record_count": 1,
                                                                  "stored_records": [{"record_id": "rec-1"}]}}):
            result = _resume_research_context(root, ledger, resumed)
        self.assertEqual(result["status"], "CHECKPOINTED")
        self.assertEqual(result["checkpoint"]["digest"], resumed["checkpoint"]["digest"])
        self.assertEqual(result["audit"]["status"], "READY_OFFLINE")
        self.assertEqual(result["scientific_context"]["corpus_index"]["fingerprint"], "corpus-fingerprint")
        self.assertEqual(result["scientific_context"]["document_discovery"], recovered)
        self.assertEqual(recover.call_args.args, (index, "c-resume", evidence))
        self.assertEqual(result["scientific_context"]["tracks"][0]["track_id"], "legacy-track")
        self.assertFalse(any(item["kind"] == "local_corpus_research"
                             for item in result["available_operations"]))
        self.assertFalse(result["dispatch_allowed"])
        self.assertFalse(result["claim_promotion"])
        self.assertEqual(configuration.call_args.args, (ledger, "c-resume"))
        db = sqlite3.connect(ledger)
        try:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_tracks").fetchone()[0], 0)
        finally:
            db.close()

    def test_scientific_resume_blocks_out_of_workspace_corpus_index(self):
        root = self.root / "resume-boundary"
        root.mkdir()
        ledger, evidence = root / "research.sqlite", root / "evidence.sqlite"
        ledger.touch()
        evidence.touch()
        resumed = {"campaign_id": "c", "mandate_id": "m", "status": "CHECKPOINTED",
                   "checkpoint": {"digest": "checkpoint-sha", "payload": {"tracks": {}, "profiles": {}}},
                   "pending_reconciliation": [], "dispatch_allowed": False}
        config = {"memory": {"database": str(evidence), "local_corpus_index": str(self.root / "outside.sqlite"),
                             "tracks": {}}}
        binding = {"research_state_database": str(ledger), "evidence_store_database": str(evidence)}
        # A registered ledger and the on-disk binding are required for this path.
        research_state.initialize(ledger, create=True)
        research_state.register_workspace(ledger, provider="local", workspace_ref=str(root), binding=binding)
        with patch.object(bibliographic_discovery, "campaign_configuration", return_value=config), \
             patch.object(research_state, "audit", return_value={"status": "READY_OFFLINE", "mandates": [], "issues": []}), \
             patch("caduti_fonti_report.document_analysis.local_corpus.inventory") as inventory:
            result = _resume_research_context(root, ledger, resumed)
        self.assertIn("corpus_index_outside_workspace", result["blockers"])
        inventory.assert_not_called()

    def test_cli_legacy_preflight_and_audit_fail_closed_without_campaigns(self):
        for command in ("preflight", "audit"):
            args = build_parser().parse_args(["research", "state", command])
            output = io.StringIO()
            with patch.dict("os.environ", {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False):
                with redirect_stdout(output):
                    code = args.handler(args)
            self.assertEqual(code, 2)
            self.assertIn('"status": "BLOCKED"', output.getvalue())

    def test_registered_source_document_retrieval_is_read_only(self):
        database = self.root / "document-evidence.sqlite"
        store = SQLiteEvidenceStore(database)
        store.init_schema()
        store.insert_source_document("run-1", SourceDocument(
            document_id="local_docx:fixture", source_id="local_docx", title="Tozzi document",
            url="", access_date="2026-12-26", content_hash="abc123", local_path="",
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            metadata={}, raw_text="",
        ))
        before = database.read_bytes()
        result = retrieve_document_context(database, "local_docx:fixture")
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["source_document"]["title"], "Tozzi document")
        self.assertFalse(result["claim_promotion"])
        by_title = retrieve_document_context(database, title_query="Tozzi document")
        self.assertEqual(by_title["source_document_id"], "local_docx:fixture")
        self.assertEqual(database.read_bytes(), before)

if __name__ == "__main__":
    unittest.main()
