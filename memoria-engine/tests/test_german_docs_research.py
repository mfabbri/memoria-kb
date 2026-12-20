import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

from caduti_fonti_report.german_docs_research import ROOT, _node_url, research  # noqa: E402


class GermanDocsResearchTests(unittest.TestCase):
    def test_select_and_acquire_one_page(self):
        root = '<a href="/ru/nodes/12-opis-12475">Опись 12475</a>'
        inventory = '<a href="/ru/nodes/34-delo-5">Дело 5 Италия 1944</a>'
        page = '{"id": 123}'
        responses = iter([root, inventory, page])
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "run"
            result = research(inventory="12475", terms=["Италия", "1944"], output=output,
                              fetch=lambda *_: next(responses), image_fetch=lambda *_: b"\xff\xd8\xfftest", delay=0)
            self.assertEqual(result["status"], "acquired")
            self.assertEqual(len(result["documents"]), 1)
            self.assertEqual(result["documents"][0]["metadata"]["review_status"], "unreviewed")
            self.assertFalse(result["documents"][0]["metadata"]["claim_eligible"])
            self.assertTrue((output / "page-0001-123.jpg").exists())
            self.assertEqual(json.loads((output / "manifest.json").read_text(encoding="utf-8"))["status"], "acquired")

    def test_ambiguous_never_downloads(self):
        responses = iter(['<a href="/ru/nodes/12-opis-12475">Опись 12475</a>',
                          '<a href="/ru/nodes/34-delo-5">Дело 5 Италия</a>'
                          '<a href="/ru/nodes/35-delo-6">Дело 6 Италия</a>'])
        with tempfile.TemporaryDirectory() as temp:
            result = research(inventory="12475", terms=["Италия"], output=Path(temp) / "run",
                              fetch=lambda *_: next(responses), image_fetch=lambda *_: self.fail(), delay=0)
            self.assertEqual(result["status"], "file_ambiguous")
            self.assertEqual(result["documents"], [])

    def test_missing_inventory_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as temp:
            result = research(inventory="12475", terms=["Italia"], output=Path(temp) / "run",
                              fetch=lambda *_: "", delay=0)
            self.assertEqual(result["status"], "inventory_missing")
            with self.assertRaises(ValueError):
                research(inventory="../x", terms=["Italia"], output=Path(temp) / "other")
        self.assertEqual(_node_url(ROOT, "https://example.org/ru/nodes/1"), "")

    def test_collection_selects_across_inventories(self):
        responses = iter([
            '<a href="/ru/nodes/12-opis-12475">Опись 12475 Танковые корпуса</a>'
            '<a href="/ru/nodes/13-opis-12476">Опись 12476 Танковые корпуса</a>',
            '<a href="/ru/nodes/34-delo-5">Дело 5 Италия</a>',
            '<a href="/ru/nodes/35-delo-6">Дело 6 Франция</a>', '{"id": 123}',
        ])
        with tempfile.TemporaryDirectory() as temp:
            result = research(inventory="", collection_term="Танковые корпуса", terms=["Италия"],
                              output=Path(temp) / "run", fetch=lambda *_: next(responses),
                              image_fetch=lambda *_: b"\xff\xd8\xfftest", delay=0)
            self.assertEqual(result["status"], "acquired")
            self.assertEqual(result["inventory"], "12475")
            self.assertIn("Opis 12475", result["documents"][0]["metadata"]["archival_reference"])

    def test_collection_budget_stops_before_fetching_inventories(self):
        root = ''.join(f'<a href="/ru/nodes/{i}-opis-{i}">Опись {i} test</a>' for i in range(1, 5))
        with tempfile.TemporaryDirectory() as temp:
            result = research(inventory="", collection_term="test", terms=["x"], output=Path(temp) / "run",
                              fetch=lambda *_: root, delay=0)
            self.assertEqual(result["status"], "inventory_ambiguous")
            self.assertEqual(len(result["visited"]), 1)

    def test_catalog_only_preserves_ambiguous_matches_without_download(self):
        responses = iter(['<a href="/ru/nodes/12-opis-12475">Опись 12475</a>',
                          '<a href="/ru/nodes/34-delo-5">Дело 5 Имола</a>'
                          '<a href="/ru/nodes/35-delo-6">Дело 6 Имола</a>'])
        with tempfile.TemporaryDirectory() as temp:
            result = research(inventory="12475", terms=["Имола"], output=Path(temp) / "run", catalog_only=True,
                              fetch=lambda *_: next(responses), image_fetch=lambda *_: self.fail(), delay=0)
            self.assertEqual(result["status"], "catalog_matches")
            self.assertEqual(len(result["candidates"]), 2)
            self.assertEqual(len(result["visited"]), 2)

    def test_start_page_and_out_of_range(self):
        root = '<a href="/ru/nodes/12-opis-12475">Опись 12475</a>'
        inventory = '<a href="/ru/nodes/34-delo-5">Дело 5 Имола</a>'
        for start, expected in ((2, "acquired"), (3, "page_out_of_range")):
            responses = iter([root, inventory, '{"id": 123}, {"id": 456}'])
            with tempfile.TemporaryDirectory() as temp:
                result = research(inventory="12475", terms=["Имола"], output=Path(temp) / "run", start_page=start,
                                  fetch=lambda *_, responses=responses: next(responses), image_fetch=lambda *_: b"\xff\xd8\xfftest", delay=0)
                self.assertEqual(result["status"], expected)
                if start == 2:
                    self.assertTrue(result["documents"][0]["local_path"].endswith("page-0002-456.jpg"))
