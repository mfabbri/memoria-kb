from __future__ import annotations

import os
import sys
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from caduti_fonti_report.document_analysis.bibliographic_discovery import catalog_snapshot
from caduti_fonti_report.document_analysis.source_document_catalog import resolve_source_documents
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class BibliographicAcquisitionTests(unittest.TestCase):
    def test_istoreco_registry_has_four_levels(self) -> None:
        sources = ROOT.parent / "memoria-sources"
        registry = yaml.safe_load((sources / "registry" / "camalanca_fonti.yaml").read_text(encoding="utf-8-sig"))
        self.assertIn("istoreco_cne", registry["enabled_sources"])
        self.assertEqual(sum(source["id"] == "istoreco_cne" for source in registry["sources"]), 1)
        for folder, root_key in (("source_profiles", "search_profile"),
                                 ("source_strategies", "search_strategy"),
                                 ("source_result_logic", "result_logic"),
                                 ("source_detail_logic", "detail_logic")):
            payload = yaml.safe_load((sources / folder / "istoreco_cne.yaml").read_text(encoding="utf-8"))
            self.assertEqual(payload[root_key]["source_id"], "istoreco_cne")

    @staticmethod
    def pdf_bytes(*page_texts: str) -> bytes:
        writer = PdfWriter()
        for page_text in page_texts:
            page = writer.add_blank_page(width=300, height=300)
            font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                     NameObject("/Subtype"): NameObject("/Type1"),
                                     NameObject("/BaseFont"): NameObject("/Helvetica")})
            page[NameObject("/Resources")] = DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
            stream = DecodedStreamObject()
            stream.set_data(f"BT /F1 12 Tf 50 250 Td ({page_text}) Tj ET".encode("ascii"))
            page[NameObject("/Contents")] = writer._add_object(stream)
        output = io.BytesIO()
        writer.write(output)
        return output.getvalue()

    @staticmethod
    def epub_bytes(*section_texts: str, bad_href: bool = False) -> bytes:
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
            archive.writestr("META-INF/container.xml",
                             '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                             '<rootfiles><rootfile full-path="OEBPS/content.opf"/></rootfiles></container>')
            items = "".join(f'<item id="c{i}" href="{"../secret.xhtml" if bad_href and i == 1 else f"chapter{i}.xhtml"}" media-type="application/xhtml+xml"/>'
                            for i in range(1, len(section_texts) + 1))
            refs = "".join(f'<itemref idref="c{i}"/>' for i in range(1, len(section_texts) + 1))
            archive.writestr("OEBPS/content.opf", f'<package xmlns="http://www.idpf.org/2007/opf">'
                             f'<manifest>{items}</manifest><spine>{refs}</spine></package>')
            for i, text in enumerate(section_texts, 1):
                archive.writestr(f"OEBPS/chapter{i}.xhtml",
                                 f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Chapter</title></head>'
                                 f'<body><p>{text}</p></body></html>')
        return output.getvalue()

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "selected.txt"
        self.source.write_text("La Resistenza in Romagna. Una testimonianza sintetica.\n", encoding="utf-8")
        self.db = self.root / "evidence.sqlite"
        SQLiteEvidenceStore(self.db).init_schema()
        self.run_dir = self.root / "run"
        self.snapshot_path = self.root / "discovery.json"
        snapshot = catalog_snapshot(self.snapshot_path, {"editions": [{"edition_id": "edition:1", "title": "Test fixture"}],
                                                     "holdings": [{"holding_id": "holding:1", "edition_id": "edition:1",
                                                                   "source_id": "open_library", "source_record_id": "/books/OL123M",
                                                                   "record_url": "https://openlibrary.org/books/OL123M"}]},
                                    [{"asset_id": "asset:1", "holding_id": "holding:1",
                                      "download_permission": "ALLOWED", "access_status": "FULL_TEXT_AVAILABLE",
                                      "evidence_url": "https://openlibrary.org/books/OL123M"}])
        self.approval = {"source_id": "open_library", "source_record_id": "/books/OL123M",
                         "edition_id": "edition:1", "holding_id": "holding:1", "asset_id": "asset:1",
                         "title": "Test fixture", "url": "https://openlibrary.org/books/OL123M",
                         "local_path": str(self.source), "expected_sha256": hashlib.sha256(self.source.read_bytes()).hexdigest(),
                         "approval_id": "synthetic-approval:1", "approved": True, "download_permission": "ALLOWED",
                         "catalog_snapshot_path": str(self.snapshot_path), "catalog_snapshot_sha256": snapshot["snapshot_sha256"],
                         "expires_at": (datetime.now(UTC) + timedelta(days=1)).isoformat()}
        self.approval_path = self.root / "approval.json"

    def call(self, command: str, *extra: str, payload: dict | None = None) -> subprocess.CompletedProcess[str]:
        if payload is not None:
            self.approval_path.write_text(json.dumps(payload), encoding="utf-8")
        return subprocess.run([str(LAUNCHER), "bibliography", command, "--input", str(self.approval_path),
                               "--database", str(self.db), *extra], capture_output=True, text=True, check=False)

    def test_launcher_preview_apply_retry_and_retrieve(self) -> None:
        preview = self.call("acquire-text", "--run-dir", str(self.run_dir), payload=self.approval)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertFalse(self.run_dir.exists())
        applied = self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        receipt = json.loads(applied.stdout)["receipt"]
        self.assertTrue(receipt["indexed"])
        resolved = resolve_source_documents(self.db, {receipt["source_document_id"]}, include_metadata=True)
        self.assertEqual(resolved["documents"][0]["source_id"], "open_library")
        self.assertEqual(hashlib.sha256(Path(receipt["original_path"]).read_bytes()).hexdigest(), receipt["original_sha256"])
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply").returncode, 0)
        saved_path = self.run_dir / "acquisition-receipt.json"
        legacy = {key: value for key, value in receipt.items()
                  if key not in ("text_coverage_status", "empty_text_pages")}
        saved_path.write_text(json.dumps(legacy), encoding="utf-8")
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply").returncode, 0)
        # Retrieval consumes the receipt, not the approval file.
        retrieved = subprocess.run([str(LAUNCHER), "bibliography", "retrieve-text", "--input",
                                    str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                                    "--query", "Romagna"], capture_output=True, text=True, check=False)
        self.assertEqual(retrieved.returncode, 0, retrieved.stderr)
        result = json.loads(retrieved.stdout)
        self.assertTrue(result["match"])
        self.assertEqual(result["source_document_id"], receipt["source_document_id"])
        self.assertFalse(result["claim_eligible"])

    def test_rejects_expired_rights_and_tampering(self) -> None:
        expired = {**self.approval, "expires_at": (datetime.now(UTC) - timedelta(days=1)).isoformat()}
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply", payload=expired).returncode, 2)
        denied = {**self.approval, "download_permission": "UNKNOWN"}
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply", payload=denied).returncode, 2)
        wrong_snapshot = {**self.approval, "catalog_snapshot_sha256": "0" * 64}
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply", payload=wrong_snapshot).returncode, 2)
        wrong_asset = {**self.approval, "asset_id": "asset:other"}
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply", payload=wrong_asset).returncode, 2)
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply", payload=self.approval).returncode, 0)
        index = self.run_dir / "text-index.json"
        index.write_text("{}", encoding="utf-8")
        bad = subprocess.run([str(LAUNCHER), "bibliography", "retrieve-text", "--input",
                              str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                              "--query", "Romagna"], capture_output=True, text=True, check=False)
        self.assertEqual(bad.returncode, 2)

    def test_pdf_text_layer_page_locator_and_tamper(self) -> None:
        pdf = self.root / "selected.pdf"
        pdf.write_bytes(self.pdf_bytes("Page one", "Resistenza Romagna"))
        approved = {**self.approval, "local_path": str(pdf),
                    "expected_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
        preview = self.call("acquire-pdf", "--run-dir", str(self.run_dir), payload=approved)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertFalse(self.run_dir.exists())
        applied = self.call("acquire-pdf", "--run-dir", str(self.run_dir), "--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        receipt = json.loads(applied.stdout)["receipt"]
        self.assertEqual(receipt["media_type"], "application/pdf")
        self.assertEqual(receipt["page_count"], 2)
        self.assertEqual(self.call("acquire-pdf", "--run-dir", str(self.run_dir), "--apply").returncode, 0)
        retrieved = subprocess.run([str(LAUNCHER), "bibliography", "retrieve-text", "--input",
                                    str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                                    "--query", "Romagna"], capture_output=True, text=True, check=False)
        self.assertEqual(retrieved.returncode, 0, retrieved.stderr)
        result = json.loads(retrieved.stdout)
        self.assertEqual(result["locator"]["page"], 2)
        self.assertFalse(result["claim_eligible"])
        receipt_path = self.run_dir / "acquisition-receipt.json"
        altered = {**receipt, "media_type": "text/plain"}
        receipt_path.write_text(json.dumps(altered), encoding="utf-8")
        self.assertEqual(subprocess.run([str(LAUNCHER), "bibliography", "retrieve-text", "--input",
                                         str(receipt_path), "--database", str(self.db), "--query", "Romagna"],
                                        capture_output=True, text=True, check=False).returncode, 2)
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        Path(receipt["original_path"]).write_bytes(b"%PDF-corrupt")
        self.assertEqual(subprocess.run([str(LAUNCHER), "bibliography", "retrieve-text", "--input",
                                         str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                                         "--query", "Romagna"], capture_output=True, text=True, check=False).returncode, 2)

    def test_pdf_without_text_layer_is_rejected(self) -> None:
        pdf = self.root / "image-only.pdf"
        pdf.write_bytes(self.pdf_bytes(""))
        approved = {**self.approval, "local_path": str(pdf),
                    "expected_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
        result = self.call("acquire-pdf", "--run-dir", str(self.run_dir), "--apply", payload=approved)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.run_dir.exists())

    def test_acquisition_draft_binds_snapshot_without_approval(self) -> None:
        selection = {"catalog_snapshot_path": str(self.snapshot_path), "holding_id": "holding:1",
                     "asset_id": "asset:1", "local_path": str(self.source),
                     "rights_basis_url": "https://openlibrary.org/books/OL123M"}
        input_path = self.root / "selection.json"
        input_path.write_text(json.dumps(selection), encoding="utf-8")
        command = [str(LAUNCHER), "bibliography", "acquisition-draft", "--input", str(input_path)]
        response = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(response.returncode, 0, response.stderr)
        draft = json.loads(response.stdout)["approval_draft"]
        self.assertFalse(draft["approved"])
        self.assertEqual(draft["expected_sha256"], self.approval["expected_sha256"])
        self.assertEqual(draft["edition_id"], self.approval["edition_id"])
        self.assertFalse(self.run_dir.exists())
        forged = {**draft, "approved": True, "expires_at": (datetime.now(UTC) + timedelta(days=1)).isoformat()}
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply", payload=forged).returncode, 2)
        selection["rights_basis_url"] = "https://other.example/terms"
        input_path.write_text(json.dumps(selection), encoding="utf-8")
        self.assertEqual(subprocess.run(command, capture_output=True, text=True, check=False).returncode, 2)

    def test_pdf_coverage_reports_partial_and_none(self) -> None:
        pdf = self.root / "selected.pdf"
        pdf.write_bytes(self.pdf_bytes("Resistenza", ""))
        selection = {"local_path": str(pdf), "expected_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
        input_path = self.root / "coverage-input.json"
        input_path.write_text(json.dumps(selection), encoding="utf-8")
        command = [str(LAUNCHER), "bibliography", "pdf-coverage", "--input", str(input_path)]
        response = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(response.returncode, 0, response.stderr)
        coverage = json.loads(response.stdout)
        self.assertEqual(coverage["coverage_status"], "partial")
        self.assertEqual(coverage["empty_text_pages"], [2])
        self.assertEqual(coverage["character_count"], len("Resistenza"))
        self.assertFalse(coverage["ocr_used"])
        approved = {**self.approval, "local_path": str(pdf), "expected_sha256": selection["expected_sha256"]}
        applied = self.call("acquire-pdf", "--run-dir", str(self.run_dir), "--apply", payload=approved)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(json.loads(applied.stdout)["receipt"]["text_coverage_status"], "partial")
        retrieved = subprocess.run([str(LAUNCHER), "bibliography", "retrieve-text", "--input",
                                    str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                                    "--query", "Resistenza"], capture_output=True, text=True, check=False)
        self.assertEqual(json.loads(retrieved.stdout)["text_coverage_status"], "partial")
        pdf.write_bytes(self.pdf_bytes("", ""))
        selection["expected_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        input_path.write_text(json.dumps(selection), encoding="utf-8")
        response = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(json.loads(response.stdout)["coverage_status"], "none")

    def test_retrieve_matches_and_explicit_corpus_fail_closed(self) -> None:
        self.source.write_text("Romagna prima. Romagna seconda.", encoding="utf-8")
        txt_approval = {**self.approval, "expected_sha256": hashlib.sha256(self.source.read_bytes()).hexdigest()}
        txt_run = self.root / "txt-run"
        self.assertEqual(self.call("acquire-text", "--run-dir", str(txt_run), "--apply", payload=txt_approval).returncode, 0)
        pdf = self.root / "second.pdf"
        pdf.write_bytes(self.pdf_bytes("Prima pagina", "Romagna terza"))
        pdf_approval = {**self.approval, "local_path": str(pdf),
                        "expected_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
        pdf_run = self.root / "pdf-run"
        self.assertEqual(self.call("acquire-pdf", "--run-dir", str(pdf_run), "--apply", payload=pdf_approval).returncode, 0)
        match_command = [str(LAUNCHER), "bibliography", "retrieve-matches", "--input",
                         str(txt_run / "acquisition-receipt.json"), "--database", str(self.db),
                         "--query", "Romagna", "--limit", "1"]
        matches = subprocess.run(match_command, capture_output=True, text=True, check=False)
        self.assertEqual(matches.returncode, 0, matches.stderr)
        self.assertEqual(json.loads(matches.stdout)["hit_count"], 1)
        self.assertTrue(json.loads(matches.stdout)["truncated"])
        manifest_path = self.root / "corpus.json"
        manifest = {"receipt_paths": [str(txt_run / "acquisition-receipt.json"),
                                      str(pdf_run / "acquisition-receipt.json")]}
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        corpus_command = [str(LAUNCHER), "bibliography", "search-corpus", "--input", str(manifest_path),
                          "--database", str(self.db), "--query", "Romagna"]
        corpus = subprocess.run(corpus_command, capture_output=True, text=True, check=False)
        self.assertEqual(corpus.returncode, 0, corpus.stderr)
        result = json.loads(corpus.stdout)
        self.assertEqual(result["document_count"], 2)
        self.assertEqual(result["hit_count"], 3)
        self.assertEqual(result["documents"][1]["hits"][0]["locator"]["page"], 2)
        self.assertFalse(result["claim_eligible"])
        route_path = self.root / "route.json"
        route_path.write_text(json.dumps({"mode": "internal", "query": "Romagna",
                                          "corpus_manifest": manifest, "database_path": str(self.db),
                                          "limit": 2}), encoding="utf-8")
        routed = subprocess.run([str(LAUNCHER), "bibliography", "route", "--input", str(route_path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(routed.returncode, 0, routed.stderr)
        routed_result = json.loads(routed.stdout)
        self.assertEqual(len(routed_result["results"]), 2)
        self.assertEqual([row["locator"]["start"] for row in routed_result["results"]], [0, 15])
        self.assertIn("internal_results_truncated", routed_result["warnings"])
        self.assertFalse(routed_result["live_executed"])
        route_path.write_text(json.dumps({"mode": "internal", "query": "Romagna",
                                          "corpus_manifest_path": str(manifest_path),
                                          "database_path": str(self.db), "limit": 2}), encoding="utf-8")
        file_routed = subprocess.run([str(LAUNCHER), "bibliography", "route", "--input", str(route_path)],
                                     capture_output=True, text=True, check=False)
        self.assertEqual(file_routed.returncode, 0, file_routed.stderr)
        self.assertEqual(json.loads(file_routed.stdout)["corpus_manifest"]["sha256"],
                         hashlib.sha256(manifest_path.read_bytes()).hexdigest())
        limited = subprocess.run([*corpus_command, "--limit", "2"], capture_output=True, text=True, check=False)
        self.assertEqual(json.loads(limited.stdout)["hit_count"], 2)
        self.assertTrue(json.loads(limited.stdout)["truncated"])
        manifest["receipt_paths"].append(manifest["receipt_paths"][0])
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        self.assertEqual(subprocess.run(corpus_command, capture_output=True, text=True, check=False).returncode, 2)
        manifest["receipt_paths"].pop()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        (pdf_run / "text-index.json").write_text("{}", encoding="utf-8")
        self.assertEqual(subprocess.run(corpus_command, capture_output=True, text=True, check=False).returncode, 2)
        self.assertEqual(subprocess.run([str(LAUNCHER), "bibliography", "route", "--input", str(route_path)],
                                        capture_output=True, text=True, check=False).returncode, 2)

    def test_read_pdf_pages_from_verified_receipt(self) -> None:
        pdf = self.root / "selected.pdf"
        pdf.write_bytes(self.pdf_bytes("Prima pagina", "Seconda pagina Romagna"))
        approved = {**self.approval, "local_path": str(pdf),
                    "expected_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
        self.assertEqual(self.call("acquire-pdf", "--run-dir", str(self.run_dir), "--apply", payload=approved).returncode, 0)
        command = [str(LAUNCHER), "bibliography", "read-pdf-pages", "--input",
                   str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                   "--start-page", "2", "--end-page", "2"]
        response = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(response.returncode, 0, response.stderr)
        result = json.loads(response.stdout)
        self.assertEqual(result["pages"][0]["text"], "Seconda pagina Romagna")
        self.assertEqual(result["page_count"], 2)
        self.assertFalse(result["claim_eligible"])
        command[-1] = "3"
        self.assertEqual(subprocess.run(command, capture_output=True, text=True, check=False).returncode, 2)

    def test_epub_spine_acquisition_and_locator(self) -> None:
        epub = self.root / "selected.epub"
        epub.write_bytes(self.epub_bytes("Romagna prima", "Romagna seconda"))
        approved = {**self.approval, "local_path": str(epub),
                    "expected_sha256": hashlib.sha256(epub.read_bytes()).hexdigest()}
        applied = self.call("acquire-epub", "--run-dir", str(self.run_dir), "--apply", payload=approved)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        receipt = json.loads(applied.stdout)["receipt"]
        self.assertEqual(receipt["media_type"], "application/epub+zip")
        self.assertEqual(receipt["section_count"], 2)
        self.assertEqual(self.call("acquire-epub", "--run-dir", str(self.run_dir), "--apply").returncode, 0)
        command = [str(LAUNCHER), "bibliography", "retrieve-matches", "--input",
                   str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                   "--query", "Romagna"]
        response = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(response.returncode, 0, response.stderr)
        result = json.loads(response.stdout)
        self.assertEqual(result["hit_count"], 2)
        self.assertEqual(result["hits"][1]["locator"]["section_href"], "OEBPS/chapter2.xhtml")
        index_path = self.run_dir / "text-index.json"
        index = json.loads(index_path.read_text(encoding="utf-8"))
        index["section_hrefs"][1] = "OEBPS/other.xhtml"
        index_path.write_text(json.dumps(index), encoding="utf-8")
        self.assertEqual(subprocess.run(command, capture_output=True, text=True, check=False).returncode, 2)

    def test_epub_rejects_escaping_spine_path(self) -> None:
        epub = self.root / "selected.epub"
        epub.write_bytes(self.epub_bytes("Romagna", bad_href=True))
        approved = {**self.approval, "local_path": str(epub),
                    "expected_sha256": hashlib.sha256(epub.read_bytes()).hexdigest()}
        self.assertEqual(self.call("acquire-epub", "--run-dir", str(self.run_dir), "--apply", payload=approved).returncode, 2)
        self.assertFalse(self.run_dir.exists())

    def test_whole_word_mode_excludes_substrings(self) -> None:
        self.source.write_text("Roma Romagna roma.", encoding="utf-8")
        approved = {**self.approval, "expected_sha256": hashlib.sha256(self.source.read_bytes()).hexdigest()}
        self.assertEqual(self.call("acquire-text", "--run-dir", str(self.run_dir), "--apply", payload=approved).returncode, 0)
        command = [str(LAUNCHER), "bibliography", "retrieve-matches", "--input",
                   str(self.run_dir / "acquisition-receipt.json"), "--database", str(self.db),
                   "--query", "Roma"]
        substring = json.loads(subprocess.run(command, capture_output=True, text=True, check=True).stdout)
        whole = json.loads(subprocess.run([*command, "--whole-word"], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(substring["hit_count"], 3)
        self.assertEqual(whole["hit_count"], 2)
        self.assertEqual(whole["match_mode"], "whole_word")
        manifest = self.root / "word-corpus.json"
        manifest.write_text(json.dumps({"receipt_paths": [str(self.run_dir / "acquisition-receipt.json")]}),
                            encoding="utf-8")
        corpus = subprocess.run([str(LAUNCHER), "bibliography", "search-corpus", "--input", str(manifest),
                                 "--database", str(self.db), "--query", "Roma", "--whole-word"],
                                capture_output=True, text=True, check=False)
        self.assertEqual(json.loads(corpus.stdout)["hit_count"], 2)

    def test_citation_packet_revalidates_exact_quote(self) -> None:
        pdf = self.root / "selected.pdf"
        pdf.write_bytes(self.pdf_bytes("Prima pagina", "Romagna seconda"))
        approved = {**self.approval, "local_path": str(pdf),
                    "expected_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
        applied = self.call("acquire-pdf", "--run-dir", str(self.run_dir), "--apply", payload=approved)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        receipt_path = self.run_dir / "acquisition-receipt.json"
        matches = subprocess.run([str(LAUNCHER), "bibliography", "retrieve-matches", "--input",
                                  str(receipt_path), "--database", str(self.db), "--query", "Romagna"],
                                 capture_output=True, text=True, check=True)
        locator = json.loads(matches.stdout)["hits"][0]["locator"]
        selected = {"items": [{"receipt_path": str(receipt_path), "start": locator["start"],
                               "end": locator["end"], "expected_quote": "Romagna"}]}
        input_path = self.root / "selected-passages.json"
        input_path.write_text(json.dumps(selected), encoding="utf-8")
        command = [str(LAUNCHER), "bibliography", "citation-packet", "--input", str(input_path),
                   "--database", str(self.db)]
        response = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(response.returncode, 0, response.stderr)
        packet = json.loads(response.stdout)
        self.assertEqual(packet["passages"][0]["locator"]["page"], 2)
        from tests.test_candidate_evidence_claim_review import claim, write_claims

        claims_path = self.root / "claims.json"
        write_claims(claims_path, [claim(**{"@id": "claim:bibliographic-fixture",
                                          "source_document_id": packet["passages"][0]["source_document_id"]})])
        preview_dir = self.root / "citation-preview"
        preview = subprocess.run([str(LAUNCHER), "review", "claims-preview", "--claims-json", str(claims_path),
                                  "--source-documents-db", str(self.db), "--output-dir", str(preview_dir),
                                  "--citation-claim-id", "claim:bibliographic-fixture",
                                  "--citation-selection", str(input_path)],
                                 capture_output=True, text=True, check=False)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        queue = json.loads((preview_dir / "candidate_claim_review_queue.json").read_text(encoding="utf-8"))
        self.assertEqual(queue["items"][0]["bibliographic_citation"]["packet_sha256"], packet["packet_sha256"])
        selected["items"][0]["expected_quote"] = "changed"
        input_path.write_text(json.dumps(selected), encoding="utf-8")
        self.assertEqual(subprocess.run([str(LAUNCHER), "review", "claims-preview", "--claims-json", str(claims_path),
                                         "--source-documents-db", str(self.db), "--output-dir", str(preview_dir),
                                         "--citation-claim-id", "claim:bibliographic-fixture",
                                         "--citation-selection", str(input_path)],
                                        capture_output=True, text=True, check=False).returncode, 1)
        self.assertEqual(packet["passages"][0]["quote"], "Romagna")
        self.assertEqual(packet["passages"][0]["confidence"], "unassessed")
        self.assertFalse(packet["claim_eligible"])
        selected["items"][0]["expected_quote"] = "Bologna"
        input_path.write_text(json.dumps(selected), encoding="utf-8")
        self.assertEqual(subprocess.run(command, capture_output=True, text=True, check=False).returncode, 2)
        input_path.write_text(json.dumps({"items": [{**selected["items"][0], "expected_quote": "Romagna"}]}),
                              encoding="utf-8")
        (self.run_dir / "text-index.json").write_text("{}", encoding="utf-8")
        self.assertEqual(subprocess.run(command, capture_output=True, text=True, check=False).returncode, 2)


if __name__ == "__main__":
    unittest.main()
