"""The research host searches a registry source by name, including a battle name, within its budget."""
import io
import json
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from caduti_fonti_report.document_analysis.research_orchestrator import native_runner_executors
from caduti_fonti_report.memoria_cli import build_parser
from tests.test_rcp_reading import REGISTRY, ScriptedHost, research_cli

RESULTS = ('<html><a href="/cerca/?page=2">2</a><a href="/persona/?id=1">Rossi Mario</a>'
           '<a href="/persona/?id=2">Rossi Mario</a><a href="https://example.org/persona/3">fuori</a>'
           '<a href="/login/">login</a></html>')
NONE = "<html><p>Nessun risultato</p><a href='/login/'>login</a></html>"
SEARCH = "rcp-source-search"


class SearchHost(ScriptedHost):
    permissions = ["search"]
    refusal = None

    def run(self, response=None, expected=0):
        expected = 2 if self.refusal else expected
        if not getattr(self, "prepared", False):
            self.prepared, self.status = True, None
            mandate = json.loads(self.mandate.read_text(encoding="utf-8"))
            mandate["interpretation"]["sources"]["registry_source_ids"] = ["partigiani_italia"]
            mandate["interpretation"]["source_permissions"] = {"partigiani_italia": self.permissions}
            self.mandate.write_text(json.dumps(mandate), encoding="utf-8")
        def executors(data_root, **options):
            options["fetch_by_runner"] = {SEARCH: self.fetch}
            return native_runner_executors(data_root, **options)

        arguments = ["research", "run", "--host-mandate-json", str(self.mandate),
                     "--database", str(self.ledger), "--source-registry", str(REGISTRY)]
        if response is not None:
            path = self.root / "response.json"
            path.write_text(json.dumps({"schema_version": 1, "base_context_sha256": self.request["context_sha256"],
                                        "decision": "continue", "rationale": "fixture", **response}),
                            encoding="utf-8")
            arguments += ["--evaluation-response-json", str(path)]
        args = build_parser().parse_args(arguments)
        output = io.StringIO()
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False), \
                patch.object(research_cli, "native_runner_executors", side_effect=executors), \
                patch("time.sleep"), redirect_stdout(output):
            code = args.handler(args)
        assert code == expected, output.getvalue()
        if self.refusal:
            return {}
        return json.loads(output.getvalue())

    def fetch(self, url):
        self.fetched.append(url)
        if self.status:
            raise urllib.error.HTTPError(url, self.status, "stop", {}, None)
        return self.page if self.page is not None else RESULTS

    def search(self, **fields):
        self.act(SEARCH, {"source_id": "partigiani_italia", "fields": fields})
        return self.context()["previous_increment"]["outcomes"][0]


class RcpSourceSearchTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.host = SearchHost(Path(temporary.name) / "workspace")
        self.host.open_track()

    def test_battle_name_search_returns_candidates_and_charges_once(self):
        payload = self.host.context()["action_payloads"][SEARCH]
        self.assertIn("nome_batt", payload["search_sources"]["partigiani_italia"]["fields"])
        result = self.host.search(nome_batt="Rico")["result"]
        sent = parse_qs(urlsplit(self.host.fetched[0]).query)
        self.assertEqual((sent["nome_batt"], sent["cmd"]), (["Rico"], ["CERCA"]))
        self.assertNotIn("name_field", sent)
        # Two records with one name stay two candidates; pagination, login and other hosts are not candidates.
        self.assertEqual(result["candidate_count"], 2)
        self.assertFalse(result["claim_eligible"])
        self.assertEqual(self.host.context()["budget_remaining"], 2)
        self.assertEqual(self.host.context()["tracks"][-1]["status"], "open")
        self.host.search(nome_batt="Rico")
        self.assertEqual((len(self.host.fetched), self.host.context()["budget_remaining"]), (1, 2))
        # After other work, asking again gets what is on record.
        self.host.act("local-corpus-research", {"goal": "Marcone", "variants": []})
        self.host.open_track()
        again = self.host.search(nome_batt="Rico")
        self.assertEqual((again["status"], again["result"]["candidate_count"]), ("ALREADY_CONSULTED", 2))
        self.assertEqual(len(self.host.fetched), 1)

    def test_only_an_explicit_none_is_a_no_result(self):
        self.host.page = NONE
        self.assertEqual(self.host.search(cognome="Rossi")["result"]["status"], "no_result")
        self.host.page = "<html>manutenzione, login</html>"
        outcome = self.host.search(cognome="Bianchi")
        self.assertEqual(outcome["status"], "FAILED")
        self.assertIn("unrecognized_result_page", json.dumps(outcome))

    def test_a_result_count_or_a_hidden_phrase_is_not_an_absence(self):
        pages = ("<html>Trovati 10 risultati<a href='https://[x'>x</a></html>",
                 "<html>1.000 risultati</html>",
                 "<html><template><p>Nessun risultato</p></template><div></div></html>")
        for number, page in enumerate(pages):
            self.host.page = page
            outcome = self.host.search(cognome=f"Rossi{number}")
            self.assertEqual(outcome["status"], "FAILED", page)
            self.assertIn("unrecognized_result_page", json.dumps(outcome))

    def test_the_portal_counter_gives_the_total_and_the_absence(self):
        self.host.page = "<html>Risultati trovati (0)</html>"
        self.assertEqual(self.host.search(cognome="Rossi")["result"]["status"], "no_result")
        self.host.page = "<html>Risultati trovati (125)<a href='/persona/?id=1'>Rossi Mario Rico</a></html>"
        result = self.host.search(cognome="Bianchi")["result"]
        self.assertEqual((result["total_results"], result["candidate_count"], result["possibly_truncated"]),
                         (125, 1, True))

    def test_a_denial_stops_the_source(self):
        self.host.status = 429
        self.host.search(cognome="Rossi")
        self.host.act(SEARCH, {"source_id": "partigiani_italia", "fields": {"cognome": "Bianchi"}})
        self.assertIn("consultation_source_stopped", json.dumps(self.host.request))
        self.assertEqual((len(self.host.fetched), self.host.context()["budget_remaining"]), (1, 2))

    def test_fields_outside_the_source_declaration_are_never_sent(self):
        for fields in ({"cmd": "x", "cognome": "Rossi"}, {"luogo": "Faenza"}, {"cognome": " "}, {}):
            self.host.act(SEARCH, {"source_id": "partigiani_italia", "fields": fields})
        self.host.act(SEARCH, {"source_id": "cidra", "fields": {"cognome": "Rossi"}})
        self.assertEqual((self.host.fetched, self.host.context()["budget_remaining"]), ([], 3))


class RcpSourceSearchPermissionTests(unittest.TestCase):
    def test_a_source_is_not_searched_without_the_search_permission(self):
        class Consulting(SearchHost):
            permissions, refusal = ["consult"], "host_mandate_source_capability_unavailable"

        errors = io.StringIO()
        with tempfile.TemporaryDirectory() as temporary, redirect_stderr(errors):
            host = Consulting(Path(temporary) / "workspace")
        self.assertIn(host.refusal, errors.getvalue())
        self.assertEqual(host.fetched, [])


if __name__ == "__main__":
    unittest.main()
