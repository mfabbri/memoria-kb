from __future__ import annotations

import os
import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_pilot import evaluate_pilot

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class PilotTests(unittest.TestCase):
    def test_work_records_never_count_as_verified_editions(self) -> None:
        report = {"source_id": "open_library", "config_sha256": "test", "metrics": {"requests": 2, "llm_tokens": 0},
                  "outcomes": [{"status": "completed", "records": [{"source_id": "open_library",
                    "source_record_id": "/works/OL1W", "title": "Resistenza in Romagna"}]}]}
        result = evaluate_pilot(report)
        self.assertEqual((result["work_records"], result["full_text_verified_editions"]), (1, 0))
        self.assertFalse(result["target_blocking"])
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            path = Path(temp) / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            completed = subprocess.run([str(LAUNCHER), "bibliography", "pilot-evaluate", "--input", str(path)],
                                       capture_output=True, text=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(completed.stdout)["full_text_verified_editions"], 0)


if __name__ == "__main__":
    unittest.main()
