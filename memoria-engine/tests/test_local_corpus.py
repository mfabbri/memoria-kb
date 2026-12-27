import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from caduti_fonti_report.document_analysis.local_corpus import (
    check_checkpoint, recover_research, research, search, update,
)


class LocalCorpusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root = base / "root"
        (self.root / "documenti_processati").mkdir(parents=True)
        (self.root / "risultati").mkdir()
        self.index = base / "index.sqlite"
        self.page = self.root / "documenti_processati" / "a.text.json"
        self.write_page("Purocielo ottobre 1944")

    def write_page(self, text):
        self.page.write_text(
            json.dumps(
                {
                    "@type": "ProcessedDocumentText",
                    "source_document_id": "doc:a",
                    "transcription_method": "external_ocr_unreviewed",
                    "text": text,
                    "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                    "review_status": "unreviewed",
                }
            ),
            encoding="utf-8",
        )

    def test_incremental_rebuild_and_discovery(self):
        self.assertEqual(update(self.root, self.index)["added"], 1)
        self.assertEqual(update(self.root, self.index)["unchanged"], 1)
        hit = search(self.index, ["Purocielo"])["hits"][0]
        self.assertEqual(hit["document_id"], "doc:a")
        self.assertFalse(hit["metadata"]["claim_eligible"])
        self.write_page("Monte Battaglia settembre 1944")
        self.assertEqual(update(self.root, self.index)["changed"], 1)
        self.assertFalse(search(self.index, ["Purocielo"])["hits"])
        self.assertTrue(search(self.index, ["Battaglia"])["hits"])
        self.assertEqual(update(self.root, self.index, rebuild=True)["added"], 1)
        self.page.unlink()
        self.assertEqual(update(self.root, self.index)["removed"], 1)

    def test_invalid_hash_removes_stale_text(self):
        update(self.root, self.index)
        self.page.write_text(
            '{"@type":"ProcessedDocumentText","transcription_method":"ocr","text":"wrong","text_sha256":"bad"}',
            encoding="utf-8",
        )
        self.assertEqual(len(update(self.root, self.index)["errors"]), 1)
        self.assertFalse(search(self.index, ["Purocielo"])["hits"])

    def test_evidence_store_preserved_and_checkpoint_invalidated(self):
        update(self.root, self.index)
        evidence = Path(self.tmp.name) / "evidence.sqlite"
        with closing(sqlite3.connect(evidence)) as db, db:
            db.executescript(
                "CREATE TABLE source_documents(document_id TEXT);"
                "CREATE TABLE evidence_records(source_document_id TEXT, record_kind TEXT, "
                "record_id TEXT, review_status TEXT, payload_hash TEXT);"
                "INSERT INTO source_documents VALUES ('doc:a');"
                "INSERT INTO evidence_records VALUES ('doc:a','EvidenceClaim','claim:a','unreviewed','hash');"
            )
        before = evidence.read_bytes()
        result = research(self.index, "Purocielo", [], evidence, "campaign:a")
        self.assertTrue(result["hits"][0]["evidence_memory"]["registered"])
        self.assertEqual(result["hits"][0]["evidence_memory"]["records"][0]["record_id"], "claim:a")
        check_checkpoint(self.index, "campaign:a")
        self.assertEqual(evidence.read_bytes(), before)
        research(self.index, "Imola", [], evidence, "campaign:a")
        with closing(sqlite3.connect(self.index)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM discovery_checkpoint_versions").fetchone()[0], 2)
        self.write_page("Imola")
        update(self.root, self.index)
        with self.assertRaises(ValueError):
            check_checkpoint(self.index, "campaign:a")

    def test_recover_research_reads_and_deduplicates_persisted_versions(self):
        update(self.root, self.index)
        evidence = Path(self.tmp.name) / "evidence.sqlite"
        with closing(sqlite3.connect(evidence)) as db, db:
            db.executescript("CREATE TABLE source_documents(document_id TEXT);"
                             "CREATE TABLE evidence_records(source_document_id TEXT, record_kind TEXT, "
                             "record_id TEXT, review_status TEXT, payload_hash TEXT);")
        first = research(self.index, "Purocielo", [], evidence, "campaign:resume")
        second = research(self.index, "ottobre", [], evidence, "campaign:resume")
        before = self.index.read_bytes()

        with patch("caduti_fonti_report.document_analysis.local_corpus.search",
                   side_effect=AssertionError("resume must not execute a discovery query")):
            resumed = recover_research(self.index, "campaign:resume", evidence)

        self.assertEqual(self.index.read_bytes(), before)
        self.assertEqual(resumed["status"], "RECOVERED")
        self.assertEqual(resumed["checkpoint_count"], 2)
        self.assertEqual(resumed["checkpoint_digests"], [
            hashlib.sha256(json.dumps(first, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
            hashlib.sha256(json.dumps(second, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        ])
        self.assertEqual(resumed["hit_count"], 1)
        hit = resumed["hits"][0]
        self.assertEqual(hit["document_id"], "doc:a")
        self.assertEqual(hit["metadata"]["review_status"], "unreviewed")
        self.assertEqual(set(hit["matched_queries"]), {"Purocielo", "ottobre"})
        self.assertEqual(len(hit["checkpoint_provenance"]), 2)
        self.assertEqual({item["review_status"] for item in hit["checkpoint_provenance"]}, {"unreviewed"})
        self.assertEqual({item["evidence_memory"]["status"] for item in hit["checkpoint_provenance"]},
                         {"not_registered"})
        self.assertEqual(resumed["corpus_fingerprint"], first["coverage"]["fingerprint"])
        self.assertNotEqual(resumed["corpus_fingerprint"], resumed["checkpoint_digests"][0])

    def test_recover_research_rejects_tampered_prior_version(self):
        update(self.root, self.index)
        evidence = Path(self.tmp.name) / "evidence.sqlite"
        with closing(sqlite3.connect(evidence)) as db, db:
            db.executescript("CREATE TABLE source_documents(document_id TEXT);"
                             "CREATE TABLE evidence_records(source_document_id TEXT, record_kind TEXT, "
                             "record_id TEXT, review_status TEXT, payload_hash TEXT);")
        first = research(self.index, "Purocielo", [], evidence, "campaign:tamper")
        research(self.index, "ottobre", [], evidence, "campaign:tamper")
        first_digest = hashlib.sha256(json.dumps(first, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        with closing(sqlite3.connect(self.index)) as db, db:
            db.execute("UPDATE discovery_checkpoint_versions SET payload='{}' WHERE campaign=? AND digest=?",
                       ("campaign:tamper", first_digest))
        with self.assertRaisesRegex(ValueError, "version digest mismatch"):
            recover_research(self.index, "campaign:tamper", evidence)

    def test_refuse_evidence_database_as_index(self):
        with closing(sqlite3.connect(self.index)) as db, db:
            db.execute("CREATE TABLE source_documents(document_id TEXT)")
        with self.assertRaises(ValueError):
            update(self.root, self.index)

    def test_incomplete_provenance_and_second_goal(self):
        self.write_page("Modigliana settembre 1943")
        update(self.root, self.index)
        hit = search(self.index, ["Modigliana"])["hits"][0]
        self.assertEqual(hit["metadata"]["provenance_status"], "unverified")
        self.assertFalse(hit["metadata"]["claim_eligible"])

    def test_multi_page_selection_retains_original_offsets(self):
        self.write_page("Prima pagina\nMonte Battaglia")
        payload = json.loads(self.page.read_text(encoding="utf-8"))
        payload["ocr_layout_lines"] = [
            {"page_id": "p1", "text": "Prima pagina"},
            {"page_id": "p2", "text": "Monte Battaglia"},
        ]
        self.page.write_text(json.dumps(payload), encoding="utf-8")
        update(self.root, self.index)
        hit = search(self.index, ["Battaglia"])["hits"][0]
        self.assertEqual(hit["page_id"], "p2")
        self.assertEqual(hit["text"], "Monte Battaglia")
        self.assertEqual(hit["locator"]["artifact_start"], 13)

    def test_pilot_manifest_raw_variant_and_original_hash(self):
        source = self.root / "documenti_processati" / "page.tif"
        source.write_bytes(b"fixture image bytes")
        sha = hashlib.sha256(source.read_bytes()).hexdigest()
        evidence = {
            "@type": "OcrPageEvidence",
            "page_id": "page-1",
            "source_image_hash": sha,
            "source_page": {"original_page": {"source_file": str(source), "source_image_hash": sha}},
            "regions": [{"region_id": "r1", "text": "Monte Battaglia"}],
        }
        manifest = self.root / "risultati" / "pilot-manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "@type": "OcrTransformPilot",
                    "pages": [
                        {
                            "page_id": "page-1",
                            "variants": [
                                {
                                    "variant_id": "raw",
                                    "ocr_outputs": [{"target": "full_page", "structured_evidence": evidence}],
                                }
                            ],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        update(self.root, self.index)
        hit = search(self.index, ["Monte Battaglia"])["hits"][0]
        self.assertEqual(hit["metadata"]["provenance_status"], "source_hash_verified")
        self.assertEqual(hit["page_id"], "page-1")
        manifest.unlink()
        update(self.root, self.index)
        self.assertFalse(search(self.index, ["Monte Battaglia"])["hits"])


if __name__ == "__main__":
    unittest.main()
