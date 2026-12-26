"""Black-box CLI acceptance checks using synthetic, disposable documents."""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class CorpusCliCertification(unittest.TestCase):
    def test_discovery_and_incremental_update(self):
        launcher = [sys.executable, "-B", "-m", "caduti_fonti_report.memoria_cli", "corpus"]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "corpus"
            pages = root / "documenti_processati"
            pages.mkdir(parents=True)
            (root / "risultati").mkdir()
            index = Path(temp) / "derived.sqlite"
            store = Path(temp) / "evidence.sqlite"
            with closing(sqlite3.connect(store)) as db, db:
                db.executescript(
                    "CREATE TABLE source_documents(document_id TEXT);"
                    "CREATE TABLE evidence_records(source_document_id TEXT,record_kind TEXT,"
                    "record_id TEXT,review_status TEXT,payload_hash TEXT);"
                )
            original_store = store.read_bytes()
            for name, text in (("a", "Purocielo ottobre 1944"), ("b", "Bologna aprile 1945")):
                (pages / f"{name}.text.json").write_text(
                    json.dumps(
                        {
                            "@type": "ProcessedDocumentText",
                            "source_document_id": f"doc:{name}",
                            "transcription_method": "external_ocr_unreviewed",
                            "text": text,
                            "review_status": "unreviewed",
                        }
                    ),
                    encoding="utf-8",
                )

            def run(*args):
                result = subprocess.run(
                    [*launcher, *map(str, args)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=True,
                    env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "code")},
                )
                return json.loads(result.stdout)

            self.assertEqual(run("index", "--root", root, "--index", index)["added"], 2)
            self.assertEqual(run("index", "--root", root, "--index", index)["unchanged"], 2)
            for goal, expected in (("Purocielo", "doc:a"), ("Bologna", "doc:b")):
                result = run("research", "--index", index, "--database", store, "--query", goal)
                self.assertEqual(result["hits"][0]["document_id"], expected)
                self.assertFalse(result["hits"][0]["evidence_memory"]["registered"])
                self.assertFalse(result["hits"][0]["metadata"]["claim_eligible"])
            (pages / "b.text.json").unlink()
            self.assertEqual(run("index", "--root", root, "--index", index)["removed"], 1)
            self.assertEqual(store.read_bytes(), original_store)


if __name__ == "__main__":
    unittest.main()
