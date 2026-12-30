"""A scripted host that only uses `research run` can read corpus pages and consult public URLs."""
import hashlib
import io
import json
import os
import sqlite3
import tempfile
import unittest
import urllib.error
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report import memoria_cli_research_group as research_cli
from caduti_fonti_report.document_analysis import local_corpus, research_state
from caduti_fonti_report.document_analysis.rcp_reading import _allowed_links, _pdf_excerpt, read_corpus_pages
from caduti_fonti_report.document_analysis.research_orchestrator import native_runner_executors
from caduti_fonti_report.memoria_cli import build_parser
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore

REGISTRY = Path(__file__).resolve().parents[2] / "memoria-sources/registry/camalanca_fonti.yaml"
BASE = "https://www.ciportanovia.it/le-fucilazioni/"
PERSON = BASE + "al-poligono-di-tiro/bergonzoni-guido"
MISSING = BASE + "al-poligono-di-tiro/missing"
PAGE_TEXT = "Ca' di Marcone: Dino, Saetta e William."
DENIED = BASE + "al-poligono-di-tiro/denied"


class ScriptedHost:
    """Drive the CLI exactly as the host LLM does: read a request, answer with its digest."""

    def __init__(self, root: Path):
        self.root = root
        self.fetched = []
        self.ledger = root / "risultati" / "research-state.sqlite"
        self.ledger.parent.mkdir(parents=True)
        evidence = root / "database" / "evidence.sqlite"
        evidence.parent.mkdir(parents=True)
        SQLiteEvidenceStore(evidence).init_schema()
        processed = root / "documenti_processati"
        processed.mkdir()
        (processed / "galassi.text.json").write_text(json.dumps({
            "@type": "ProcessedDocumentText", "source_document_id": "fixture:galassi",
            "transcription_method": "fixture_ocr_unreviewed", "text": PAGE_TEXT,
            "text_sha256": hashlib.sha256(PAGE_TEXT.encode()).hexdigest(), "review_status": "unreviewed",
        }), encoding="utf-8")
        (root / "derived_indexes").mkdir()
        local_corpus.update(root, root / "derived_indexes" / "ocr-search.sqlite")
        research_state.initialize(self.ledger, create=True)
        research_state.register_workspace(
            self.ledger, provider="local", workspace_ref=str(root),
            binding={"research_state_database": str(self.ledger), "evidence_store_database": str(evidence)},
        )
        original = "Verifica i morti di Ca' di Marcone; tre richieste esterne."
        self.mandate = root / "host-mandate.json"
        self.mandate.write_text(json.dumps({
            "schema_version": 1, "original_mandate": original,
            "authorization_ref": "sha256:" + hashlib.sha256(original.encode("utf-8")).hexdigest(),
            "interpretation": {
                "objective": "Ca' di Marcone deaths",
                "entities": {"people": [], "events": ["Ca' di Marcone"], "places": ["Purocielo"],
                             "periods": ["1944"]},
                "continuation": {"mode": "new", "parent_campaign_id": None},
                "budget": {"status": "explicit", "max_external_requests": 3},
                "sources": {"access": "public", "registry_source_ids": ["ci_portano_via"]},
                "source_permissions": {"ci_portano_via": ["consult"]},
                "restrictions": [], "expected_results": ["Names"], "stop_conditions": ["Assessed"],
            },
        }, ensure_ascii=False), encoding="utf-8")
        self.request = self.run()

    def fetch(self, url):
        self.fetched.append(url)
        if url == MISSING:
            raise urllib.error.HTTPError(url, 404, "missing", {}, None)
        if url == DENIED:
            raise urllib.error.HTTPError(url, 403, "denied", {}, None)
        return ('<html><script>hidden()</script><h1>Bergonzoni Guido</h1><p>Fucilato il 20 ottobre.</p>'
                '<a href="../al-poligono-di-tiro/altro">altro</a><a href="https://example.org/x">fuori</a></html>')

    def run(self, response=None, expected=0):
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

        def executors(data_root, **options):
            options["fetch_by_runner"] = {"rcp-public-consult": self.fetch}
            return native_runner_executors(data_root, **options)

        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False), \
                patch.object(research_cli, "native_runner_executors", side_effect=executors), \
                redirect_stdout(output):
            code = args.handler(args)
        assert code == expected, output.getvalue()
        return json.loads(output.getvalue())

    def act(self, runner, payload):
        self.request = self.run({"actions": [{
            "track_id": self.track, "capability": runner, "runner": runner, "payload": payload,
            "reason": "read the evidence", "priority": 1, "expected_gain": 0.5}]})
        return self.request

    def open_track(self):
        self.request = self.run({"actions": [], "track_proposals": [{
            "question": "Who died at Ca' di Marcone?", "gaps": ["names"], "priority": 50,
            "rationale": "fixture", "evidence_refs": []}]})
        self.track = self.request["last_increment"]["tracks"][0]["track_id"]

    def context(self):
        return self.request["evaluation_request"]["context"]


class RcpReadingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.host = ScriptedHost(Path(temporary.name) / "workspace")
        self.host.open_track()

    def test_request_describes_the_reading_actions(self):
        payloads = self.host.context()["action_payloads"]
        self.assertEqual(set(payloads), {"local-corpus-research", "local-corpus-read", "rcp-public-consult"})
        self.assertIn(BASE, payloads["rcp-public-consult"]["consultation_sources"]["ci_portano_via"]["url_prefixes"])

    def test_host_finds_a_document_and_reads_its_page_text(self):
        self.host.act("local-corpus-research", {"goal": "Marcone", "variants": []})
        hit = self.host.context()["previous_increment"]["outcomes"][0]["result"]["hits"][0]
        payload = {"document_id": hit["document_id"]}
        self.host.act("local-corpus-read", payload)
        result = self.host.context()["previous_increment"]["outcomes"][0]["result"]
        self.assertEqual(result["pages"][0]["text"], PAGE_TEXT)
        self.assertEqual(self.host.context()["budget_remaining"], 3)
        # Reading again after another action costs nothing and still returns the text.
        self.host.act("local-corpus-research", {"goal": "Saetta", "variants": []})
        self.host.act("local-corpus-read", payload)
        outcome = self.host.context()["previous_increment"]["outcomes"][0]
        self.assertEqual(outcome["status"], "ALREADY_TERMINAL")
        self.assertEqual(outcome["result"]["pages"][0]["text"], PAGE_TEXT)

    def test_unknown_document_is_a_no_result_and_bad_payload_is_blocked(self):
        self.host.act("local-corpus-read", {"document_id": "fixture:absent"})
        self.assertEqual(self.host.context()["previous_increment"]["outcomes"][0]["status"], "NO_RESULT")
        self.host.act("local-corpus-read", {"document_id": "fixture:galassi", "limit": 50})
        self.assertIn("invalid_local_corpus_read_payload", json.dumps(self.host.request))

    def test_consultation_returns_text_charges_once_and_leaves_the_track_open(self):
        payload = {"source_id": "ci_portano_via", "url": PERSON}
        self.host.act("rcp-public-consult", payload)
        result = self.host.context()["previous_increment"]["outcomes"][0]["result"]
        self.assertIn("Fucilato il 20 ottobre.", result["text"])
        self.assertNotIn("hidden()", result["text"])
        self.assertEqual(result["links"], [BASE + "al-poligono-di-tiro/altro"])
        self.assertEqual(self.host.context()["budget_remaining"], 2)
        self.assertEqual(self.host.context()["tracks"][-1]["status"], "open")
        self.host.act("rcp-public-consult", payload)
        self.assertEqual(self.host.fetched, [PERSON])
        self.assertEqual(self.host.context()["budget_remaining"], 2)
        # The same open track accepts the next URL.
        self.host.act("rcp-public-consult", {"source_id": "ci_portano_via", "url": MISSING})
        self.assertEqual(self.host.fetched, [PERSON, MISSING])
        self.assertEqual(self.host.context()["budget_remaining"], 1)
        self.assertEqual(self.host.context()["previous_increment"]["outcomes"][0]["status"], "FAILED")

    def outcome(self):
        return self.host.context()["previous_increment"]["outcomes"][0]

    def test_attempted_url_is_readable_again_without_a_new_request(self):
        payload = {"source_id": "ci_portano_via", "url": PERSON}
        self.host.act("rcp-public-consult", payload)
        self.host.act("local-corpus-research", {"goal": "Saetta", "variants": []})
        self.host.open_track()
        self.host.act("rcp-public-consult", payload)
        self.assertEqual(self.outcome()["status"], "ALREADY_CONSULTED")
        self.assertIn("Fucilato", self.outcome()["result"]["text"])
        self.assertEqual(self.host.fetched, [PERSON])
        self.assertEqual(self.host.context()["budget_remaining"], 2)

    def test_denial_stops_the_source_and_does_not_block_later_actions(self):
        denied = {"source_id": "ci_portano_via", "url": DENIED}
        self.host.act("rcp-public-consult", denied)
        self.host.act("rcp-public-consult", {"source_id": "ci_portano_via", "url": PERSON})
        self.assertIn("consultation_source_stopped", json.dumps(self.host.request))
        self.assertEqual(self.host.fetched, [DENIED])
        self.assertEqual(self.host.context()["budget_remaining"], 2)
        self.host.act("local-corpus-research", {"goal": "Marcone", "variants": []})
        self.host.act("rcp-public-consult", denied)
        self.assertEqual(self.outcome()["status"], "ALREADY_CONSULTED")

    def test_long_text_and_long_links_stay_bounded_and_readable(self):
        with tempfile.TemporaryDirectory() as temporary:
            index = Path(temporary) / "index.sqlite"
            with closing(sqlite3.connect(index)) as db, db:
                db.execute("CREATE TABLE pages(path TEXT, document_id TEXT, page_id TEXT, text TEXT, metadata TEXT)")
                db.execute("INSERT INTO pages VALUES('p','d','1',?,'{}')", ("a" * 8000 + "coda",))
            first = read_corpus_pages(index, {"document_id": "d"}, "f")["pages"][0]
            rest = read_corpus_pages(index, {"document_id": "d", "char_offset": first["next_char_offset"]}, "f")
            self.assertEqual(rest["pages"][0]["text"], "coda")
        pages = ["x" * 17000, "y" * 3000 + "Saetta"]
        text, pdf = _pdf_excerpt("\f".join(pages), {"selected_pages": [
            {"page": 1, "start": 0, "end": 17000, "matched_terms": []},
            {"page": 2, "start": 17001, "end": 20007, "matched_terms": ["Saetta"]}]})
        self.assertIn("Saetta", text)
        self.assertLessEqual(len(text), 16000)
        self.assertTrue(pdf["selected_pages"][0]["truncated"])
        policy = {"url_prefixes": [BASE]}
        self.assertEqual(_allowed_links(BASE, [BASE + "z" * 600], "ci_portano_via", policy), [])

    def test_url_outside_policy_is_never_sent(self):
        self.host.act("rcp-public-consult", {"source_id": "ci_portano_via", "url": "https://example.org/x"})
        self.assertIn("consultation_url_outside_source_policy", json.dumps(self.host.request))
        self.assertEqual(self.host.fetched, [])
        self.assertEqual(self.host.context()["budget_remaining"], 3)


if __name__ == "__main__":
    unittest.main()
