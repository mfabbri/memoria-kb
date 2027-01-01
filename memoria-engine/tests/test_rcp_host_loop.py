import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis.rcp_view import _context as _compact_context
from caduti_fonti_report.document_analysis.research_integration import (
    build_context_page,
    validate_context_proposal,
)
from caduti_fonti_report.document_analysis.research_orchestrator import (
    _manual_query_authorized,
    _safe_storage_error,
    run_campaign_cycle,
)
from caduti_fonti_report.memoria_cli_research_group import (
    _complete_context,
    _host_mandate_contract,
    _host_mandate_scope,
    _persist_track_proposals,
    _run_prompt,
    _validated_track_assessments,
    _validated_track_proposals,
)


class RcpHostLoopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ledger = self.root / "research.sqlite"
        self.registry = self.root / "sources.yaml"
        self.registry.write_text("sources: []\n", encoding="utf-8")
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="host-loop-fixture",
            binding={"kind": "fixture", "ref": "ledger"},
        )
        research_state.create_mandate(
            self.ledger, mandate_id="m1", workspace_id=workspace["workspace_id"],
            objective_ref="fixture history", consent_ref="fixture-consent",
            scope={"allowed_runners": ["local-deduplicate"], "allowed_sources": []},
            budget_limit=3, actor="test",
        )
        research_state.create_campaign(
            self.ledger, campaign_id="c1", mandate_id="m1", parent_campaign_id=None,
            config={"max_requests": 3}, max_attempts=3,
        )
        research_state.create_track(
            self.ledger, track_id="t1", campaign_id="c1", question="Initial gap",
            scope={}, gaps=["initial"], priority=50,
        )

    @staticmethod
    def host_contract(*, original="Continua l'indagine sugli eventi di Purocielo, con fino a 40 consultazioni pubbliche.",
                      source_ids=None):
        source_ids = ["open_library"] if source_ids is None else source_ids
        digest = __import__("hashlib").sha256(original.encode("utf-8")).hexdigest()
        return {"schema_version": 1, "original_mandate": original, "authorization_ref": "sha256:" + digest,
                "interpretation": {
                    "objective": "Purocielo events in October 1944",
                    "entities": {"people": [], "events": ["Purocielo events"],
                                 "places": ["Purocielo"], "periods": ["October 1944"]},
                    "continuation": {"mode": "new", "parent_campaign_id": None},
                    "budget": {"status": "explicit", "max_external_requests": 40},
                    "sources": {"access": "public", "registry_source_ids": source_ids},
                    "source_permissions": {source_id: ["search"] for source_id in source_ids},
                    "restrictions": ["No authenticated access"],
                    "expected_results": ["Identify relevant documents and gaps"],
                    "stop_conditions": ["Stop when authorized tracks are resolved or blocked"],
                }}

    def test_host_contract_accepts_free_text_without_parsing_prompt_grammar(self):
        value = self.host_contract(original="Continue our inquiry into events near Purocielo in October 1944. "
                                            "I authorize up to forty public requests.")
        normalized = _host_mandate_contract(value)
        self.assertEqual(normalized["interpretation"]["budget"]["max_external_requests"], 40)
        self.assertEqual(normalized["original_mandate"], value["original_mandate"])
        value = self.host_contract(original="Esamina la comunità di Monte Battaglia nel 1945; il tetto è di sette richieste.",
                                   source_ids=["internet_archive"])
        value["interpretation"]["objective"] = "Monte Battaglia community in 1945"
        value["interpretation"]["budget"]["max_external_requests"] = 7
        normalized = _host_mandate_contract(value)
        self.assertEqual(normalized["interpretation"]["budget"]["max_external_requests"], 7)
        self.assertEqual(normalized["interpretation"]["objective"], "Monte Battaglia community in 1945")

    def test_host_contract_fails_closed_on_ambiguous_budget_or_wrong_authorization_digest(self):
        value = self.host_contract()
        value["interpretation"]["budget"]["status"] = "ambiguous"
        with self.assertRaisesRegex(ValueError, "host_mandate_budget_ambiguous"):
            _host_mandate_contract(value)
        value = self.host_contract()
        value["authorization_ref"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "host_mandate_authorization_reference_mismatch"):
            _host_mandate_contract(value)

    def test_host_scope_uses_registry_capabilities_and_allows_adaptive_scoped_queries(self):
        contract = _host_mandate_contract(self.host_contract())
        registry = Path(__file__).resolve().parents[2] / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
        scope = _host_mandate_scope(contract, source_registry=registry, root=self.root, binding=None)
        self.assertIn("campaign-run", scope["allowed_runners"])
        self.assertEqual(scope["allowed_sources"], ["open_library"])
        self.assertNotIn("open_library", scope.get("manual_queries", {}))
        self.assertTrue(_manual_query_authorized(
            "open_library", {"queries": ["Purocielo October 1944 village"], "max_requests": 1}, scope,
        ))
        self.assertFalse(_manual_query_authorized(
            "internet_archive", {"titles": ["Purocielo October 1944"], "max_requests": 1}, scope,
        ))

    def test_host_scope_rejects_capability_that_requires_separate_authorization(self):
        contract = _host_mandate_contract(self.host_contract(source_ids=["bnf_catalogue"]))
        registry = Path(__file__).resolve().parents[2] / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
        with self.assertRaisesRegex(ValueError, "host_mandate_bnf_requires_dedicated_authorization"):
            _host_mandate_scope(contract, source_registry=registry, root=self.root, binding=None)

    def test_consultation_permission_does_not_authorize_document_acquisition(self):
        contract = self.host_contract(source_ids=["cidra"])
        contract["interpretation"]["source_permissions"] = {"cidra": ["consult"]}
        normalized = _host_mandate_contract(contract)
        registry = Path(__file__).resolve().parents[2] / "memoria-sources" / "registry" / "camalanca_fonti.yaml"
        scope = _host_mandate_scope(normalized, source_registry=registry, root=self.root, binding=None)
        self.assertEqual(scope["allowed_sources"], ["cidra"])
        self.assertNotIn("rcp-public-document-acquire", scope["allowed_runners"])
        self.assertEqual(scope["document_acquisition_sources"], [])

    def test_host_track_proposal_is_persisted_and_idempotent(self):
        proposal = {"question": "Check an independent event record", "gaps": ["date source"],
                    "priority": 75, "rationale": "The first record does not resolve the date.",
                    "evidence_refs": ["source-document:fixture-1"]}
        normalized = _validated_track_proposals([proposal])
        first = _persist_track_proposals(self.ledger, "c1", "fixture history", "context-a", 0, normalized)
        second = _persist_track_proposals(self.ledger, "c1", "fixture history", "context-b", 1, normalized)
        self.assertEqual(len(first["tracks"]), 1)
        self.assertEqual(first["tracks"][0]["status"], "open")
        self.assertTrue(second["idempotent"])
        context = build_context_page(self.ledger, "c1", limit=100)
        matches = [item for item in context["items"] if item.get("question") == proposal["question"]]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["rationale"], proposal["rationale"])
        self.assertEqual(matches[0]["evidence_refs"], proposal["evidence_refs"])
        self.assertEqual(research_state.audit(self.ledger, "m1")["mandates"][0]["budget_used"], 0)

    def test_stale_track_checkpoint_is_atomic(self):
        proposed = [{"track_id": "new-track", "question": "Independent record", "scope": {},
                     "gaps": ["date"], "priority": 10}]
        with self.assertRaisesRegex(ValueError, "stale"):
            research_state.create_tracks_checkpoint(
                self.ledger, "c1", proposed, {"increment_kind": "host_track_proposals"},
                expected_version=1,
            )
        context = build_context_page(self.ledger, "c1", limit=100)
        self.assertNotIn("new-track", [item.get("track_id") for item in context["items"]])

    def test_stop_requires_complete_terminal_assessment_and_review_uses_suspend(self):
        context = {"items": [
            {"kind": "track", "track_id": "t1", "status": "open"},
            {"kind": "track", "track_id": "t2", "status": "exhausted"},
            {"kind": "action", "action_id": "a1", "track_id": "t1", "status": "NO_RESULT"},
            {"kind": "action", "action_id": "a2", "track_id": "t2", "status": "FAILED"},
        ], "pending_reconciliation": [], "previous_increment": {"outcomes": [
            {"track_id": "t1", "action_id": "a1", "status": "NO_RESULT", "result": {"url": "https://example.org/item"}},
            {"track_id": "t2", "action_id": "a2", "status": "FAILED", "result": {"error_code": "runner_failed"}},
        ]}}
        assessment = [
            {"track_id": "t1", "disposition": "exhausted", "rationale": "Both permitted records were checked.",
             "resource_refs": ["action:a1", "url:https://example.org/item"], "evidence_refs": []},
            {"track_id": "t2", "disposition": "blocked", "rationale": "The only runner is unavailable.",
             "resource_refs": ["action:a2"], "evidence_refs": []},
        ]
        self.assertEqual(len(_validated_track_assessments(context, assessment)), 2)
        self.assertIsNone(_validated_track_assessments(context, assessment[:1]))
        fabricated = [dict(assessment[0], disposition="resolved", resource_refs=["candidate:does-not-exist"]),
                      assessment[1]]
        self.assertIsNone(_validated_track_assessments(context, fabricated))
        context["items"][0]["status"] = "awaiting_review"
        self.assertIsNone(_validated_track_assessments(context, assessment))

    def test_suspension_checkpoint_resumes_same_campaign_without_budget_charge(self):
        suspended = run_campaign_cycle(
            self.ledger, "c1", [], source_registry=self.registry, apply=True,
            proposal_validation={"status": "VALIDATED_FOR_REVIEW", "actions": []},
            suspension_condition={"kind": "recoverable_pause", "reason": "workspace gate pending"},
        )
        self.assertEqual(suspended["status"], "SUSPENDED")
        state = research_state.resume_campaign(self.ledger, "c1")
        self.assertEqual(state["checkpoint"]["payload"]["suspension_condition"]["reason"],
                         "workspace gate pending")
        context = build_context_page(self.ledger, "c1", limit=100)
        proposal = {"track_id": "t1", "capability": "local-deduplicate", "runner": "local-deduplicate",
                    "payload": {"items": ["a", "a", "b"]}, "reason": "Resume local reconciliation"}
        validation = validate_context_proposal(
            self.ledger, "c1", {"base_context_sha256": context["context_sha256"], "actions": [proposal]},
        )
        resumed = run_campaign_cycle(
            self.ledger, "c1", [proposal], source_registry=self.registry,
            apply=True, proposal_validation=validation,
        )
        self.assertEqual(resumed["outcomes"][0]["status"], "SUCCEEDED")
        self.assertEqual(research_state.audit(self.ledger, "m1")["mandates"][0]["budget_used"], 0)

    def _run_local_action(self, items):
        context = build_context_page(self.ledger, "c1", limit=100)
        proposal = {"track_id": "t1", "capability": "local-deduplicate", "runner": "local-deduplicate",
                    "payload": {"items": items}, "reason": "Local reconciliation"}
        validation = validate_context_proposal(
            self.ledger, "c1", {"base_context_sha256": context["context_sha256"], "actions": [proposal]},
        )
        return run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                  apply=True, proposal_validation=validation)

    def _track_status(self):
        context = build_context_page(self.ledger, "c1", limit=100)
        return next(item["status"] for item in context["items"] if item.get("track_id") == "t1")

    def _work_two_tracks(self):
        """One successful offline action per track, in two separate cycles."""
        research_state.create_track(self.ledger, track_id="t2", campaign_id="c1", question="Second gap",
                                    scope={}, gaps=["second"], priority=40)
        action_ids = {}
        for track_id in ("t1", "t2"):
            context = build_context_page(self.ledger, "c1", limit=100)
            proposal = {"track_id": track_id, "capability": "local-deduplicate", "runner": "local-deduplicate",
                        "payload": {"items": [{"record_id": "record-" + track_id}]}, "reason": "Local check"}
            validation = validate_context_proposal(
                self.ledger, "c1", {"base_context_sha256": context["context_sha256"], "actions": [proposal]},
            )
            result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                        apply=True, proposal_validation=validation)
            action_ids[track_id] = result["outcomes"][0]["action_id"]
        return action_ids

    @staticmethod
    def _resolved_assessments(action_ids):
        return [{"track_id": track_id, "disposition": "resolved", "rationale": "Record found.",
                 "resource_refs": ["action:" + action_id, "record:record-" + track_id], "evidence_refs": []}
                for track_id, action_id in action_ids.items()]

    def test_stop_can_assess_tracks_worked_before_the_last_increment(self):
        assessments = self._resolved_assessments(self._work_two_tracks())
        context = _complete_context(self.ledger, "c1")
        self.assertIsNotNone(_validated_track_assessments(context, assessments))

    def test_track_proposal_keeps_earlier_readings_in_context(self):
        self._run_local_action([{"record_id": "record-t1"}])
        proposed = _validated_track_proposals([{"question": "Another record", "gaps": ["date"], "priority": 10,
                                                "rationale": "Open gap.", "evidence_refs": []}])
        context = build_context_page(self.ledger, "c1", limit=100)
        version = context["previous_increment"]["checkpoint_version"]
        _persist_track_proposals(self.ledger, "c1", "fixture history", context["context_sha256"],
                                 version, proposed)
        after = build_context_page(self.ledger, "c1", limit=100)
        self.assertEqual(after["previous_increment"]["outcomes"], [])
        [earlier] = after["earlier_outcomes"]
        self.assertEqual((earlier["track_id"], earlier["status"]), ("t1", "SUCCEEDED"))
        self.assertIn("record:record-t1", earlier["refs"])

    def test_stop_refuses_a_reference_taken_from_another_track(self):
        action_ids = self._work_two_tracks()
        assessments = self._resolved_assessments(action_ids)
        assessments[0]["resource_refs"] = ["action:" + action_ids["t1"], "record:record-t2"]
        self.assertIsNone(_validated_track_assessments(_complete_context(self.ledger, "c1"), assessments))

    def test_stop_needs_the_cited_action_to_carry_the_outcome(self):
        context = {"items": [{"kind": "track", "track_id": "t1", "status": "open"},
                             {"kind": "action", "action_id": "a1", "track_id": "t1", "status": "SUCCEEDED"}],
                   "previous_increment": {"outcomes": [
                       {"track_id": "t1", "action_id": "a1", "status": "SUCCEEDED"}]}}
        for disposition, status in (("exhausted", "NO_RESULT"), ("blocked", "BLOCKED")):
            with self.subTest(disposition=disposition):
                context["earlier_outcomes"] = [{"track_id": "t1", "action_id": None, "status": status, "refs": []}]
                assessment = [{"track_id": "t1", "disposition": disposition, "rationale": "Superseded.",
                               "resource_refs": ["action:a1"], "evidence_refs": []}]
                self.assertIsNone(_validated_track_assessments(context, assessment))

    def test_stop_does_not_resolve_with_a_record_of_a_failed_outcome(self):
        context = {"items": [{"kind": "track", "track_id": "t1", "status": "open"}],
                   "previous_increment": {"outcomes": [
                       {"track_id": "t1", "action_id": "a1", "status": "SUCCEEDED"}]},
                   "earlier_outcomes": [{"track_id": "t1", "action_id": "a2", "status": "FAILED",
                                         "refs": ["record:partial"]}]}
        assessment = [{"track_id": "t1", "disposition": "resolved", "rationale": "Partial hit.",
                       "resource_refs": ["record:partial"], "evidence_refs": []}]
        self.assertIsNone(_validated_track_assessments(context, assessment))
        context["earlier_outcomes"][0]["status"] = "SUCCEEDED"
        self.assertEqual(len(_validated_track_assessments(context, assessment)), 1)

    def test_compact_view_counts_what_it_cuts_from_earlier_outcomes(self):
        entries = [{"track_id": "t1", "action_id": str(n), "runner": "r", "status": "SUCCEEDED",
                    "refs": ["url:https://example.org/%d" % i for i in range(30)] + ["record:r1"]}
                   for n in range(8)]
        view = _compact_context({"earlier_outcomes": entries}, (500, 5, 1, 5))
        self.assertEqual(len(view["earlier_outcomes"]), 5)
        self.assertEqual(view["omitted_earlier_outcomes"], 3)
        self.assertEqual(view["earlier_outcomes"][0]["refs"][0], "record:r1")
        self.assertEqual(view["earlier_outcomes"][0]["omitted_refs"], 26)

    def test_successful_action_leaves_track_open_for_further_actions(self):
        first = self._run_local_action(["a", "a"])
        self.assertEqual(first["outcomes"][0]["status"], "SUCCEEDED")
        self.assertEqual(self._track_status(), "open")
        second = self._run_local_action(["b", "b"])
        self.assertEqual(second["outcomes"][0]["status"], "SUCCEEDED")
        self.assertEqual(second["blockers"], [])
        self.assertEqual(self._track_status(), "open")

    def test_only_persisted_stop_assessment_closes_track(self):
        self._run_local_action(["a", "a"])
        stop = {"kind": "scientific_assessment", "reason": "assessed",
                "track_assessments": [{"track_id": "t1", "disposition": "exhausted",
                                       "rationale": "Checked.", "resource_refs": [], "evidence_refs": []}]}
        run = {"source_registry": self.registry, "stop_condition": stop,
               "proposal_validation": {"status": "VALIDATED_FOR_REVIEW", "actions": []}}
        run_campaign_cycle(self.ledger, "c1", [], apply=False, **run)
        self.assertEqual(self._track_status(), "open")
        stale = run_campaign_cycle(self.ledger, "c1", [], apply=True, expected_checkpoint_version=0, **run)
        self.assertEqual(stale["status"], "STALE")
        self.assertEqual(self._track_status(), "open")
        stopped = run_campaign_cycle(self.ledger, "c1", [], apply=True, **run)
        self.assertEqual(stopped["status"], "STOPPED")
        self.assertEqual(self._track_status(), "exhausted")

    def test_rejected_action_keeps_review_wait_and_closed_tracks(self):
        for status in ("awaiting_review", "resolved", "exhausted", "blocked"):
            with self.subTest(status=status):
                research_state.set_track_status(self.ledger, "t1", status=status)
                result = self._run_local_action([status])
                self.assertEqual(result["outcomes"][0]["blockers"], ["invalid_action_payload"])
                self.assertEqual(self._track_status(), status)

    def test_exhausted_budget_keeps_review_wait(self):
        workspace_id = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="host-loop-fixture",
            binding={"kind": "fixture", "ref": "ledger"},
        )["workspace_id"]
        research_state.create_mandate(
            self.ledger, mandate_id="m2", workspace_id=workspace_id,
            objective_ref="fixture history", consent_ref="fixture-consent-2",
            scope={"allowed_runners": ["internet_archive"], "allowed_sources": ["internet_archive"]},
            budget_limit=0, actor="test",
        )
        research_state.create_campaign(
            self.ledger, campaign_id="c2", mandate_id="m2", parent_campaign_id=None,
            config={"max_requests": 0}, max_attempts=1,
        )
        research_state.create_track(self.ledger, track_id="t2", campaign_id="c2", question="Gap",
                                    scope={}, gaps=["gap"], priority=1)
        research_state.set_track_status(self.ledger, "t2", status="awaiting_review")
        proposal = {"track_id": "t2", "capability": "internet_archive", "runner": "internet_archive",
                    "payload": {"titles": ["fixture"], "max_requests": 1}, "reason": "Network lookup"}
        with patch("caduti_fonti_report.document_analysis.research_orchestrator.CapabilityResolver.resolve",
                   return_value={"status": "READY", "network": True, "max_cost": 1, "blockers": []}):
            result = run_campaign_cycle(self.ledger, "c2", [proposal], source_registry=self.registry,
                                        apply=True, runtime_verified=True)
        self.assertEqual(result["outcomes"][0]["status"], "BUDGET_EXHAUSTED")
        context = build_context_page(self.ledger, "c2", limit=100)
        self.assertEqual(context["items"][0]["status"], "awaiting_review")

    def test_stale_stop_cannot_overwrite_concurrent_new_track(self):
        append_checkpoint = research_state.append_checkpoint

        def append_after_competing_track(path, campaign_id, payload, *, expected_version):
            if payload.get("stop_condition"):
                research_state.create_tracks_checkpoint(
                    path, campaign_id,
                    [{"track_id": "concurrent-track", "question": "New unresolved gap", "scope": {},
                      "gaps": ["new gap"], "priority": 90}],
                    {"increment_kind": "concurrent_host_track"}, expected_version=expected_version,
                )
            return append_checkpoint(path, campaign_id, payload, expected_version=expected_version)

        with patch("caduti_fonti_report.document_analysis.research_orchestrator.research_state.append_checkpoint",
                   side_effect=append_after_competing_track):
            result = run_campaign_cycle(
                self.ledger, "c1", [], source_registry=self.registry, apply=True,
                proposal_validation={"status": "VALIDATED_FOR_REVIEW", "actions": []},
                stop_condition={"kind": "scientific_assessment", "reason": "all current tracks assessed"},
                expected_checkpoint_version=0,
            )
        self.assertEqual(result["status"], "STALE")
        state = research_state.resume_campaign(self.ledger, "c1")
        self.assertEqual(state["checkpoint"]["version"], 1)
        self.assertEqual(state["checkpoint"]["payload"]["increment_kind"], "concurrent_host_track")
        context = build_context_page(self.ledger, "c1", limit=100)
        new_track = next(item for item in context["items"] if item.get("track_id") == "concurrent-track")
        self.assertEqual(new_track["status"], "open")

    def test_storage_errors_have_stable_non_path_diagnostics(self):
        self.assertEqual(_safe_storage_error("local_corpus_index", PermissionError("private path")),
                         "local_corpus_index_permission_denied")
        self.assertEqual(_safe_storage_error("local_corpus_index", FileNotFoundError("private path")),
                         "local_corpus_index_unavailable")
        self.assertEqual(_safe_storage_error("local_corpus_index", ValueError("details omitted")),
                         "local_corpus_index_invalid")

    def test_minimal_run_prompt_persists_track_then_suspends_and_resumes(self):
        prompt = "Prosegui la ricerca storica su fixture history. Budget: 3 richieste esterne"
        current = build_context_page(self.ledger, "c1", limit=100)
        proposal_path = self.root / "host-response.json"
        response = {"decision": "continue", "rationale": "", "actions": [],
                    "track_proposals": [{"question": "Independent fixture record",
                                         "gaps": ["second source"], "priority": 70,
                                         "rationale": "The first local record leaves this gap open.",
                                         "evidence_refs": ["source-document:fixture-1"]}]}
        proposal_path.write_text(json.dumps(response), encoding="utf-8")
        args = SimpleNamespace(prompt=prompt, database=None, campaign_id=None, preview=False,
                               proposals_json=None, evaluation_response_json=proposal_path,
                               source_registry=self.registry)
        patches = (
            patch("caduti_fonti_report.memoria_cli_research_group.resolve_data_root",
                  return_value=SimpleNamespace(path=self.root)),
            patch("caduti_fonti_report.memoria_cli_research_group._resolved_database",
                  return_value=self.ledger),
            patch("caduti_fonti_report.memoria_cli_research_group._prompt_scope",
                  return_value=("fixture history", 3)),
            patch("caduti_fonti_report.memoria_cli_research_group._ensure_prompt_campaign",
                  return_value=research_state.resume_campaign(self.ledger, "c1")),
        )
        with patches[0], patches[1], patches[2], patches[3]:
            rejected_missing_digest = _run_prompt(args)
        self.assertEqual(rejected_missing_digest["status"], "STALE")
        self.assertNotIn("Independent fixture record", [item.get("question")
                         for item in build_context_page(self.ledger, "c1", limit=100)["items"]])
        response["base_context_sha256"] = current["context_sha256"]
        proposal_path.write_text(json.dumps(response), encoding="utf-8")
        with patches[0], patches[1], patches[2], patches[3]:
            created = _run_prompt(args)
        self.assertEqual(created["status"], "EVALUATION_REQUIRED")
        self.assertEqual(created["last_increment"]["status"], "TRACKS_PERSISTED")
        self.assertFalse(created["dispatch_allowed"])

        current = build_context_page(self.ledger, "c1", limit=100)
        before = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]
        false_candidate = {"decision": "stop", "rationale": "A candidate is awaiting review.", "actions": [],
                           "base_context_sha256": current["context_sha256"],
                           "track_assessments": [
                               {"track_id": item["track_id"], "disposition": "resolved",
                                "rationale": "The candidate record was found.",
                                "resource_refs": ["candidate:missing-record"],
                                "evidence_refs": ["source-document:missing-document"]}
                               for item in current["items"] if item.get("kind") == "track"]}
        proposal_path.write_text(json.dumps(false_candidate), encoding="utf-8")
        with patches[0], patches[1], patches[2], patches[3]:
            rejected_candidate = _run_prompt(args)
        self.assertEqual(rejected_candidate["blockers"], ["track_assessment_evidence_unresolved"])
        self.assertFalse(rejected_candidate["state_changed"])
        self.assertFalse(rejected_candidate["persisted"])
        self.assertNotIn("candidate:missing-record", json.dumps(rejected_candidate))
        self.assertEqual(research_state.resume_campaign(self.ledger, "c1")["checkpoint"], before)

        false_review = {"decision": "suspend", "suspension_reason_code": "human_review_pending",
                        "rationale": "A candidate is awaiting human review.", "actions": [],
                        "base_context_sha256": build_context_page(self.ledger, "c1", limit=100)["context_sha256"]}
        proposal_path.write_text(json.dumps(false_review), encoding="utf-8")
        with patches[0], patches[1], patches[2], patches[3]:
            rejected_review = _run_prompt(args)
        self.assertEqual(rejected_review["blockers"], ["human_review_not_persisted"])
        self.assertFalse(rejected_review["state_changed"])
        self.assertEqual(research_state.resume_campaign(self.ledger, "c1")["checkpoint"], before)

        research_state.set_track_status(self.ledger, "t1", status="awaiting_review")
        current = build_context_page(self.ledger, "c1", limit=100)
        stop = {"decision": "stop", "rationale": "All fixture resources were assessed.", "actions": [],
                "base_context_sha256": current["context_sha256"],
                "track_assessments": [
                    {"track_id": item["track_id"], "disposition": "exhausted",
                     "rationale": "The available fixture resource was checked.",
                     "resource_refs": ["fixture-resource:checked"], "evidence_refs": []}
                    for item in current["items"] if item.get("kind") == "track"]}
        proposal_path.write_text(json.dumps(stop), encoding="utf-8")
        with patches[0], patches[1], patches[2], patches[3]:
            rejected = _run_prompt(args)
        self.assertEqual(rejected["blockers"], ["human_review_pending_requires_suspend"])
        self.assertNotEqual(research_state.resume_campaign(self.ledger, "c1")["checkpoint"], None)

        suspend = {"decision": "suspend", "suspension_reason_code": "human_review_pending",
                   "rationale": "Waiting for the review gate.", "actions": [],
                   "base_context_sha256": build_context_page(self.ledger, "c1", limit=100)["context_sha256"]}
        proposal_path.write_text(json.dumps(suspend), encoding="utf-8")
        with patches[0], patches[1], patches[2], patches[3]:
            suspended = _run_prompt(args)
        self.assertEqual(suspended["status"], "SUSPENDED")
        self.assertEqual(suspended["suspension_condition"]["reason"], "Human review remains pending.")
        self.assertTrue(suspended["suspension_condition"]["reason_verified"])
        self.assertEqual(suspended["suspension_condition"]["host_rationale"], "Waiting for the review gate.")
        with patches[0], patches[1], patches[2], patches[3]:
            resumed = _run_prompt(args.__class__(prompt=prompt, database=None, campaign_id=None, preview=False,
                                                  proposals_json=None, evaluation_response_json=None,
                                                  source_registry=self.registry))
        self.assertEqual(resumed["status"], "EVALUATION_REQUIRED")
        self.assertEqual(resumed["evaluation_request"]["context"]["previous_increment"][
            "suspension_condition"]["reason"], "Human review remains pending.")
        self.assertEqual(research_state.audit(self.ledger, "m1")["mandates"][0]["budget_used"], 0)

    def test_stop_assessment_accepts_complete_paginated_context(self):
        tracks = [{"kind": "track", "track_id": f"t{index}", "status": "exhausted"}
                  for index in range(101)]
        pages = [
            {"status": "READY", "context_sha256": "stable", "items": tracks[:100],
             "next_offset": 100, "offset": 0, "previous_increment": {"outcomes": [
                 {"track_id": item["track_id"], "action_id": "a" + item["track_id"], "status": "NO_RESULT"}
                 for item in tracks]}},
            {"status": "READY", "context_sha256": "stable", "items": tracks[100:],
             "next_offset": None, "offset": 100, "previous_increment": {"outcomes": []}},
        ]
        with patch("caduti_fonti_report.memoria_cli_research_group.build_context_page",
                   side_effect=pages):
            complete = _complete_context(self.ledger, "c1")
        self.assertEqual(len(complete["items"]), 101)
        assessments = [{"track_id": item["track_id"], "disposition": "exhausted",
                        "rationale": "Resources checked.", "resource_refs": ["action:a" + item["track_id"]],
                        "evidence_refs": []} for item in complete["items"]]
        self.assertEqual(len(_validated_track_assessments(complete, assessments)), 101)


if __name__ == "__main__":
    unittest.main()
