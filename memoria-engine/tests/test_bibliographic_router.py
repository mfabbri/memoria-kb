from __future__ import annotations

import os
import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_discovery import catalog_snapshot
from caduti_fonti_report.document_analysis.bibliographic_preview import build_bibliographic_preview
from caduti_fonti_report.document_analysis.bibliographic_router import route_research

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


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


class MultiCatalogRouterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.paths = [self.folder / "first/catalog.json", self.folder / "second/catalog.json"]

        def record(source, title):
            return {"source_id": source, "source_record_id": source + ":record",
                    "title": title, "identifiers": {"ISBN": "111"},
                    "institution": source + " library", "record_url": "https://example.invalid/" + source}

        primary = record("fixture_a", "Primary title")
        second = record("fixture_b", "Second title")
        variant = record("fixture_c", "Unique variant")
        for path, records in zip(self.paths, ([primary], [second, variant]), strict=True):
            preview = build_bibliographic_preview({"schema_version": "1", "records": records})
            catalog_snapshot(path, preview, [])
        self.request = {"mode": "external_catalog", "query": "variant",
                        "catalog_paths": list(map(str, self.paths))}

    def test_two_snapshots_variant_and_provenance_without_merging_editions(self):
        original = [path.read_bytes() for path in self.paths]
        result = route_research(self.request, live_runner=lambda *_: self.fail("Unexpected live query"))
        self.assertEqual(len(result["catalogs"]), 2)
        self.assertEqual(len(result["results"]), 1)
        found = result["results"][0]
        self.assertEqual(found["title"], "Second title")
        self.assertEqual(found["matched_titles"][0]["value"], "Unique variant")
        self.assertEqual(found["matched_titles"][0]["assertions"][0]["source_id"], "fixture_c")
        self.assertEqual(len(found["holdings"]), 2)
        self.assertEqual(found["metadata_conflicts"], ["title"])
        self.assertEqual(found["snapshot"]["path"], str(self.paths[1].resolve()))
        both = route_research({**self.request, "query": "title"})["results"]
        self.assertEqual(len(both), 2)
        self.assertEqual(both[0]["edition_id"], both[1]["edition_id"])
        self.assertNotEqual(both[0]["snapshot"]["snapshot_sha256"], both[1]["snapshot"]["snapshot_sha256"])
        self.assertFalse(result["live_executed"])
        self.assertEqual(result["historical_claims_verified"], 0)
        self.assertEqual([path.read_bytes() for path in self.paths], original)

    def test_invalid_multi_catalog_inputs_and_tampering_fail_before_live(self):
        for invalid in ([], "", [""], [123], [str(self.paths[0]), str(self.paths[0])]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    route_research({**self.request, "catalog_paths": invalid})
        with self.assertRaisesRegex(ValueError, "catalog_path or catalog_paths"):
            route_research({**self.request, "catalog_path": str(self.paths[0])})
        with self.assertRaises(OSError):
            route_research({**self.request, "catalog_paths": [str(self.folder / "missing.json")]})
        data = json.loads(self.paths[1].read_bytes())
        data["preview"]["editions"][0]["title"] = "altered"
        self.paths[1].write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "snapshot"):
            route_research({**self.request, "mode": "hybrid", "execute_live": True, "live_authorized": True},
                           live_runner=lambda *_: self.fail("Unexpected live query"))

    def test_launcher_multi_catalog_is_repeatable_and_keeps_single_catalog_compatibility(self):
        request = self.folder / "request.json"
        request.write_text(json.dumps(self.request), encoding="utf-8")
        args = [str(LAUNCHER), "bibliography", "route", "--input", str(request)]
        first = subprocess.run(args, capture_output=True, text=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = subprocess.run(args, capture_output=True, text=True, check=False)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, second.stdout)
        result = json.loads(first.stdout)
        self.assertEqual(result, route_research(self.request))
        self.assertFalse(result["results"][0]["acquired"])
        self.assertFalse(result["results"][0]["claim_eligible"])
        single = {"mode": "external_catalog", "query": "variant", "catalog_path": str(self.paths[1])}
        self.assertEqual(route_research(single)["results"], result["results"])
        request.write_text(json.dumps({**self.request, "catalog_paths": []}), encoding="utf-8")
        rejected = subprocess.run(args, capture_output=True, text=True, check=False)
        self.assertEqual(rejected.returncode, 2)


if __name__ == "__main__":
    unittest.main()
