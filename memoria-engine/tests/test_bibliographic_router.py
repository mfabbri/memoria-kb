from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_discovery import catalog_snapshot
from caduti_fonti_report.document_analysis.bibliographic_router import route_research

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / ".venv" / "Scripts" / "memoria.exe"


class RouterTests(unittest.TestCase):
    def test_four_modes_and_live_gate(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            folder = Path(temp)
            catalog = folder / "catalog.json"
            catalog_snapshot(catalog, {"editions": [{"edition_id": "e1", "title": "Resistenza Romagna"}],
                                       "holdings": []}, [])
            base = {"query": "Romagna", "catalog_path": str(catalog)}
            internal = route_research({**base, "mode": "internal"})
            self.assertIn("internal_insufficient_live_plan_available", internal["warnings"])
            self.assertFalse(internal["live_executed"])
            external = route_research({**base, "mode": "external_catalog"})
            self.assertEqual(external["results"][0]["kind"], "external_metadata")
            self.assertFalse(external["results"][0]["claim_eligible"])
            calls = []

            def live(config, directory):
                calls.append((config, directory))
                return {"outcomes": [{"status": "completed", "records": [{"source_id": "open_library",
                         "source_record_id": "/works/OL1W", "title": "Test"}]}]}

            live_config = {"authorized": True, "queries": ["Romagna"]}
            self.assertIn("needs_authorization", route_research({**base, "mode": "external_live",
                    "execute_live": True, "campaign": live_config, "run_dir": str(folder)}, live_runner=live)["warnings"])
            self.assertEqual(calls, [])
            hybrid = route_research({**base, "mode": "hybrid", "execute_live": True,
                                     "live_authorized": True, "campaign": live_config,
                                     "run_dir": str(folder)}, live_runner=live)
            self.assertEqual({r["kind"] for r in hybrid["results"]}, {"external_metadata", "external_live_metadata"})
            self.assertEqual(len(calls), 1)
            source = folder / "request.json"
            source.write_text(json.dumps({**base, "mode": "external_catalog"}), encoding="utf-8")
            completed = subprocess.run([str(LAUNCHER), "bibliography", "route", "--input", str(source)],
                                       capture_output=True, text=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(completed.stdout)["results"][0]["edition_id"], "e1")


if __name__ == "__main__":
    unittest.main()
