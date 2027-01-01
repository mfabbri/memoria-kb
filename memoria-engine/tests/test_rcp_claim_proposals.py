"""A claim proposed by the host: quote checked on the page, stored only on request, reviewed by a person."""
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

import yaml

import test_rcp_reading as reading
from caduti_fonti_report.document_analysis import local_corpus, rcp_claim_proposals
from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
    build_candidate_evidence_claim_review,
    run_candidate_evidence_claim_review_wizard,
)
from caduti_fonti_report.document_analysis.research_import import prepare_receipt_import, retrieve_research
from caduti_fonti_report.memoria_cli import build_parser

PAGE = "Il 12 ottobre a Ca' di Marcone\ncaddero Dino e William."
QUOTE = "Ca' di Marcone caddero Dino e William"  # the page breaks the line after Marcone
PERSON = "person:fixture:dino"
DOCUMENT = "local-docx:fixture"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


class ClaimProposalTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.host = reading.ScriptedHost(Path(temporary.name) / "workspace")
        self.root = self.host.root
        self.store = self.root / "database" / "evidence.sqlite"
        raw = self.root / "documenti_da_processare"
        raw.mkdir()
        self.original = raw / "nota.txt"
        self.original.write_text(PAGE, encoding="utf-8")
        self.original_hash = sha(self.original.read_bytes())
        sidecar = raw / "nota.txt.document.yaml"
        sidecar.write_text(yaml.safe_dump({"source_document_id": DOCUMENT, "raw_file": str(self.original),
                                           "sha256": self.original_hash}), encoding="utf-8")
        self.processed = self.root / "documenti_processati" / "nota.text.json"
        self.processed.write_text(json.dumps({
            "@type": "ProcessedDocumentText", "source_document_id": DOCUMENT, "source_id": "local_docx",
            "page_id": "1", "metadata_file": str(sidecar), "transcription_method": "docx_text",
            "text": PAGE, "text_sha256": sha(PAGE.encode()), "review_status": "unreviewed"}), encoding="utf-8")
        local_corpus.update(self.root, self.root / "derived_indexes" / "ocr-search.sqlite")
        profiles = self.root / "ricerche" / "person_profiles"
        profiles.mkdir(parents=True)
        (profiles / "purocielo.index.jsonld").write_text(json.dumps(
            {"profiles": [{"@id": PERSON, "file": "dino.jsonld"}]}), encoding="utf-8")
        self.host.open_track()

    def proposal(self, **changes):
        return {"claims": [{"profile_id": PERSON, "field": "death_place", "value": "Ca' di Marcone",
                            "document_id": DOCUMENT, "page_id": "1", "quote": QUOTE, **changes}]}

    def outcome(self):
        return self.host.context()["previous_increment"]["outcomes"][0]

    def command(self, name, *extra, expected=0):
        args = build_parser().parse_args(["research", name, "--database", str(self.host.ledger),
                                          "--campaign-id", self.host.request["campaign_id"],
                                          "--track-id", self.host.track, *extra])
        output = io.StringIO()
        with patch.dict(os.environ, {"MEMORIA_DATA_ROOT": str(self.root)}, clear=False), redirect_stdout(output):
            code = args.handler(args)
        self.assertEqual(code, expected, output.getvalue())
        return json.loads(output.getvalue())

    def documents(self):
        with closing(sqlite3.connect(self.store)) as db:
            return dict(db.execute("SELECT document_id,content_hash FROM source_documents"))

    def register(self, document_id, content_hash):
        with closing(sqlite3.connect(self.store)) as db, db:
            db.execute("INSERT INTO search_runs VALUES (?,?,?,?,?,?,?)",
                       (f"run:{document_id}", "2026-12-01", "", "[]", "{}", "{}", "{}"))
            db.execute("INSERT INTO source_documents VALUES (?,?,?,?,?,?,?,?,?)",
                       (document_id, f"run:{document_id}", "local_docx", "Nota", "", "2026-12-01",
                        str(self.original), content_hash, json.dumps(
                            {"document_id": document_id, "source_id": "local_docx", "title": "Nota",
                             "content_hash": content_hash, "local_path": str(self.original)})))

    def refused(self, payload, reason):
        before = self.store.read_bytes()
        self.host.act("local-claim-propose", payload)
        text = json.dumps(self.host.request)
        self.assertIn(reason, text)
        self.assertEqual(self.store.read_bytes(), before)
        self.assertEqual(self.host.context()["tracks"][-1]["status"], "open")

    def test_proposal_is_checked_stored_on_request_reviewed_and_reopens_the_track(self):
        before = self.store.read_bytes()
        self.host.act("local-claim-propose", self.proposal())
        claim = self.outcome()["result"]["claims"][0]
        self.assertEqual((claim["evidence_span"], claim["review_status"]),
                         ("Ca' di Marcone\ncaddero Dino e William", "unreviewed"))
        self.assertEqual((claim["source_document_id"], claim["confidence"]), (DOCUMENT, 0.5))
        self.assertEqual(self.host.context()["tracks"][-1]["status"], "awaiting_review")
        self.assertEqual(self.store.read_bytes(), before)
        self.assertEqual(self.command("track-review", expected=2)["blockers"], ["document_without_claims"])

        preview = self.command("track-claims")
        self.assertEqual((preview["status"], self.store.read_bytes()), ("PREVIEW", before))
        self.assertEqual([item["document_id"] for item in preview["documents_to_register"]], [DOCUMENT])
        wrong = self.command("track-claims", "--apply", "--expected-payload-hash", "0" * 64, expected=2)
        self.assertEqual((wrong["blockers"], self.store.read_bytes()), (["payload_hash_mismatch"], before))
        applied = self.command("track-claims", "--apply", "--expected-payload-hash", preview["payload_hash"])
        self.assertEqual(applied["status"], "IMPORTED")
        self.assertEqual(self.documents(), {DOCUMENT: self.original_hash})
        stored = self.store.read_bytes()
        again = self.command("track-claims", "--apply", "--expected-payload-hash", preview["payload_hash"])
        self.assertEqual((again["status"], self.store.read_bytes()), ("ALREADY_IMPORTED", stored))
        self.assertEqual(again["claims_json"], [applied["claims_json"]])
        self.assertEqual(self.command("track-review", expected=2)["blockers"], ["claim_review_missing"])

        # The wizard answers are simulated on this fixture only.
        folder = self.root / "review"
        build_candidate_evidence_claim_review(claims_json=Path(applied["claims_json"]),
                                              source_documents_db=self.store, output_dir=folder)
        answers = iter(("fixture-reviewer", "e", "serve l'originale", "s"))
        receipt = run_candidate_evidence_claim_review_wizard(
            manifest_json=folder / "candidate_claim_review_manifest.json",
            input_fn=lambda _: next(answers), output_fn=lambda _: None)
        path = self.root / "receipt.json"
        path.write_text(json.dumps(receipt), encoding="utf-8")
        imported = prepare_receipt_import(receipts=[path], database=self.store, run_id="fixture-review")
        prepare_receipt_import(receipts=[path], database=self.store, run_id="fixture-review", apply=True,
                               expected_payload_hash=imported["batch"]["payload_hash"])
        self.assertEqual(self.command("track-review", "--apply")["status"], "REOPENED")

        # From the stored decision alone one gets back to the passage, the page and the original file.
        view = retrieve_research(database=self.store, profile_id=PERSON)
        decided = next(record["payload"]["decision"] for record in view["stored_records"]
                       if record["record_kind"] == "historical_review_decision")
        source = decided["source_claim"]["provenance"]
        self.assertEqual(decided["evidence_span"], claim["evidence_span"])
        self.assertEqual((decided["source_document_id"], source["corpus_document_id"], source["page_id"]),
                         (DOCUMENT, DOCUMENT, "1"))
        self.assertEqual(sha(Path(source["raw_file"]).read_bytes()), source["original_sha256"])
        self.assertEqual(sha(Path(source["artifact_path"]).read_bytes()), source["artifact_sha256"])

        self.host.request = self.host.run()  # the reopening changed the context
        self.host.act("local-corpus-research", {"goal": "Marcone", "variants": []})
        recorded = self.host.context()["recorded_evidence"]
        item = recorded["profiles"][0]["fields"][0]["claims"]
        self.assertEqual((recorded["claim_count"], item[0]["review_decision"]), (1, "needs_more_evidence"))

        # A later proposal on the same track offers only the new claim.
        self.host.act("local-claim-propose", self.proposal(field="death_date", value="12 ottobre",
                                                           quote="Il 12 ottobre"))
        preview = self.command("track-claims")
        self.assertEqual((preview["status"], len(preview["claim_ids"])), ("PREVIEW", 1))
        self.assertNotIn(claim["claim_id"], preview["claim_ids"])
        self.command("track-claims", "--apply", "--expected-payload-hash", preview["payload_hash"])
        review = self.command("track-review", expected=2)
        self.assertEqual((review["blockers"], review["documents"][0]["claim_count"]), (["claim_review_missing"], 1))

    def test_identical_original_is_linked_instead_of_registered_again(self):
        self.register("local-source:earlier", self.original_hash)
        self.host.act("local-claim-propose", self.proposal())
        claim = self.outcome()["result"]["claims"][0]
        self.assertEqual(claim["source_document_id"], "local-source:earlier")
        self.assertEqual(claim["provenance"]["corpus_document_id"], DOCUMENT)
        preview = self.command("track-claims")
        self.assertEqual(preview["documents_to_register"], [])
        self.command("track-claims", "--apply", "--expected-payload-hash", preview["payload_hash"])
        self.assertEqual(list(self.documents()), ["local-source:earlier"])

    def test_two_registrations_of_the_same_file_are_refused(self):
        self.register("local-source:earlier", self.original_hash)
        self.register(DOCUMENT, self.original_hash)
        self.refused(self.proposal(), "document_registered_more_than_once")

    def test_same_id_with_another_file_is_refused(self):
        self.register(DOCUMENT, "0" * 64)
        self.refused(self.proposal(), "registered_document_has_another_file")

    def test_unsupported_proposals_write_nothing_and_leave_the_track_open(self):
        self.refused(self.proposal(quote="caddero Dino e Saetta"), "quote_not_on_page")
        self.refused(self.proposal(page_id="2"), "page_not_in_corpus_index")
        self.refused(self.proposal(profile_id="person:fixture:din"), "unknown_profile_id")
        self.refused(self.proposal(confidence=1), "invalid_claim_payload")

    def newcomer(self, kind, name, **changes):
        claim = self.proposal(**changes)["claims"][0]
        del claim["profile_id"]
        return {"claims": [{**claim, "new_entity": {"kind": kind, "name": name}}]}

    def test_new_person_place_and_event_get_provisional_ids_and_reach_the_host_by_name(self):
        payload = self.newcomer("person", "William", field="death_date", value="12 ottobre", quote="Il 12 ottobre")
        payload["claims"] += self.newcomer("place", "Ca' di Marcone")["claims"]
        payload["claims"] += self.newcomer("event", "caddero Dino e William", field="description")["claims"]
        self.host.act("local-claim-propose", payload)
        claims = self.outcome()["result"]["claims"]
        self.assertEqual([claim["profile_id"].split(":")[:2] for claim in claims],
                         [["person", "provisional"], ["place", "provisional"], ["event", "provisional"]])
        self.assertIn("Entità NUOVA e provvisoria (persona): «William»", claims[0]["context"])
        preview = self.command("track-claims")
        self.command("track-claims", "--apply", "--expected-payload-hash", preview["payload_hash"])
        recorded = rcp_claim_proposals.retrieve_recorded_claims(database=self.store)
        self.assertEqual(sorted(p["provisional_entity"]["name"] for p in recorded["profiles"]),
                         ["Ca' di Marcone", "William", "caddero Dino e William"])

    def test_new_entity_must_be_named_on_the_page_and_alone(self):
        self.refused(self.newcomer("person", "Saetta"), "entity_name_not_on_page")
        self.refused(self.newcomer("person", "Will"), "entity_name_not_on_page")
        self.refused(self.newcomer("group", "William"), "invalid_claim_payload")
        both = self.newcomer("person", "William")
        both["claims"][0]["profile_id"] = PERSON
        self.refused(both, "invalid_claim_payload")

    def test_quote_cut_inside_a_word_or_number_is_refused(self):
        self.refused(self.proposal(quote="2 ottobre"), "quote_not_on_page")
        self.refused(self.proposal(quote="Il 12 ottobr"), "quote_not_on_page")

    def test_page_image_hash_does_not_register_a_document_with_more_images(self):
        with patch.object(rcp_claim_proposals, "_page_images", return_value=2):
            self.refused(self.proposal(), "multipage_document_not_registered")

    def test_document_with_more_images_is_linked_by_its_exact_id(self):
        self.register(DOCUMENT, "0" * 64)
        with patch.object(rcp_claim_proposals, "_page_images", return_value=2):
            self.host.act("local-claim-propose", self.proposal())
        self.assertEqual(self.outcome()["result"]["documents_to_register"], {})

    def test_later_registration_of_the_same_file_does_not_strand_the_track(self):
        self.host.act("local-claim-propose", self.proposal())
        claim_id = self.outcome()["result"]["claims"][0]["claim_id"]
        self.register("local-source:later", self.original_hash)
        preview = self.command("track-claims")
        self.assertEqual((preview["status"], preview["claim_ids"]), ("PREVIEW", [claim_id]))
        self.assertEqual(preview["documents_already_registered"], ["local-source:later"])
        self.command("track-claims", "--apply", "--expected-payload-hash", preview["payload_hash"])
        review = self.command("track-review", expected=2)
        self.assertEqual(review["blockers"], ["claim_review_missing"])

    def test_claim_that_no_longer_verifies_does_not_hold_back_the_others(self):
        two = self.proposal()
        two["claims"] += self.proposal(field="death_date", value="12 ottobre", quote="Il 12 ottobre")["claims"]
        self.host.act("local-claim-propose", two)
        real = rcp_claim_proposals.check_claims

        def check(index, store, root, payload, **options):
            if payload["claims"][0]["field"] == "death_date":
                return {"status": "BLOCKED", "blockers": ["claim[0]: quote_not_on_page"]}
            return real(index, store, root, payload, **options)

        with patch.object(rcp_claim_proposals, "check_claims", side_effect=check):
            preview = self.command("track-claims")
        self.assertEqual((preview["status"], len(preview["claim_ids"]), len(preview["refused_claims"])),
                         ("PREVIEW", 1, 1))

    def test_changed_original_is_refused(self):
        self.original.write_text("altro", encoding="utf-8")
        self.refused(self.proposal(), "original_not_verified")

    def test_changed_text_artifact_is_refused(self):
        self.processed.write_text(self.processed.read_text(encoding="utf-8") + " ", encoding="utf-8")
        self.refused(self.proposal(), "corpus_artifact_changed")


if __name__ == "__main__":
    unittest.main()
