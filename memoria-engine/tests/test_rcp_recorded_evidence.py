"""G24: a later campaign receives the claims already on record."""
import hashlib
import io
import json
import os
import shutil
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import test_research_import as fixtures
from caduti_fonti_report.document_analysis.evidence_store_profile_status import _fetch_records
from caduti_fonti_report.document_analysis.rcp_view import compact_view, encode
from caduti_fonti_report.document_analysis.research_import import retrieve_recorded_claims
from caduti_fonti_report.memoria_cli import build_parser

FETCH = "caduti_fonti_report.document_analysis.evidence_store_profile_status._fetch_records"


class RecordedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ResearchImportTests("test_preview_apply_repeat_and_retrieval")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def request_context(self, *, apply_claims: bool):
        if apply_claims:
            self.fixture.run_import(apply=True)
        root = self.fixture.root / "workspace"
        (root / "database").mkdir(parents=True)
        (root / "risultati").mkdir()
        shutil.copyfile(self.fixture.db, root / "database" / "evidence.sqlite")
        original = "Ricerca sull'evento della fixture, senza richieste esterne."
        digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
        contract = {"schema_version": 1, "original_mandate": original, "authorization_ref": "sha256:" + digest,
                    "interpretation": {
                        "objective": "Evento fixture",
                        "entities": {"people": [], "events": [], "places": [], "periods": []},
                        "continuation": {"mode": "new", "parent_campaign_id": None},
                        "budget": {"status": "explicit", "max_external_requests": 0},
                        "sources": {"access": "public", "registry_source_ids": []},
                        "source_permissions": {}, "restrictions": [], "expected_results": [],
                        "stop_conditions": []}}
        path = root / "host-mandate.json"
        path.write_text(json.dumps(contract), encoding="utf-8")
        args = build_parser().parse_args([
            "research", "run", "--host-mandate-json", str(path),
            "--database", str(root / "risultati" / "research-state.sqlite"),
            "--source-registry", str(self.fixture.registry)])
        output = io.StringIO()
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), redirect_stdout(output):
            code = args.handler(args)
        result = json.loads(output.getvalue())
        self.assertEqual(code, 0, result)
        return result

    def test_request_carries_versions_with_provenance_and_review_state(self):
        result = self.request_context(apply_claims=True)
        recorded = result["evaluation_request"]["context"]["recorded_evidence"]
        self.assertEqual(recorded["claim_count"], 2)
        profile, = recorded["profiles"]
        self.assertEqual(profile["profile_id"], "event:fixture")
        field, = profile["fields"]
        self.assertEqual(field["field"], "date")
        self.assertTrue(field["differing_values"])
        versions = {item["value"]: item for item in field["claims"]}
        self.assertEqual(set(versions), {"0", "1"})
        self.assertEqual(versions["0"]["review_decision"], "accept_candidate")
        self.assertEqual(versions["1"]["review_decision"], "needs_more_evidence")
        self.assertEqual(versions["0"]["quote"], "Testimony 0")
        self.assertEqual(versions["0"]["source_id"], "cidra")
        self.assertTrue(versions["0"]["source_document_id"])

    def test_store_without_claims_adds_nothing(self):
        result = self.request_context(apply_claims=False)
        self.assertIsNone(result["evaluation_request"]["context"]["recorded_evidence"])

    def test_review_follows_the_reviewed_version_and_bad_records_are_counted(self):
        self.fixture.run_import(apply=True)
        original = retrieve_recorded_claims(database=self.fixture.db)
        claim = original["profiles"][0]["fields"][0]["claims"][0]
        base = {"claim_id": claim["claim_id"], "profile_id": "event:fixture", "field": "date",
                "source_document_id": claim["source_document_id"]}
        records = _fetch_records(db_path=self.fixture.db, source_run_ids=[])
        extra = [{"record_kind": "candidate_evidence_claim", "payload": {**base, "value": "changed"}},
                 {"record_kind": "candidate_evidence_claim", "payload": {**base, "profile_id": ["bad"]}},
                 {"record_kind": "historical_review_decision", "payload": {"decision": {
                     "claim_id": claim["claim_id"], "decision": "reject_candidate",
                     "source_claim": {**base, "value": claim["value"]}}}}]
        with patch(FETCH, return_value=records + extra):
            recorded = retrieve_recorded_claims(database=self.fixture.db)
        self.assertEqual(recorded["claim_count"], 3)
        self.assertEqual(recorded["skipped_record_count"], 1)
        rows = {row["value"]: row for row in recorded["profiles"][0]["fields"][0]["claims"]}
        self.assertNotIn("review_decision", rows["changed"])
        self.assertEqual(rows[claim["value"]]["review_decisions"], ["accept_candidate", "reject_candidate"])


class CompactRecordedEvidenceTests(unittest.TestCase):
    def result(self, profiles: int):
        claim = {"claim_id": "claim:x", "value": "11 ottobre 1944", "review_status": "unreviewed",
                 "source_id": "fonte", "source_document_id": "local-source:" + "a" * 64, "quote": "frase " * 300}
        rows = [{"profile_id": f"person:fixture:{n}", "fields": [
            {"field": "death.date", "differing_values": False, "claims": [claim]}]} for n in range(profiles)]
        return {"status": "EVALUATION_REQUIRED", "evaluation_request": {"context": {
            "recorded_evidence": {"claim_count": profiles, "profiles": rows}}}}

    def test_quotes_are_dropped_before_versions_and_the_cut_is_declared(self):
        view = compact_view(self.result(3), 3000)
        recorded = view["evaluation_request"]["context"]["recorded_evidence"]
        self.assertLessEqual(len(encode(view)), 3000)
        self.assertEqual(len(recorded["profiles"]), 3)
        self.assertTrue(recorded["omitted_quotes"])
        self.assertNotIn("quote", recorded["profiles"][0]["fields"][0]["claims"][0])

    def test_profiles_that_do_not_fit_are_named(self):
        view = compact_view(self.result(40), 3000)
        recorded = view["evaluation_request"]["context"]["recorded_evidence"]
        self.assertLessEqual(len(encode(view)), 3000)
        self.assertEqual(recorded["claim_count"], 40)
        self.assertEqual(len(recorded["profiles"]) + recorded["omitted_profile_count"], 40)

    def test_a_larger_budget_recovers_profiles(self):
        recorded = compact_view(self.result(40), 40000)["evaluation_request"]["context"]["recorded_evidence"]
        self.assertEqual(len(recorded["profiles"]), 40)
        self.assertNotIn("omitted_profile_count", recorded)


if __name__ == "__main__":
    unittest.main()
