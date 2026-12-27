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
from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis.research_integration import build_context_page
from caduti_fonti_report.document_analysis.research_orchestrator import native_runner_executors
from caduti_fonti_report.memoria_cli import build_parser
from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class ResearchCycleEndToEndTests(unittest.TestCase):
    def test_run_starts_campaign_inside_persisted_mandate_without_budget_reset(self):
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
            self.assertEqual(resumed["mandate_id"], "m-persisted-start")
            self.assertEqual(len(resumed["checkpoint"]["payload"]["outcomes"]), 0)
            with closing(sqlite3.connect(ledger)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_mandates").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_campaigns").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rcp_tracks").fetchone()[0], 1)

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
            self.assertEqual(track_states["internet-archive"], "awaiting_review")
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
