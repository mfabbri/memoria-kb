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
from caduti_fonti_report.document_analysis.rcp_view import _compact, compact_view, encode
from caduti_fonti_report.document_analysis.research_import import retrieve_recorded_claims
from caduti_fonti_report.memoria_cli import build_parser

FETCH = "caduti_fonti_report.document_analysis.evidence_store_profile_status._fetch_records"


class RecordedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ResearchImportTests("test_preview_apply_repeat_and_retrieval")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def request_context(self, *, apply_claims: bool, extra: tuple = (), expected: int = 0):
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
            "--source-registry", str(self.fixture.registry), *extra])
        output = io.StringIO()
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(root)}, clear=False), redirect_stdout(output):
            code = args.handler(args)
        result = json.loads(output.getvalue())
        self.assertEqual(code, expected, result)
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

    def test_unknown_profile_id_is_refused_before_the_cycle(self):
        result = self.request_context(apply_claims=True, expected=2,
                                      extra=("--max-request-chars", "12000", "--recorded-profile", "event:fix"))
        self.assertEqual(result["blockers"], ["recorded_profile_unknown"])
        self.assertFalse((self.fixture.root / "workspace" / "risultati" / "research-state.sqlite").exists())

    def test_field_selection_is_checked_before_the_cycle(self):
        self.fixture.run_import(apply=True)
        store = "caduti_fonti_report.memoria_cli_research_group._workspace_evidence_store"
        chosen = ("--max-request-chars", "12000", "--recorded-profile", "event:fixture", "--recorded-field", "dat")
        for extra, blocker in ((chosen, "recorded_field_unknown"),
                               (("--recorded-field", "date"), "recorded_field_requires_recorded_profile")):
            with self.subTest(blocker), patch(store, return_value=self.fixture.db):
                shutil.rmtree(self.fixture.root / "workspace", ignore_errors=True)
                result = self.request_context(apply_claims=False, expected=2, extra=extra)
                self.assertEqual(result["blockers"], [blocker])

    def test_two_profiles_are_refused_before_the_cycle(self):
        result = self.request_context(apply_claims=True, expected=2, extra=(
            "--max-request-chars", "12000", "--recorded-profile", "event:fixture", "--recorded-profile", "event:x"))
        self.assertEqual(result["blockers"], ["recorded_profile_single_only"])
        self.assertFalse((self.fixture.root / "workspace" / "risultati" / "research-state.sqlite").exists())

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

    def test_claim_context_reaches_the_host_and_keeps_rows_apart(self):
        self.fixture.run_import(apply=True)
        records = _fetch_records(db_path=self.fixture.db, source_run_ids=[])
        original = next(r["payload"] for r in records if r["record_kind"] == "candidate_evidence_claim")
        noted = [{"record_kind": "candidate_evidence_claim", "payload": {**original, "context": text}}
                 for text in ("the quote alone does not name the place", original["evidence_span"])]
        with patch(FETCH, return_value=[*records, *noted]):
            recorded = retrieve_recorded_claims(database=self.fixture.db)
        rows = [row for row in recorded["profiles"][0]["fields"][0]["claims"] if row["claim_id"] == original["claim_id"]]
        self.assertIn("the quote alone does not name the place", [row.get("context") for row in rows])
        self.assertNotIn(original["evidence_span"], [row.get("context") for row in rows])

    def test_review_does_not_extend_to_a_row_with_another_quote(self):
        self.fixture.run_import(apply=True)
        records = _fetch_records(db_path=self.fixture.db, source_run_ids=[])
        original = next(r["payload"] for r in records if r["record_kind"] == "candidate_evidence_claim")
        other = {"record_kind": "candidate_evidence_claim",
                 "payload": {**original, "evidence_span": "another passage", "review_status": ["x"]}}
        with patch(FETCH, return_value=[*records, other]):
            recorded = retrieve_recorded_claims(database=self.fixture.db)
        rows = [row for row in recorded["profiles"][0]["fields"][0]["claims"] if row["claim_id"] == original["claim_id"]]
        reviewed = {row["quote"]: "review_decision" in row for row in rows}
        self.assertEqual(reviewed, {original["evidence_span"]: True, "another passage": False})
        compact_view({"evaluation_request": {"context": {"recorded_evidence": recorded}}}, 6000)


