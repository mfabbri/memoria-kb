from __future__ import annotations

import os
import sys
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from caduti_fonti_report.document_analysis.bibliographic_acquisition import acquisition_draft
from caduti_fonti_report.document_analysis.bibliographic_discovery import catalog_snapshot
from caduti_fonti_report.document_analysis.bibliographic_publication_audit import (
    audit_publication,
    publication_dossier,
    read_publication_pages,
)

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


def pdf_bytes(*texts: str) -> bytes:
    writer = PdfWriter()
    for content in texts:
        page = writer.add_blank_page(width=300, height=300)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                 NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 50 250 Td ({content}) Tj ET".encode("ascii"))
        page[NameObject("/Contents")] = writer._add_object(stream)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


class PublicationAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pdf = self.root / "publication.pdf"
        self.pdf.write_bytes(pdf_bytes("Dizionario della Resistenza", "Indice", "Ultima pagina"))
        self.record_url = "https://istoreco.example/pubblicazione"
        self.asset_url = "https://istoreco.example/pubblicazione.pdf"
        self.snapshot = self.root / "snapshot.json"
        catalog_snapshot(self.snapshot, {"editions": [{"edition_id": "edition:1",
            "title": "Dizionario della Resistenza", "document_type": "digital_monograph_pdf",
            "authors": ["Fabrizio Achilli", "Carla Antonini"]}],
            "holdings": [{"holding_id": "holding:1", "edition_id": "edition:1",
                          "source_id": "istoreco_cne", "source_record_id": "record:1",
                          "record_url": self.record_url}]},
            [{"asset_id": "asset:1", "holding_id": "holding:1",
              "download_permission": "ALLOWED", "access_status": "FULL_TEXT_AVAILABLE",
              "evidence_url": self.asset_url}])
        self.selection = {"catalog_snapshot_path": str(self.snapshot), "holding_id": "holding:1",
                          "asset_id": "asset:1", "local_path": str(self.pdf),
                          "rights_basis_url": self.record_url}
        self.draft = acquisition_draft(self.selection)["approval_draft"]

    def test_title_corroborated_but_completeness_not_inferred(self):
        result = audit_publication(self.draft)
        self.assertEqual(result["identity_status"], "title_corroborated")
        self.assertEqual(result["scope_status"], "undetermined")
        self.assertEqual((result["page_count"], result["text_page_count"]), (3, 3))
        self.assertEqual(result["qualified_complete_monograph_count"], 0)
        self.assertFalse(result["full_text_verified"])
        self.assertIsNone(result["source_document_id"])
        self.assertFalse(result["claim_eligible"])
        self.assertFalse((self.root / "evidence.sqlite").exists())

    def test_extract_marker_and_missing_title(self):
        self.pdf.write_bytes(pdf_bytes("Estratto dal Dizionario della Resistenza", "Pagina finale"))
        draft = acquisition_draft(self.selection)["approval_draft"]
        result = audit_publication(draft)
        self.assertEqual(result["scope_status"], "possible_extract")
        self.assertEqual(result["qualified_complete_monograph_count"], 0)
        self.pdf.write_bytes(pdf_bytes("Testo senza titolo", "Pagina finale"))
        draft = acquisition_draft(self.selection)["approval_draft"]
        self.assertEqual(audit_publication(draft)["identity_status"], "unresolved")

    def test_hash_and_binding_mismatch_fail_closed(self):
        changed = {**self.draft, "expected_sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "Draft does not match"):
            audit_publication(changed)
        changed = {**self.draft, "approved": True}
        with self.assertRaisesRegex(ValueError, "Draft does not match"):
            audit_publication(changed)
        self.pdf.write_bytes(self.pdf.read_bytes() + b"altered")
        with self.assertRaisesRegex(ValueError, "Draft does not match"):
            audit_publication(self.draft)

    def test_launcher_prints_audit_without_database_write(self):
        path = self.root / "draft.json"
        path.write_text(json.dumps(self.draft), encoding="utf-8")
        completed = subprocess.run([str(LAUNCHER), "bibliography", "publication-audit", "--input", str(path)],
                                   capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["original_sha256"], hashlib.sha256(self.pdf.read_bytes()).hexdigest())
        self.assertEqual(result["source_id"], "istoreco_cne")
        self.assertFalse((self.root / "evidence.sqlite").exists())

    def test_selected_pages_are_bounded_and_hash_bound(self):
        result = read_publication_pages(self.draft, [1, 3])
        self.assertEqual([page["page"] for page in result["pages"]], [1, 3])
        self.assertIn("Ultima pagina", result["pages"][1]["text"])
        self.assertEqual(result["original_sha256"], self.draft["expected_sha256"])
        with self.assertRaisesRegex(ValueError, "one to five"):
            read_publication_pages(self.draft, [1, 1])
        with self.assertRaisesRegex(ValueError, "one to five"):
            read_publication_pages(self.draft, [4])

    def test_editorial_dossier_separates_internal_consistency_from_completeness(self):
        self.pdf.write_bytes(pdf_bytes(
            "Dizionario della Resistenza", "Autori: Fabrizio Achilli, Carla Antonini, Gian Luigi Cavanna Progetto e coordinamento",
            "Indice Voce A p.1", "Indice Voce B p.3", "2 Corpo", "3 Abbreviazioni"))
        draft = acquisition_draft(self.selection)["approval_draft"]
        result = publication_dossier(draft, index_pages=[3, 4], credits_page=2)
        self.assertEqual(result["max_index_page_reference"], 3)
        self.assertEqual(result["last_pdf_page_printed_number"], 3)
        self.assertEqual(result["frontmatter_page_offset_candidate"], 3)
        self.assertEqual(result["internal_extent_status"], "consistent_candidate")
        self.assertEqual(result["file_authors_unlisted_in_record"], ["Gian Luigi Cavanna"])
        self.assertEqual(result["record_authors_missing_in_file"], [])
        self.assertEqual(result["credits_parse_status"], "candidate_list_found")
        self.assertEqual(len(result["index_page_text_sha256"]), 2)
        self.assertFalse(result["handoff"]["ready_for_source_document_registration"])
        self.assertEqual(result["independent_extent_status"], "missing")
        self.assertEqual(result["qualified_complete_monograph_count"], 0)
        self.assertFalse(result["full_text_verified"])
        self.assertEqual(result["dossier_sha256"], publication_dossier(draft, index_pages=[3, 4], credits_page=2)["dossier_sha256"])

    def test_dossier_extract_or_bad_pagination_stays_unresolved(self):
        self.pdf.write_bytes(pdf_bytes("Estratto Dizionario della Resistenza", "Autori: Fabrizio Achilli Progetto di ricerca",
                                       "Indice Voce p.10", "2 Fine"))
        draft = acquisition_draft(self.selection)["approval_draft"]
        result = publication_dossier(draft, index_pages=[3], credits_page=2)
        self.assertEqual(result["internal_extent_status"], "unresolved")
        self.assertEqual(result["publication_scope_status"], "possible_extract")
        self.assertEqual(result["record_authors_missing_in_file"], ["Carla Antonini"])
        with self.assertRaisesRegex(ValueError, "Draft does not match"):
            publication_dossier({**draft, "expected_sha256": "0" * 64}, index_pages=[3], credits_page=2)

    def test_unparsed_credits_do_not_imply_missing_authors(self):
        self.pdf.write_bytes(pdf_bytes("Dizionario della Resistenza", "No author heading",
                                       "Indice Voce p.1", "1 Abbreviazioni"))
        draft = acquisition_draft(self.selection)["approval_draft"]
        result = publication_dossier(draft, index_pages=[3], credits_page=2)
        self.assertEqual(result["credits_parse_status"], "unresolved")
        self.assertEqual(result["record_authors_missing_in_file"], [])

    def test_launcher_pages_and_dossier(self):
        self.pdf.write_bytes(pdf_bytes("Dizionario della Resistenza", "Autori: Fabrizio Achilli Progetto di ricerca",
                                       "Indice Voce p.1", "1 Abbreviazioni"))
        draft = acquisition_draft(self.selection)["approval_draft"]
        path = self.root / "draft.json"
        path.write_text(json.dumps(draft), encoding="utf-8")
        pages = subprocess.run([str(LAUNCHER), "bibliography", "publication-pages", "--input", str(path),
                                "--pages", "2", "4"], capture_output=True, text=True, check=False)
        self.assertEqual(pages.returncode, 0, pages.stderr)
        self.assertEqual(len(json.loads(pages.stdout)["pages"]), 2)
        dossier = subprocess.run([str(LAUNCHER), "bibliography", "publication-dossier", "--input", str(path),
                                  "--index-pages", "3", "--credits-page", "2"],
                                 capture_output=True, text=True, check=False)
        self.assertEqual(dossier.returncode, 0, dossier.stderr)
        self.assertFalse(json.loads(dossier.stdout)["claim_eligible"])
        self.assertFalse((self.root / "evidence.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
