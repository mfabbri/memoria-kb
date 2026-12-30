from __future__ import annotations

import os
import sys
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_preview import build_bibliographic_preview

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class BibliographicPreviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.payload = {"schema_version": "1", "records": [
            {"source_id": "catalog_a", "source_record_id": "a1", "title": "Cronache della Resistenza",
             "authors": ["Autrice Alfa"], "publication_year": 1950, "identifiers": {"ISBN": "9780000000001"},
             "institution": "Biblioteca A", "record_url": "https://example.org/a1"},
            {"source_id": "catalog_b", "source_record_id": "b7", "title": "Cronache della Resistenza: vol. 1",
             "authors": ["Autrice Alfa"], "publication_year": 1950, "identifiers": {"ISBN": "9780000000001"},
             "institution": "Biblioteca B", "record_url": "https://example.org/b7"},
        ]}

    def test_two_records_preserve_holdings_and_conflict(self) -> None:
        result = build_bibliographic_preview(self.payload)
        self.assertEqual(result["counts"], {"editions": 1, "holdings": 2})
        self.assertEqual(result["editions"][0]["metadata_conflicts"], ["title"])
        self.assertEqual({x["institution"] for x in result["holdings"]}, {"Biblioteca A", "Biblioteca B"})
        self.assertEqual(len([x for x in result["metadata_assertions"] if x["field"] == "title"]), 2)
        self.assertFalse(result["claim_eligible"])
        self.assertTrue(all(not x["claim_eligible"] for x in result["holdings"]))
        self.assertEqual(result, build_bibliographic_preview(self.payload))

    def test_no_identifier_does_not_merge_similar_titles(self) -> None:
        for record in self.payload["records"]:
            record.pop("identifiers")
            record["title"] = "Identico titolo"
        self.assertEqual(build_bibliographic_preview(self.payload)["counts"]["editions"], 2)

    def test_launcher_offline_leaves_evidence_db_unchanged(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as directory:
            folder = Path(directory)
            source = folder / "records.json"
            source.write_text(json.dumps(self.payload), encoding="utf-8")
            evidence_db = folder / "evidence.sqlite"
            evidence_db.write_bytes(b"sentinel evidence catalog")
            before = hashlib.sha256(evidence_db.read_bytes()).hexdigest()
            result = subprocess.run([str(LAUNCHER), "bibliography", "preview", "--input", str(source)],
                                    capture_output=True, text=True, cwd=folder, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual(output["counts"], {"editions": 1, "holdings": 2})
            self.assertFalse(output["network_used"])
            self.assertEqual(hashlib.sha256(evidence_db.read_bytes()).hexdigest(), before)
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["evidence.sqlite", "records.json"])


if __name__ == "__main__":
    unittest.main()
