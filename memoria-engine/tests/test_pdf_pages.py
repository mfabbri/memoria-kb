import hashlib
import json

import pytest
from pypdf import PdfWriter
from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject, NameObject,
                           NumberObject, TextStringObject)

from caduti_fonti_report.document_analysis.pdf_pages import MANIFEST_NAME, export_pdf_pages
from caduti_fonti_report.document_analysis.ocr_tesseract import _validate_raw_image
from caduti_fonti_report.memoria_cli import main

pytest.importorskip("pypdfium2")
Image = pytest.importorskip("PIL.Image")


def _pdf(path, sizes=((200, 300), (300, 200))):
    writer = PdfWriter()
    for width, height in sizes:
        writer.add_blank_page(width=width, height=height)
    with path.open("wb") as handle:
        writer.write(handle)
    return path


def test_preview_writes_nothing(tmp_path):
    report = export_pdf_pages(pdf_path=_pdf(tmp_path / "a.pdf"), output_dir=tmp_path / "out")

    assert report["page_count"] == 2
    assert report["pages"] == []
    assert not (tmp_path / "out").exists()


def test_apply_writes_hash_bound_pages_and_leaves_pdf_unchanged(tmp_path):
    pdf = _pdf(tmp_path / "a.pdf")
    before = pdf.read_bytes()

    export_pdf_pages(pdf_path=pdf, output_dir=tmp_path / "out", dpi=72, apply=True)

    manifest = json.loads((tmp_path / "out" / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["pdf_sha256"] == hashlib.sha256(before).hexdigest()
    assert manifest["claim_eligible"] is False
    assert [page["page_number"] for page in manifest["pages"]] == [1, 2]
    for page in manifest["pages"]:
        content = (tmp_path / "out" / page["file"]).read_bytes()
        assert hashlib.sha256(content).hexdigest() == page["sha256"]
        assert page["file"].endswith(".tif")
        _validate_raw_image(tmp_path / "out" / page["file"])  # accepted by raw-pixel OCR
    assert (manifest["pages"][0]["width"], manifest["pages"][0]["height"]) == (200, 300)
    assert pdf.read_bytes() == before


def test_oversized_page_is_capped(tmp_path):
    pdf = _pdf(tmp_path / "big.pdf", sizes=((3000, 1500),))

    report = export_pdf_pages(pdf_path=pdf, output_dir=tmp_path / "out", dpi=300, apply=True)

    assert report["pages"][0]["width"] == 6000
    assert report["pages"][0]["effective_dpi"] == 144


@pytest.mark.parametrize("problem", ["dpi", "not_pdf", "broken", "non_empty"])
def test_invalid_input_is_rejected(tmp_path, problem):
    pdf, out, dpi = _pdf(tmp_path / "a.pdf"), tmp_path / "out", 300
    if problem == "dpi":
        dpi = 10
    elif problem == "not_pdf":
        pdf = tmp_path / "a.txt"
        pdf.write_text("x", encoding="utf-8")
    elif problem == "broken":
        pdf.write_bytes(b"not a pdf")
    else:
        out.mkdir()
        (out / "kept.txt").write_text("x", encoding="utf-8")

    with pytest.raises(ValueError):
        export_pdf_pages(pdf_path=pdf, output_dir=out, dpi=dpi, apply=True)
    assert not (out / MANIFEST_NAME).exists()


def test_unreadable_page_is_reported_without_manifest(tmp_path):
    pdfium = pytest.importorskip("pypdfium2")
    pdf = _pdf(tmp_path / "a.pdf")

    def fail(self, index):
        raise pdfium.PdfiumError("Failed to load page")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(pdfium.PdfDocument, "__getitem__", fail)
        with pytest.raises(ValueError, match="pagina 1"):
            export_pdf_pages(pdf_path=pdf, output_dir=tmp_path / "out", apply=True)
    assert not (tmp_path / "out" / MANIFEST_NAME).exists()


def test_filled_form_field_is_rendered(tmp_path):
    writer = PdfWriter()
    page = writer.add_blank_page(width=100, height=100)
    appearance = DecodedStreamObject()
    appearance.set_data(b"0 g 0 0 100 100 re f")
    appearance.update({NameObject("/Type"): NameObject("/XObject"),
                       NameObject("/Subtype"): NameObject("/Form"),
                       NameObject("/BBox"): ArrayObject(map(NumberObject, (0, 0, 100, 100)))})
    field = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
        NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject("campo"),
        NameObject("/Rect"): ArrayObject(map(NumberObject, (0, 0, 100, 100))),
        NameObject("/AP"): DictionaryObject({NameObject("/N"): writer._add_object(appearance)}),
    })
    reference = writer._add_object(field)
    page[NameObject("/Annots")] = ArrayObject([reference])
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject(
        {NameObject("/Fields"): ArrayObject([reference])})
    with (tmp_path / "form.pdf").open("wb") as handle:
        writer.write(handle)

    report = export_pdf_pages(pdf_path=tmp_path / "form.pdf", output_dir=tmp_path / "out",
                              dpi=72, apply=True)

    with Image.open(tmp_path / "out" / report["pages"][0]["file"]) as image:
        assert image.convert("L").getpixel((50, 50)) == 0


def test_cli_preview_and_error_exit_code(tmp_path, capsys):
    pdf = _pdf(tmp_path / "a.pdf")

    assert main(["documents", "pdf-pages", "--pdf", str(pdf), "--output-dir", str(tmp_path / "out")]) == 0
    assert json.loads(capsys.readouterr().out)["page_count"] == 2
    assert main(["documents", "pdf-pages", "--pdf", str(tmp_path / "missing.pdf"),
                 "--output-dir", str(tmp_path / "out")]) == 1