class CompactRecordedEvidenceTests(unittest.TestCase):
    ids = ("event:big", "person:fixture:a", "person:fixture:b")

    def result(self, page: str = ""):
        claim = {"claim_id": "claim:x", "value": "11 ottobre 1944", "review_status": "unreviewed",
                 "source_id": "fonte", "source_document_id": "local-source:" + "a" * 64, "quote": "frase " * 100}
        rows = [{"profile_id": profile_id, "fields": [
            {"field": f"campo.{n}", "differing_values": False, "claims": [claim]} for n in range(count)]}
            for profile_id, count in zip(self.ids, (30, 3, 3))]
        context = {"recorded_evidence": {"claim_count": 36, "profiles": rows}}
        if page:
            context["previous_increment"] = {"outcomes": [{"runner": "local-corpus-read", "result": {
                "pages": [{"page_id": "p1", "text": page, "char_offset": 0, "next_char_offset": None}]}}]}
        return {"status": "EVALUATION_REQUIRED", "evaluation_request": {"context": context}}

    def recorded(self, view, size):
        self.assertLessEqual(len(encode(view)), size)
        return view["evaluation_request"]["context"]["recorded_evidence"]

    def test_every_profile_is_indexed_and_no_claim_is_sent_unasked(self):
        recorded = self.recorded(compact_view(self.result(), 6000), 6000)
        self.assertEqual([row["profile_id"] for row in recorded["index"]], list(self.ids))
        self.assertEqual(recorded["index"][0]["claim_count"], 30)
        self.assertEqual(recorded["index"][0]["reviews"], {"unreviewed": 30})
        self.assertNotIn("profiles", recorded)

    def test_requested_profile_keeps_every_value_and_declares_missing_quotes(self):
        recorded = self.recorded(compact_view(self.result(), 4000, (self.ids[2],)), 4000)
        profile, = recorded["profiles"]
        self.assertEqual(profile["profile_id"], self.ids[2])
        claims = [claim for field in profile["fields"] for claim in field["claims"]]
        self.assertEqual(len(claims), 3)
        self.assertNotIn("omitted_fields", profile)
        self.assertTrue(all("quote" in claim or claim["quote_omitted"] for claim in claims))

    def test_quotes_and_agreeing_fields_are_cut_before_the_context_of_differing_ones(self):
        result = self.result()
        fields = result["evaluation_request"]["context"]["recorded_evidence"]["profiles"][1]["fields"]
        for field in fields:
            field["claims"] = [{**field["claims"][0], "context": "nota " * 100}]
        fields[0]["differing_values"] = True
        seen = set()
        for budget in range(2000, 7000, 100):
            view = compact_view(result, budget, (self.ids[1],))
            if view.get("status") == "BLOCKED":
                continue
            profile, = self.recorded(view, budget)["profiles"]
            claims = {field["field"]: field["claims"][0] for field in profile["fields"]}
            if len(claims) < 3:
                continue
            if any("context_omitted" in claim for claim in claims.values()):
                self.assertTrue(all("quote_omitted" in claim for claim in claims.values()), budget)
            if "context_omitted" in claims["campo.0"]:
                self.assertTrue(all("context_omitted" in claim for claim in claims.values()), budget)
            seen.add(sum("context" in claim for claim in claims.values()))
        self.assertEqual(seen, {0, 1, 2, 3})

    def test_only_the_requested_fields_are_sent_with_their_texts(self):
        result = self.result()
        view = compact_view(result, 4000, (self.ids[0],), ("campo.29", "campo.3"))
        profile, = self.recorded(view, 4000)["profiles"]
        self.assertEqual([field["field"] for field in profile["fields"]], ["campo.3", "campo.29"])
        self.assertTrue(all("quote" in field["claims"][0] for field in profile["fields"]))
        self.assertEqual(profile["unrequested_field_count"], 28)
        self.assertNotIn("omitted_fields", profile)

    def test_fields_that_do_not_fit_are_named(self):
        recorded = self.recorded(compact_view(self.result(), 4000, (self.ids[0],)), 4000)
        profile, = recorded["profiles"]
        self.assertTrue(profile["omitted_fields"])
        self.assertEqual(len(profile["fields"]) + len(profile["omitted_fields"]), 30)

    def test_differing_fields_are_cut_last_and_the_needed_budget_is_given(self):
        result = self.result()
        fields = result["evaluation_request"]["context"]["recorded_evidence"]["profiles"][0]["fields"]
        fields[-1]["differing_values"] = True
        profile, = self.recorded(compact_view(result, 4000, (self.ids[0],)), 4000)["profiles"]
        self.assertIn(fields[-1]["field"], [field["field"] for field in profile["fields"]])
        self.assertNotIn(fields[-1]["field"], profile["omitted_fields"])
        needed = profile["required_chars"]
        complete, = self.recorded(compact_view(result, needed, (self.ids[0],)), needed)["profiles"]
        self.assertNotIn("omitted_fields", complete)
        self.assertEqual(len(complete["fields"]), 30)

    def test_a_budget_above_the_needed_one_never_omits_again(self):
        result = self.result(page="x" * 4000)
        rows = result["evaluation_request"]["context"]["recorded_evidence"]["profiles"]
        rows.extend({**rows[2], "profile_id": f"person:many:{n}"} for n in range(30))
        complete = False
        for budget in range(6000, 24000, 150):
            profile, = self.recorded(compact_view(result, budget, (self.ids[0],)), budget)["profiles"]
            omitted = "omitted_fields" in profile
            self.assertFalse(complete and omitted, budget)
            complete = complete or not omitted
        self.assertTrue(complete)

    def test_a_budget_just_above_the_minimum_is_not_blocked_by_the_hint(self):
        result = self.result()
        ids = (self.ids[0],)
        minimum = next(n for n in range(500, 4000) if _compact(result, n, ids).get("status") != "BLOCKED")
        for budget in range(minimum, minimum + 60):
            if _compact(result, budget, ids).get("status") != "BLOCKED":
                self.assertNotEqual(compact_view(result, budget, ids).get("status"), "BLOCKED", budget)

    def test_many_profiles_shorten_the_index_instead_of_blocking(self):
        result = self.result()
        rows = result["evaluation_request"]["context"]["recorded_evidence"]["profiles"]
        rows.extend({**rows[2], "profile_id": f"person:many:{n}"} for n in range(300))
        recorded = self.recorded(compact_view(result, 6000, ("person:many:299",)), 6000)
        self.assertTrue(recorded["index_reduced"])
        self.assertEqual(len(recorded["index"]) + recorded["omitted_index_count"], 303)
        self.assertIn("person:many:299", [row["profile_id"] for row in recorded["index"]])

    def test_requested_claims_do_not_push_out_past_actions(self):
        result = self.result()
        result["evaluation_request"]["context"]["actions"] = [
            {"action_id": f"action:{n}", "track_id": "t", "reason": "r" * 150} for n in range(30)]
        view = compact_view(result, 8000, (self.ids[0],))
        self.recorded(view, 8000)
        self.assertEqual(len(view["evaluation_request"]["context"]["actions"]), 30)

    def test_recorded_claims_do_not_shrink_a_read_page(self):
        view = compact_view(self.result(page="x" * 3000), 6000)
        self.recorded(view, 6000)
        outcome = view["evaluation_request"]["context"]["previous_increment"]["outcomes"][0]
        self.assertEqual(len(outcome["result"]["pages"][0]["text"]), 3000)


if __name__ == "__main__":
    unittest.main()
