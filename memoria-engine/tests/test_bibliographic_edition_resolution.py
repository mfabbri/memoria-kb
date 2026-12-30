from __future__ import annotations

import os
import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_edition_resolution import (
    assess_edition_asset,
    resolve_editions,
)

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class EditionResolutionTests(unittest.TestCase):
    def test_work_to_distinct_editions_and_availability(self):
        work = {"source_id": "open_library", "source_record_id": "/works/OL1W"}
        response = {"size": 2, "entries": [{"key": "/books/OL2M", "title": "Edizione A"},
                                            {"key": "/books/OL3M", "title": "Edizione B"}]}
        result = resolve_editions(work, lambda _: response)
        self.assertEqual(len(result["editions"]), 2)
        self.assertTrue(all(e["access_status"] == "ACCESS_UNVERIFIED" for e in result["editions"]))
        with self.assertRaises(ValueError):
            resolve_editions(work, lambda _: {"entries": [{"title": "Missing ID"}]})
        assessment = assess_edition_asset(result["editions"][0], probe={"reachable_document": True,
                                           "url": "https://example.org/file.pdf"},
                                           rights={"download_permission": "ALLOWED", "asset_url": "https://example.org/file.pdf"})
        self.assertFalse(assessment["full_text_verified"])
        self.assertEqual(assessment["access_status"], "ACCESS_UNVERIFIED")
        self.assertEqual(assessment["verification_status"], "UNVERIFIED")
        denied = assess_edition_asset(result["editions"][0], probe={"reachable_document": True,
                                      "url": "https://example.org/file.pdf"},
                                      rights={"download_permission": "ALLOWED", "asset_url": "https://different.org/file.pdf"})
        self.assertEqual(denied["download_permission"], "UNKNOWN")
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            path = Path(temp) / "fixture.json"
            path.write_text(json.dumps({"work": work, "response": response}), encoding="utf-8")
            completed = subprocess.run([str(LAUNCHER), "bibliography", "edition-resolve", "--input", str(path)],
                                       capture_output=True, text=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(len(json.loads(completed.stdout)["editions"]), 2)
            path.write_text(json.dumps({"edition": result["editions"][0], "probe": {"reachable_document": True,
                                  "url": "https://example.org/file.pdf"}, "rights": {"download_permission": "ALLOWED",
                                  "asset_url": "https://example.org/file.pdf"}}), encoding="utf-8")
            checked = subprocess.run([str(LAUNCHER), "bibliography", "edition-availability", "--input", str(path)],
                                     capture_output=True, text=True, check=False)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertFalse(json.loads(checked.stdout)["full_text_verified"])


if __name__ == "__main__":
    unittest.main()
