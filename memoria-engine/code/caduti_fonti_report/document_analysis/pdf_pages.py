"""Render the pages of one explicit PDF into hash-bound images; no OCR."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import Any

MANIFEST_NAME = "pdf-pages-manifest.json"
MIN_DPI, MAX_DPI = 72, 600
MAX_SIDE_PIXELS = 6000


def export_pdf_pages(*, pdf_path: Path, output_dir: Path, dpi: int = 300,
                     apply: bool = False) -> dict[str, Any]:
    """Preview, or with apply write one lossless TIFF per page plus a provenance manifest."""
    try:
        import pypdfium2 as pdfium
    except ImportError as error:
        raise ValueError("pypdfium2 non installato: installare l'extra 'ocr'") from error

    if not MIN_DPI <= dpi <= MAX_DPI:
        raise ValueError(f"dpi deve essere tra {MIN_DPI} e {MAX_DPI}")
    pdf_path = Path(pdf_path).resolve(strict=True)
    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise ValueError("--pdf deve indicare un file PDF")
    output_dir = Path(output_dir).resolve()
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        raise ValueError("--output-dir deve essere nuova o vuota")

    # Hash and render the same bytes, so the manifest cannot describe another file.
    raw = pdf_path.read_bytes()
    pdf_sha256 = hashlib.sha256(raw).hexdigest()
    try:
        document = pdfium.PdfDocument(raw)
    except pdfium.PdfiumError as error:
        raise ValueError("PDF non leggibile") from error
    try:
        report: dict[str, Any] = {
            "@type": "PdfPageImageSet", "schema_version": 1,
            "pdf_path": str(pdf_path), "pdf_sha256": pdf_sha256,
            "page_count": len(document), "requested_dpi": dpi,
            "renderer": f"pypdfium2 {pdfium.version.PYPDFIUM_INFO}",
            "review_status": "unreviewed", "claim_eligible": False,
            "apply": apply, "pages": [],
        }
        if not apply:
            return report
        document.init_forms()  # without it filled form fields are not drawn
        output_dir.mkdir(parents=True, exist_ok=True)
        for index in range(len(document)):
            try:
                page = document[index]
            except pdfium.PdfiumError as error:
                raise ValueError(f"pagina {index + 1} non leggibile: export interrotto") from error
            longest_side = max(page.get_size())  # PDF points, 72 per inch
            scale = min(dpi / 72, MAX_SIDE_PIXELS / longest_side)
            image = page.render(scale=scale).to_pil()
            buffer = io.BytesIO()
            image.save(buffer, format="TIFF", compression="tiff_deflate",
                       dpi=(scale * 72, scale * 72))
            content = buffer.getvalue()
            name = f"{pdf_sha256[:12]}-p{index + 1:04d}.tif"
            with (output_dir / name).open("xb") as handle:
                handle.write(content)
            report["pages"].append({
                "page_number": index + 1, "file": name,
                "sha256": hashlib.sha256(content).hexdigest(),
                "width": image.width, "height": image.height,
                "effective_dpi": round(scale * 72, 2),
            })
            page.close()
    finally:
        document.close()
    # Written last: a directory without manifest is an interrupted export.
    with (output_dir / MANIFEST_NAME).open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    return report
