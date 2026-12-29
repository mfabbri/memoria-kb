import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis import local_corpus, research_state
from caduti_fonti_report.document_analysis.bibliographic_discovery import _digest as legacy_digest
from caduti_fonti_report.document_analysis.bibliographic_discovery import campaign_checkpoint
from caduti_fonti_report.document_analysis.campaign_recovery import _digest as recovery_digest
from caduti_fonti_report.document_analysis.research_integration import (
    build_context_page,
    validate_context_proposal,
)
from caduti_fonti_report.document_analysis.research_orchestrator import (
    dispatch_ready_action,
    feedback_plan_candidates,
    run_campaign_cycle,
)
from caduti_fonti_report.memoria_cli import build_parser
from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class ResearchOrchestratorTests(unittest.TestCase):
    DOCUMENT_RUNNER = "local-evidence-document"
    CORPUS_RUNNER = "local-corpus-research"
    DOCUMENT_ID = "local-source:fixture-document"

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

    def campaign(self, *, budget, scope=None, config=None):
        scope = scope or {"allowed_runners": ["campaign-run", "local-deduplicate"],
                          "allowed_sources": ["open_library"]}
        scope.setdefault("manual_queries", {"open_library": ["fixture", "fixture interrupted dispatch"]})
        research_state.create_mandate(
            self.ledger, mandate_id="m1", workspace_id=self.workspace_id,
            objective_ref="T175 fixture", consent_ref="fixture-consent",
            scope=scope,
            budget_limit=budget, actor="test",
        )
        research_state.create_campaign(
            self.ledger, campaign_id="c1", mandate_id="m1", parent_campaign_id=None,
            config=config or {"max_requests": budget}, max_attempts=budget,
        )

    def track(self, track_id, campaign_id="c1"):
        research_state.create_track(
            self.ledger, track_id=track_id, campaign_id=campaign_id, question="fixture",
            scope={}, gaps=[],
        )

    def evidence_store(self, *, document_id=DOCUMENT_ID):
        database = self.root / "evidence.sqlite"
        store = SQLiteEvidenceStore(database)
        store.init_schema()
        store.insert_source_document("fixture-run", SourceDocument(
            document_id=document_id, source_id="local_docx", title="Tozzi fixture",
            access_date="2026-12-26", content_hash="document-sha256", raw_text="private source text",
            metadata={"review_status": "unreviewed"},
        ))
        store.insert_evidence_record({
            "record_id": "evidence:fixture", "import_batch_id": "batch:fixture",
            "source_run_id": "fixture-run", "record_kind": "legacy_ocr_diagnostic",
            "subject_id": "person:fixture", "source_document_id": document_id,
            "review_status": "unreviewed", "payload_hash": "payload-sha256",
        })
        return database

    def document_proposal(self, track="document"):
        return {"track_id": track, "capability": self.DOCUMENT_RUNNER,
                "runner": self.DOCUMENT_RUNNER,
                "payload": {"source_document_id": self.DOCUMENT_ID},
                "reason": "retrieve registered local evidence"}

    def corpus_index(self, text="Purocielo ottobre 1944 documento locale"):
        root = self.root / "corpus-root"
        (root / "documenti_processati").mkdir(parents=True, exist_ok=True)
        (root / "risultati").mkdir(exist_ok=True)
        page = root / "documenti_processati" / "fixture.text.json"
        page.write_text(json.dumps({
            "@type": "ProcessedDocumentText", "source_document_id": self.DOCUMENT_ID,
            "transcription_method": "fixture_ocr_unreviewed", "text": text,
            "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "review_status": "unreviewed",
        }), encoding="utf-8")
        index = self.root / "derived-corpus.sqlite"
        local_corpus.update(root, index)
        return root, page, index

    def corpus_campaign(self, index, *, allowed=True, budget=0):
        workspace_root = (local_corpus.inventory(index)["settings"]["root"] if Path(index).is_file()
                          else str(self.root / "corpus-root"))
        scope = {"allowed_runners": [self.CORPUS_RUNNER] if allowed else [],
                 "allowed_sources": [], "memory": {"database": str(self.root / "evidence.sqlite"),
                                                     "local_corpus_index": str(index),
                                                     "workspace_root": workspace_root}}
        self.campaign(budget=budget, scope=scope,
                      config={"max_requests": budget,
                              "memory": {"database": str(self.root / "evidence.sqlite"),
                                          "local_corpus_index": str(index),
                                          "workspace_root": workspace_root}})
        self.track("corpus")

    def corpus_proposal(self, *, track="corpus", goal="Purocielo", variants=None, **extra):
        payload = {"goal": goal, "variants": list(variants or []), "limit": 5}
        payload.update(extra)
        return {"track_id": track, "capability": self.CORPUS_RUNNER, "runner": self.CORPUS_RUNNER,
                "payload": payload, "reason": "search authorized local corpus"}

    def adopt_native_offline_legacy_fixture(self, *, budget, prior_charge=0):
        legacy_budget = budget - prior_charge
        legacy_config = {"max_requests": legacy_budget, "offline_fixture": True}
        campaign_checkpoint(self.ledger, "legacy-offline", legacy_config,
                            "fixture-completed-attempt", max_attempts=legacy_budget)
        if legacy_budget:
            campaign_checkpoint(self.ledger, "legacy-offline", legacy_config,
                                "fixture-completed-attempt", max_attempts=legacy_budget, outcome="completed")
        snapshot = {"campaign_id": "legacy-offline", "config_sha256": legacy_digest(legacy_config),
                    "tracks": {}, "profiles": {}}
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("CREATE TABLE campaign_memory (campaign_id TEXT, digest TEXT, payload TEXT)")
            db.execute("CREATE TABLE campaign_memory_versions (campaign_id TEXT, digest TEXT, payload TEXT)")
            db.execute("INSERT INTO campaign_memory VALUES (?,?,?)",
                       ("legacy-offline", recovery_digest(snapshot), json.dumps(snapshot, sort_keys=True)))
            db.execute("INSERT INTO campaign_memory_versions VALUES (?,?,?)",
                       ("legacy-offline", recovery_digest(snapshot), json.dumps(snapshot, sort_keys=True)))
            if prior_charge:
                db.execute(
                    "INSERT INTO rcp_legacy_adoptions VALUES (?,?,?,?,?,?,?)",
                    ("c1", "m1", prior_charge, "fixture-audit-sha", "fixture", "fixture-consent", "fixture-time"),
                )
            db.commit()
        research_state.adopt_legacy_campaign(
            self.ledger, campaign_id="legacy-offline", mandate_id="m1", parent_campaign_id=None,
            actor="fixture", consent_ref="fixture-consent", confirm_quiescent=True,
        )
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("UPDATE rcp_mandates SET status='paused' WHERE mandate_id='m1'")
            db.commit()

    def test_ready_offline_paused_mandate_allows_local_cycle_only(self):
        self.campaign(budget=40)
        self.track("offline")
        self.track("remote")
        research_state.create_campaign(
            self.ledger, campaign_id="c2", mandate_id="m1", parent_campaign_id=None,
            config={"max_requests": 40}, max_attempts=40,
        )
        self.track("foreign", campaign_id="c2")
        self.adopt_native_offline_legacy_fixture(budget=40, prior_charge=38)
        proposals = [
            {"track_id": "offline", "capability": "local-deduplicate", "runner": "local-deduplicate",
             "payload": {"items": [{"id": 1}, {"id": 1}, {"id": 2}]}, "reason": "local fixture"},
            {"track_id": "remote", "capability": "search", "runner": "campaign-run",
             "payload": {"authorized": True, "source_id": "open_library", "queries": ["fixture"],
                         "max_requests": 1, "max_pages": 1},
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
                executor=lambda payload: calls.append(payload),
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
             "payload": {"authorized": True, "source_id": "open_library", "queries": ["fixture"],
                         "max_requests": 2, "max_pages": 1},
             "reason": "bounded fixture search"},
            {"track_id": "unknown", "capability": "search", "runner": "not-installed",
             "payload": {"authorized": True, "source_id": "open_library", "queries": ["fixture"],
                         "max_requests": 1, "max_pages": 1},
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
                    "payload": {"authorized": True, "source_id": "open_library", "queries": ["fixture"],
                                "max_requests": 1, "max_pages": 1},
                    "reason": "fixture dispatch", "attempt_id": "fixture-attempt"}
        calls = []

        def executor(payload):
            calls.append(payload)
            return {"status": "completed", "records": []}

        blocked = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=False,
            executor=executor,
        )
        self.assertEqual(blocked["blockers"], ["runtime_not_verified"])
        self.assertEqual(calls, [])
        review_blocked = dispatch_ready_action(
            self.ledger, "c1", proposal | {"review_status": "pending"}, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            executor=executor,
        )
        self.assertEqual(review_blocked["blockers"], ["review_pending"])
        self.assertEqual(calls, [])
        completed = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            executor=executor,
        )
        self.assertEqual(completed["status"], "SUCCEEDED")
        self.assertFalse(completed["claim_promotion"])
        replay = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            executor=executor,
        )
        self.assertEqual(replay["blockers"], ["action_not_dispatchable"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 1)

    def test_preview_does_not_write_actions_or_checkpoints(self):
        self.campaign(budget=2)
        self.track("offline")
        with closing(sqlite3.connect(self.ledger)) as db:
            track_status_before = db.execute("SELECT status FROM rcp_tracks WHERE track_id='offline'").fetchone()[0]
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
        with closing(sqlite3.connect(self.ledger)) as db:
            track_status_after = db.execute("SELECT status FROM rcp_tracks WHERE track_id='offline'").fetchone()[0]
        self.assertEqual(track_status_after, track_status_before)

    def test_local_document_preview_reads_exact_document_without_writes(self):
        self.campaign(budget=0, scope={"allowed_runners": [self.DOCUMENT_RUNNER], "allowed_sources": []})
        self.track("document")
        evidence = self.evidence_store()
        before = evidence.read_bytes()
        result = run_campaign_cycle(
            self.ledger, "c1", [self.document_proposal()], source_registry=self.registry,
            evidence_store=evidence,
        )
        outcome = result["outcomes"][0]
        self.assertEqual(outcome["status"], "PREVIEW")
        self.assertEqual(outcome["result"]["source_document_id"], self.DOCUMENT_ID)
        self.assertEqual(outcome["result"]["content_hash"], "document-sha256")
        self.assertEqual(outcome["result"]["source_document_review_status"], "unreviewed")
        self.assertEqual(outcome["result"]["linked_evidence_refs"][0]["record_id"], "evidence:fixture")
        self.assertNotIn("private source text", json.dumps(result))
        self.assertEqual(evidence.read_bytes(), before)
        self.assertEqual(research_state.resume_campaign(self.ledger, "c1")["status"], "CREATED")
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

    def test_local_document_applies_offline_zero_cost_checkpoints_and_replays(self):
        self.campaign(budget=0, scope={"allowed_runners": [self.DOCUMENT_RUNNER], "allowed_sources": []})
        self.track("document")
        evidence = self.evidence_store()
        evidence_before = evidence.read_bytes()
        self.adopt_native_offline_legacy_fixture(budget=0)
        offline_audit = research_state.audit(self.ledger, "m1")
        self.assertEqual(offline_audit["status"], "READY_OFFLINE")
        self.assertEqual(offline_audit["mandates"][0]["status"], "paused")
        self.assertEqual(offline_audit["mandates"][0]["budget_used"], 0)
        self.assertEqual(offline_audit["mandates"][0]["budget_remaining"], 0)
        proposal = self.document_proposal()
        result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)
        outcome = result["outcomes"][0]
        self.assertEqual(outcome["status"], "SUCCEEDED")
        self.assertEqual(outcome["budget_charged"], 0)
        self.assertFalse(outcome["result"]["claim_promotion"])
        self.assertFalse(outcome["result"]["canonical_write_allowed"])
        checkpoint = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]["payload"]
        self.assertEqual(checkpoint["outcomes"], result["outcomes"])
        self.assertEqual(checkpoint["outcomes"][0]["result"]["content_hash"], "document-sha256")
        self.assertNotIn("private source text", json.dumps(checkpoint))
        replay = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)
        self.assertTrue(replay["idempotent"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT state,max_cost FROM rcp_actions").fetchone(), ("SUCCEEDED", 0))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_budget_reservations").fetchone()[0], 0)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 0)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_remaining"], 0)
        self.assertEqual(evidence.read_bytes(), evidence_before)

    def test_local_corpus_research_runs_zero_cost_persists_provenance_and_replays(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        evidence_before = evidence.read_bytes()
        proposal = self.corpus_proposal(variants=["ottobre 1944"])

        result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)

        outcome = result["outcomes"][0]
        self.assertEqual(outcome["status"], "SUCCEEDED")
        self.assertEqual(outcome["budget_charged"], 0)
        corpus_result = outcome["result"]
        self.assertEqual(corpus_result["status"], "COMPLETED")
        self.assertEqual(corpus_result["index_reference"], str(index.resolve()))
        self.assertEqual(corpus_result["index_fingerprint"], local_corpus.inventory(index)["fingerprint"])
        self.assertEqual(corpus_result["hits"][0]["document_id"], self.DOCUMENT_ID)
        self.assertTrue(corpus_result["hits"][0]["checkpoint_provenance"])
        local_corpus.check_checkpoint(index, corpus_result["local_corpus_checkpoint_id"], evidence)
        context = build_context_page(self.ledger, "c1")
        self.assertEqual(context["previous_increment"]["outcomes"][0]["result"], corpus_result)
        rcp_checkpoint = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]["payload"]
        self.assertEqual(rcp_checkpoint["outcomes"][0]["result"], corpus_result)
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT state,max_cost FROM rcp_actions").fetchone(),
                             ("SUCCEEDED", 0))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_budget_reservations").fetchone()[0], 0)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 0)
        self.assertEqual(evidence.read_bytes(), evidence_before)

        index_before_replay = index.read_bytes()
        with patch.object(local_corpus, "research", side_effect=AssertionError("completed action replayed")):
            replay = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                        evidence_store=evidence, apply=True)
        self.assertEqual(replay["status"], "REPLAYED")
        self.assertTrue(replay["idempotent"])
        self.assertEqual(index.read_bytes(), index_before_replay)

    def test_local_corpus_proposal_validation_and_execution_share_authorization(self):
        corpus_root, page, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal()
        context = build_context_page(self.ledger, "c1")
        envelope = {"base_context_sha256": context["context_sha256"], "actions": [proposal]}

        denied_validation = validate_context_proposal(self.ledger, "c1", envelope)
        self.assertEqual(denied_validation["actions"][0]["status"], "BLOCKED")
        self.assertIn("bound_evidence_store_unavailable", denied_validation["actions"][0]["blockers"])
        denied_execution = run_campaign_cycle(
            self.ledger, "c1", [proposal], source_registry=self.registry, evidence_store=evidence,
            proposal_validation=denied_validation, apply=True,
        )
        self.assertEqual(denied_execution["outcomes"][0]["status"], "BLOCKED")
        self.assertIn("proposal_validation_execution_mismatch", denied_execution["outcomes"][0]["blockers"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

        envelope["base_context_sha256"] = build_context_page(self.ledger, "c1")["context_sha256"]
        approved_validation = validate_context_proposal(self.ledger, "c1", envelope, evidence_store=evidence)
        self.assertEqual(approved_validation["actions"][0]["status"], "READY")
        original_fingerprint = approved_validation["actions"][0]["index_fingerprint"]
        page_data = json.loads(page.read_text(encoding="utf-8"))
        page_data["text"] += " intervening index update"
        page_data["text_sha256"] = hashlib.sha256(page_data["text"].encode()).hexdigest()
        page.write_text(json.dumps(page_data), encoding="utf-8")
        local_corpus.update(corpus_root, index)
        self.assertNotEqual(local_corpus.inventory(index)["fingerprint"], original_fingerprint)
        changed_index = run_campaign_cycle(
            self.ledger, "c1", [proposal], source_registry=self.registry, evidence_store=evidence,
            proposal_validation=approved_validation, apply=True,
        )
        self.assertEqual(changed_index["outcomes"][0]["status"], "BLOCKED")
        self.assertIn("proposal_validation_execution_mismatch", changed_index["outcomes"][0]["blockers"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

        envelope["base_context_sha256"] = build_context_page(self.ledger, "c1")["context_sha256"]
        approved_validation = validate_context_proposal(self.ledger, "c1", envelope, evidence_store=evidence)
        self.assertEqual(approved_validation["actions"][0]["index_fingerprint"],
                         local_corpus.inventory(index)["fingerprint"])
        executed = run_campaign_cycle(
            self.ledger, "c1", [proposal], source_registry=self.registry, evidence_store=evidence,
            proposal_validation=approved_validation, apply=True,
        )
        self.assertEqual(executed["outcomes"][0]["status"], "SUCCEEDED")
        self.assertEqual(executed["outcomes"][0]["budget_charged"], 0)

        replay_context = build_context_page(self.ledger, "c1")
        denied_replay_validation = validate_context_proposal(
            self.ledger, "c1", {"base_context_sha256": replay_context["context_sha256"], "actions": [proposal]},
        )
        self.assertEqual(denied_replay_validation["actions"][0]["status"], "BLOCKED")
        denied_replay = run_campaign_cycle(
            self.ledger, "c1", [proposal], source_registry=self.registry, evidence_store=evidence,
            proposal_validation=denied_replay_validation, apply=True,
        )
        self.assertEqual(denied_replay["status"], "BLOCKED")
        self.assertIn("proposal_validation_execution_mismatch", denied_replay["blockers"][0]["code"])

        alternate = self.corpus_proposal(goal="different goal")
        alternate_context = build_context_page(self.ledger, "c1")
        alternate_validation = validate_context_proposal(
            self.ledger, "c1", {"base_context_sha256": alternate_context["context_sha256"],
                                "actions": [alternate]}, evidence_store=evidence,
        )
        self.assertEqual(alternate_validation["actions"][0]["status"], "READY")
        mismatched = run_campaign_cycle(
            self.ledger, "c1", [self.corpus_proposal(goal="unvalidated goal")],
            source_registry=self.registry, evidence_store=evidence,
            proposal_validation=alternate_validation, apply=True,
        )
        self.assertEqual(mismatched["status"], "BLOCKED")
        self.assertIn("validated_action_missing", mismatched["blockers"][0]["details"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 1)

    def test_local_corpus_empty_result_is_no_result_not_an_error(self):
        _, _, index = self.corpus_index("Testo relativo a un altro luogo senza corrispondenze")
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal(goal="Purocielo")

        result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)

        self.assertEqual(result["outcomes"][0]["status"], "NO_RESULT")
        self.assertEqual(result["outcomes"][0]["result"]["status"], "NO_RESULT")
        self.assertEqual(result["outcomes"][0]["result"]["hit_count"], 0)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 0)

    def test_local_corpus_actions_have_isolated_checkpoints_and_results(self):
        _, _, index = self.corpus_index("Purocielo documentazione locale")
        self.corpus_campaign(index)
        research_state.create_track(self.ledger, track_id="corpus-b", campaign_id="c1",
                                    question="Purocielo", scope={}, gaps=[], priority=2)
        evidence = self.evidence_store()
        proposal_a = self.corpus_proposal(track="corpus", goal="Zzz-not-present")
        proposal_b = self.corpus_proposal(track="corpus-b", goal="Purocielo")

        first_a = run_campaign_cycle(self.ledger, "c1", [proposal_a], source_registry=self.registry,
                                     evidence_store=evidence, apply=True)
        self.assertEqual(first_a["outcomes"][0]["status"], "NO_RESULT")
        result_a = first_a["outcomes"][0]["result"]
        result_b = run_campaign_cycle(self.ledger, "c1", [proposal_b], source_registry=self.registry,
                                      evidence_store=evidence, apply=True)["outcomes"][0]["result"]
        self.assertEqual(result_b["hit_count"], 1)
        self.assertNotEqual(result_a["local_corpus_checkpoint_id"], result_b["local_corpus_checkpoint_id"])

        replay_a = run_campaign_cycle(self.ledger, "c1", [proposal_a], source_registry=self.registry,
                                      evidence_store=evidence, apply=True)
        self.assertEqual(replay_a["outcomes"][0]["action_state"], "NO_RESULT")
        self.assertEqual(replay_a["outcomes"][0]["result"]["hit_count"], 0)

    def test_local_corpus_cycle_replay_fails_closed_on_checkpoint_corruption(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal()
        first = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        self.assertEqual(first["outcomes"][0]["status"], "SUCCEEDED")
        checkpoint_id = first["outcomes"][0]["result"]["local_corpus_checkpoint_id"]
        with closing(sqlite3.connect(index)) as db, db:
            db.execute("UPDATE discovery_checkpoints SET digest=? WHERE campaign=?", ("0" * 64, checkpoint_id))

        replay = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)
        self.assertNotEqual(replay["status"], "REPLAYED")
        self.assertEqual(replay["outcomes"][0]["status"], "BLOCKED")
        self.assertIn("local_corpus_checkpoint_invalid", replay["outcomes"][0]["blockers"])

    def test_local_corpus_replay_rejects_valid_but_replaced_checkpoint(self):
        _, _, index = self.corpus_index("Purocielo documentazione locale")
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal(goal="Zzz-not-present")
        first = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        self.assertEqual(first["outcomes"][0]["status"], "NO_RESULT")
        result = first["outcomes"][0]["result"]
        local_corpus.research(index, "Purocielo", [], evidence, result["local_corpus_checkpoint_id"], limit=5)

        replay = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)
        self.assertNotEqual(replay["status"], "REPLAYED")
        self.assertEqual(replay["outcomes"][0]["status"], "BLOCKED")
        self.assertIn("local_corpus_checkpoint_digest_mismatch", replay["outcomes"][0]["blockers"])

    def test_local_corpus_resume_after_checkpoint_does_not_repeat_search(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal()
        finish = research_state.finish_local_action
        calls = {"count": 0}

        def interrupted_finish(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("fixture interruption after corpus checkpoint")
            return finish(*args, **kwargs)

        with patch.object(research_state, "finish_local_action", side_effect=interrupted_finish):
            with self.assertRaisesRegex(RuntimeError, "fixture interruption"):
                run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        with patch.object(local_corpus, "research", side_effect=AssertionError("search replayed")):
            resumed = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                          evidence_store=evidence, apply=True)
        self.assertEqual(resumed["outcomes"][0]["status"], "SUCCEEDED")
        self.assertEqual(resumed["outcomes"][0]["result"]["hit_count"], 1)

    def test_local_corpus_resume_finalizes_persisted_failure_without_research_retry(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal()
        with patch.object(local_corpus, "research", side_effect=RuntimeError("fixture research failure")), \
                patch.object(research_state, "finish_local_action",
                             side_effect=RuntimeError("fixture interruption after failed checkpoint")):
            with self.assertRaisesRegex(RuntimeError, "after failed checkpoint"):
                run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        interrupted = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]
        self.assertEqual(interrupted["payload"]["result"]["status"], "FAILED")
        self.assertNotIn("local_corpus_checkpoint_sha256", interrupted["payload"]["result"])

        with patch.object(local_corpus, "research", side_effect=AssertionError("failed search retried")):
            resumed = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                          evidence_store=evidence, apply=True)
        self.assertEqual(resumed["outcomes"][0]["status"], "FAILED")
        self.assertEqual(resumed["outcomes"][0]["result"], interrupted["payload"]["result"])
        with closing(sqlite3.connect(self.ledger)) as db:
            state = db.execute("SELECT state FROM rcp_actions").fetchone()[0]
            payloads = [json.loads(row[0]) for row in db.execute(
                "SELECT payload_json FROM rcp_checkpoints WHERE campaign_id='c1' ORDER BY version"
            )]
        self.assertEqual(state, "FAILED")
        self.assertEqual(sum(payload.get("increment_kind") == "offline_action" for payload in payloads), 1)

    def test_local_corpus_resume_after_rcp_checkpoint_reuses_exact_result_and_checkpoint(self):
        _, _, index = self.corpus_index("Purocielo ottobre 1944 documento locale")
        self.corpus_campaign(index)
        self.track("corpus-b")
        evidence = self.evidence_store()
        proposal = self.corpus_proposal(variants=["ottobre"])
        finish = research_state.finish_local_action

        with patch.object(research_state, "finish_local_action",
                          side_effect=RuntimeError("fixture interruption after RCP checkpoint")):
            with self.assertRaisesRegex(RuntimeError, "after RCP checkpoint"):
                run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        interrupted = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]
        original_result = interrupted["payload"]["result"]
        self.assertEqual(interrupted["payload"]["increment_kind"], "offline_action")
        self.assertGreater(original_result["hit_count"], 1)

        with patch.object(local_corpus, "research", side_effect=AssertionError("completed search replayed")):
            resumed = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                          evidence_store=evidence, apply=True)
        self.assertEqual(resumed["outcomes"][0]["status"], "SUCCEEDED")
        self.assertEqual(resumed["outcomes"][0]["result"], original_result)
        self.assertIs(research_state.finish_local_action, finish)
        with closing(sqlite3.connect(self.ledger)) as db:
            payloads = [json.loads(row[0]) for row in db.execute(
                "SELECT payload_json FROM rcp_checkpoints WHERE campaign_id='c1' ORDER BY version"
            )]
        self.assertEqual(sum(payload.get("increment_kind") == "offline_action" for payload in payloads), 1)

        other = self.corpus_proposal(track="corpus-b", goal="locale")
        run_campaign_cycle(self.ledger, "c1", [other], source_registry=self.registry,
                           evidence_store=evidence, apply=True)
        replay_proposal = {**proposal, "reason": "repeat after persisted checkpoint"}
        index_before_replay = index.read_bytes()
        with patch.object(local_corpus, "research", side_effect=AssertionError("completed search replayed")):
            replay = run_campaign_cycle(self.ledger, "c1", [replay_proposal], source_registry=self.registry,
                                        evidence_store=evidence, apply=True)
        self.assertEqual(replay["status"], "REPLAYED")
        self.assertTrue(replay["idempotent"])
        self.assertEqual(replay["outcomes"][0]["result"], original_result)
        self.assertEqual(index.read_bytes(), index_before_replay)

    def test_local_corpus_terminal_recovery_is_idempotent_and_preserves_original_results(self):
        _, _, index = self.corpus_index("Purocielo ottobre 1944 documento locale")
        self.corpus_campaign(index)
        self.track("corpus-b")
        evidence = self.evidence_store()
        proposal = self.corpus_proposal(goal="Purocielo", variants=["ottobre"])
        first = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        first_result = first["outcomes"][0]["result"]
        self.assertGreater(first_result["hit_count"], 1)
        self.assertEqual(len({hit["document_id"] for hit in first_result["hits"]}), 1)

        other = self.corpus_proposal(track="corpus-b", goal="locale")
        self.assertEqual(run_campaign_cycle(
            self.ledger, "c1", [other], source_registry=self.registry, evidence_store=evidence, apply=True,
        )["outcomes"][0]["status"], "SUCCEEDED")
        checkpoint_before = research_state.resume_campaign(self.ledger, "c1")["checkpoint"]["version"]
        index_before = index.read_bytes()

        with patch.object(local_corpus, "research", side_effect=AssertionError("completed action replayed")):
            replay = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                        evidence_store=evidence, apply=True)

        self.assertEqual(replay["status"], "REPLAYED")
        self.assertTrue(replay["idempotent"])
        self.assertEqual(replay["outcomes"][0]["status"], "ALREADY_TERMINAL")
        self.assertEqual(replay["outcomes"][0]["result"], first_result)
        self.assertEqual(replay["outcomes"][0]["result"]["hit_count"], first_result["hit_count"])
        self.assertEqual(research_state.resume_campaign(self.ledger, "c1")["checkpoint"]["version"],
                         checkpoint_before)
        self.assertEqual(index.read_bytes(), index_before)

    def test_local_corpus_resume_blocks_if_bound_index_checkpoint_disappears(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal()
        finish = research_state.finish_local_action
        calls = {"count": 0}

        def interrupted_finish(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("fixture interruption after RCP checkpoint")
            return finish(*args, **kwargs)

        with patch.object(research_state, "finish_local_action", side_effect=interrupted_finish):
            with self.assertRaisesRegex(RuntimeError, "fixture interruption"):
                run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        with closing(sqlite3.connect(index)) as db, db:
            db.execute("DELETE FROM discovery_checkpoints")
            db.execute("DELETE FROM discovery_checkpoint_versions")
        with patch.object(local_corpus, "research", side_effect=AssertionError("checkpoint replayed")):
            resumed = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                          evidence_store=evidence, apply=True)
        self.assertEqual(resumed["outcomes"][0]["status"], "BLOCKED")
        self.assertIn("local_corpus_checkpoint_unavailable", resumed["outcomes"][0]["blockers"])

    def test_local_corpus_checkpoints_are_isolated_by_workspace_and_campaign(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal()
        first = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        first_checkpoint_id = first["outcomes"][0]["result"]["local_corpus_checkpoint_id"]

        self.ledger = self.root / "isolated-research.sqlite"
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="another-fixture-workspace",
            binding={"kind": "fixture", "ref": "another-ledger"},
        )
        self.workspace_id = workspace["workspace_id"]
        self.corpus_campaign(index)
        second = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)
        second_checkpoint_id = second["outcomes"][0]["result"]["local_corpus_checkpoint_id"]

        self.assertNotEqual(first_checkpoint_id, second_checkpoint_id)
        self.assertEqual(local_corpus.recover_research(index, first_checkpoint_id, evidence)["checkpoint_count"], 1)
        self.assertEqual(local_corpus.recover_research(index, second_checkpoint_id, evidence)["checkpoint_count"], 1)
        with closing(sqlite3.connect(index)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM discovery_checkpoints").fetchone()[0], 2)

    def test_local_corpus_operation_failure_is_distinct_from_empty_result(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        proposal = self.corpus_proposal()
        with patch.object(local_corpus, "research", side_effect=RuntimeError("fixture failure")):
            result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                        evidence_store=evidence, apply=True)
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["outcomes"][0]["status"], "FAILED")
        self.assertEqual(result["outcomes"][0]["result"]["status"], "FAILED")
        self.assertEqual(result["outcomes"][0]["result"]["error_type"], "RuntimeError")
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT state,max_cost FROM rcp_actions").fetchone(),
                             ("FAILED", 0))

    def test_local_corpus_preview_and_missing_evidence_store_do_not_search(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        proposal = self.corpus_proposal()
        evidence = self.evidence_store()
        evidence_before = evidence.read_bytes()
        index_before = index.read_bytes()
        preview = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                     evidence_store=evidence, apply=False)
        self.assertEqual(preview["outcomes"][0]["status"], "PREVIEW")
        self.assertEqual(preview["outcomes"][0]["result"]["status"], "PREVIEW_ONLY")
        self.assertFalse(preview["persisted"])
        self.assertEqual(index.read_bytes(), index_before)
        self.assertEqual(evidence.read_bytes(), evidence_before)
        self.assertIsNone(research_state.resume_campaign(self.ledger, "c1")["checkpoint"])

        missing_store = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                           evidence_store=None, apply=True)
        self.assertEqual(missing_store["outcomes"][0]["blockers"], ["bound_evidence_store_unavailable"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)
        self.assertEqual(index.read_bytes(), index_before)

    def test_local_corpus_scope_payload_and_fingerprint_fail_closed(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index, allowed=False)
        evidence = self.evidence_store()
        result = run_campaign_cycle(self.ledger, "c1", [self.corpus_proposal()],
                                    source_registry=self.registry, evidence_store=evidence, apply=True)
        self.assertEqual(result["outcomes"][0]["blockers"], ["mandate_scope_denied"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

        # A separate mandate and index verify malformed payload and stale index bindings.
        self.ledger = self.root / "second-research.sqlite"
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="fixture-workspace-2",
            binding={"kind": "fixture", "ref": "ledger-2"},
        )
        self.workspace_id = workspace["workspace_id"]
        workspace_root = local_corpus.inventory(index)["settings"]["root"]
        self.campaign(budget=0, scope={"allowed_runners": [self.CORPUS_RUNNER], "allowed_sources": [],
                                       "memory": {"database": str(self.root / "evidence.sqlite"),
                                                  "local_corpus_index": str(index),
                                                  "workspace_root": workspace_root}},
                      config={"max_requests": 0,
                              "memory": {"database": str(self.root / "evidence.sqlite"),
                                         "local_corpus_index": str(index),
                                         "workspace_root": workspace_root}})
        self.track("corpus")
        invalid = [self.corpus_proposal(variants=["a", "b", "c", "d", "e"]),
                   self.corpus_proposal(unapproved_field="reject")]
        stale = self.corpus_proposal(index_fingerprint="0" * 64)
        for proposal in [*invalid, stale]:
            outcome = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                         evidence_store=evidence, apply=True)["outcomes"][0]
            self.assertEqual(outcome["status"], "BLOCKED")
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.execute("UPDATE campaign_mandates SET payload=? WHERE campaign_id='c1'",
                       (json.dumps({"max_requests": 0,
                                     "memory": {"database": str(self.root / "evidence.sqlite"),
                                                "local_corpus_index": str(self.root / "other-index.sqlite"),
                                                "workspace_root": workspace_root}},
                                   sort_keys=True),))
        misbound = run_campaign_cycle(self.ledger, "c1", [self.corpus_proposal()],
                                      source_registry=self.registry, evidence_store=evidence, apply=True)
        self.assertEqual(misbound["outcomes"][0]["blockers"], ["local_corpus_index_not_authorized"])
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.execute("UPDATE campaign_mandates SET payload=? WHERE campaign_id='c1'",
                       (json.dumps({"max_requests": 0,
                                     "memory": {"database": str(self.root / "other-evidence.sqlite"),
                                                "local_corpus_index": str(index),
                                                "workspace_root": workspace_root}}, sort_keys=True),))
        evidence_mismatch = run_campaign_cycle(self.ledger, "c1", [self.corpus_proposal()],
                                               source_registry=self.registry, evidence_store=evidence,
                                               apply=True)
        self.assertEqual(evidence_mismatch["outcomes"][0]["blockers"],
                         ["local_corpus_evidence_store_not_authorized"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_budget_reservations").fetchone()[0], 0)

    def test_local_corpus_rejects_campaign_root_outside_mandate_binding(self):
        _, _, index = self.corpus_index()
        self.corpus_campaign(index)
        evidence = self.evidence_store()
        with closing(sqlite3.connect(self.ledger)) as db, db:
            row = db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id='m1'").fetchone()
            mandate_payload = json.loads(row[0])
            mandate_payload["scope"]["memory"]["workspace_root"] = str(self.root / "other-workspace")
            db.execute("UPDATE rcp_mandates SET payload_json=? WHERE mandate_id='m1'",
                       (json.dumps(mandate_payload, sort_keys=True),))

        result = run_campaign_cycle(self.ledger, "c1", [self.corpus_proposal()], source_registry=self.registry,
                                    evidence_store=evidence, apply=True)
        self.assertEqual(result["outcomes"][0]["blockers"], ["local_corpus_workspace_not_authorized"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

    def test_local_corpus_index_unavailable_and_changed_fingerprint_block(self):
        _, page, index = self.corpus_index()
        missing_index = self.root / "missing-index.sqlite"
        self.corpus_campaign(missing_index)
        evidence = self.evidence_store()
        missing = run_campaign_cycle(self.ledger, "c1", [self.corpus_proposal()],
                                     source_registry=self.registry, evidence_store=evidence, apply=True)
        self.assertEqual(missing["outcomes"][0]["status"], "BLOCKED")
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

        self.ledger = self.root / "third-research.sqlite"
        research_state.initialize(self.ledger, create=True)
        workspace = research_state.register_workspace(
            self.ledger, provider="local", workspace_ref="fixture-workspace-3",
            binding={"kind": "fixture", "ref": "ledger-3"},
        )
        self.workspace_id = workspace["workspace_id"]
        workspace_root = local_corpus.inventory(index)["settings"]["root"]
        self.campaign(budget=0, scope={"allowed_runners": [self.CORPUS_RUNNER], "allowed_sources": [],
                                       "memory": {"database": str(self.root / "evidence.sqlite"),
                                                  "local_corpus_index": str(index),
                                                  "workspace_root": workspace_root}},
                      config={"max_requests": 0,
                              "memory": {"database": str(self.root / "evidence.sqlite"),
                                         "local_corpus_index": str(index),
                                         "workspace_root": workspace_root}})
        self.track("corpus")
        proposal = self.corpus_proposal()
        first = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                   evidence_store=evidence, apply=True)
        self.assertEqual(first["outcomes"][0]["status"], "SUCCEEDED")
        page.write_text(json.dumps({
            "@type": "ProcessedDocumentText", "source_document_id": self.DOCUMENT_ID,
            "transcription_method": "fixture_ocr_unreviewed", "text": "updated local index content",
            "text_sha256": hashlib.sha256(b"updated local index content").hexdigest(),
            "review_status": "unreviewed",
        }), encoding="utf-8")
        local_corpus.update(page.parents[1], index)

        changed = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                     evidence_store=evidence, apply=True)
        self.assertEqual(changed["outcomes"][0]["status"], "BLOCKED")
        self.assertEqual(changed["outcomes"][0]["result"]["status"], "BLOCKED")
        self.assertTrue(any("fingerprint" in item for item in changed["outcomes"][0]["result"]["blockers"]))

    def test_missing_document_or_store_blocks_before_action_creation(self):
        self.campaign(budget=0, scope={"allowed_runners": [self.DOCUMENT_RUNNER], "allowed_sources": []})
        self.track("document")
        absent_document = self.document_proposal() | {"payload": {"source_document_id": "local-source:missing"}}
        for index, evidence in enumerate((None, self.evidence_store())):
            with self.subTest(evidence=evidence):
                proposal = absent_document | {"reason": f"missing document case {index}"}
                result = run_campaign_cycle(self.ledger, "c1", [proposal],
                                            source_registry=self.registry, evidence_store=evidence, apply=True)
                self.assertEqual(result["outcomes"][0]["status"], "BLOCKED")
                with closing(sqlite3.connect(self.ledger)) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_checkpoints").fetchone()[0], index + 1)
        invalid_payloads = [
            {"source_document_id": self.DOCUMENT_ID, "database": str(self.root / "x.sqlite")},
            {"source_document_id": "https://example.org/document"},
            {"source_document_id": " " + self.DOCUMENT_ID},
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                proposal = self.document_proposal() | {"payload": payload}
                result = run_campaign_cycle(self.ledger, "c1", [proposal], source_registry=self.registry,
                                            evidence_store=self.evidence_store(), apply=True)
                self.assertEqual(result["outcomes"][0]["status"], "BLOCKED")
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)

    def test_local_document_runner_excluded_by_mandate_scope_creates_no_action(self):
        self.campaign(budget=0, scope={"allowed_runners": ["local-deduplicate"], "allowed_sources": []})
        self.track("document")
        evidence = self.evidence_store()
        result = run_campaign_cycle(self.ledger, "c1", [self.document_proposal()],
                                    source_registry=self.registry, evidence_store=evidence, apply=True)
        self.assertEqual(result["outcomes"][0]["status"], "BLOCKED")
        self.assertEqual(result["outcomes"][0]["blockers"], ["mandate_scope_denied"])
        with closing(sqlite3.connect(self.ledger)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_actions").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_budget_reservations").fetchone()[0], 0)
        self.assertEqual(research_state.audit(self.ledger)["mandates"][0]["budget_used"], 0)

    def test_cycle_cli_resolves_separate_databases_from_verified_binding(self):
        root = self.root / "bound-workspace"
        root.mkdir()
        ledger = root / "research.sqlite"
        evidence = root / "evidence.sqlite"
        registry = root / "sources.yaml"
        registry.write_text("sources: []\n", encoding="utf-8")
        research_state.initialize(ledger, create=True)
        workspace = research_state.register_workspace(
            ledger, provider="local", workspace_ref=str(root),
            binding={"research_state_database": str(ledger), "evidence_store_database": str(evidence)},
        )
        research_state.create_mandate(
            ledger, mandate_id="m-cli", workspace_id=workspace["workspace_id"], objective_ref="T176.1 fixture",
            consent_ref="fixture-consent", scope={"allowed_runners": [self.DOCUMENT_RUNNER], "allowed_sources": []},
            budget_limit=0, actor="test",
        )
        research_state.create_campaign(ledger, campaign_id="c-cli", mandate_id="m-cli", parent_campaign_id=None,
                                       config={"max_requests": 0}, max_attempts=0)
        research_state.create_track(ledger, track_id="t-cli", campaign_id="c-cli", question="document",
                                    scope={}, gaps=[])
        store = SQLiteEvidenceStore(evidence)
        store.init_schema()
        store.insert_source_document("fixture-run", SourceDocument(
            document_id=self.DOCUMENT_ID, source_id="local_docx", content_hash="document-sha256",
            metadata={"review_status": "unreviewed"},
        ))
        proposals = root / "proposals.json"
        proposals.write_text(json.dumps([self.document_proposal("t-cli")]), encoding="utf-8")
        args = build_parser().parse_args(["research", "cycle", "--database", str(ledger), "--campaign-id", "c-cli",
                                          "--proposals-json", str(proposals), "--source-registry", str(registry),
                                          "--apply"])
        output = io.StringIO()
        with patch.dict("os.environ", {"MEMORIA_DATA_ROOT": str(root)}, clear=False), redirect_stdout(output):
            self.assertEqual(args.handler(args), 0)
        self.assertEqual(json.loads(output.getvalue())["outcomes"][0]["status"], "SUCCEEDED", output.getvalue())
        binding_path = root / ".memoria-workspace-binding.json"
        alternate_evidence = root / "evidence-alternative.sqlite"
        alternate_store = SQLiteEvidenceStore(alternate_evidence)
        alternate_store.init_schema()
        alternate_store.insert_source_document("alternate-fixture-run", SourceDocument(
            document_id=self.DOCUMENT_ID, source_id="local_docx", content_hash="alternate-document-sha256",
            metadata={"review_status": "unreviewed"},
        ))

        def rebind_evidence(database):
            value = json.loads(binding_path.read_text(encoding="utf-8"))
            value["binding"]["evidence_store_database"] = str(database)
            value["binding_sha256"] = hashlib.sha256(json.dumps(
                value["binding"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest()
            binding_path.write_text(json.dumps(value), encoding="utf-8")

        for database, expected_error in (
                (root / "missing.sqlite", "Bound RCP ledger and Evidence Store must both be available"),
                (alternate_evidence, "Workspace binding does not match the RCP ledger registration")):
            with self.subTest(database=database):
                rebind_evidence(database)
                ledger_before = ledger.read_bytes()
                evidence_before = evidence.read_bytes()
                alternate_before = alternate_evidence.read_bytes()
                args = build_parser().parse_args([
                    "research", "cycle", "--database", str(ledger), "--campaign-id", "c-cli",
                    "--proposals-json", str(proposals), "--source-registry", str(registry), "--apply",
                ])
                errors = io.StringIO()
                with patch.dict("os.environ", {"MEMORIA_DATA_ROOT": str(root)}, clear=False), \
                        redirect_stderr(errors):
                    self.assertEqual(args.handler(args), 2)
                self.assertIn(expected_error, errors.getvalue())
                self.assertEqual(ledger.read_bytes(), ledger_before)
                self.assertEqual(evidence.read_bytes(), evidence_before)
                self.assertEqual(alternate_evidence.read_bytes(), alternate_before)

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
                    "payload": {"authorized": True, "source_id": "open_library", "queries": ["fixture"],
                                "max_requests": 1, "max_pages": 1},
                    "reason": "fixture interrupted dispatch", "attempt_id": "interrupted-attempt"}
        calls = []

        def interrupted(_payload):
            calls.append("called")
            raise TimeoutError("fixture timeout after reservation")

        result = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            executor=interrupted,
        )
        self.assertEqual(result["status"], "INDETERMINATE")
        replay = dispatch_ready_action(
            self.ledger, "c1", proposal, source_registry=self.registry,
            authorization_ref="fixture-consent", runtime_verified=True,
            executor=interrupted,
        )
        self.assertEqual(replay["blockers"], ["action_not_dispatchable"])
        self.assertEqual(len(calls), 1)
        mandate = research_state.audit(self.ledger)["mandates"][0]
        self.assertEqual(mandate["budget_used"], 1)
        self.assertEqual(mandate["budget_remaining"], 1)


if __name__ == "__main__":
    unittest.main()
