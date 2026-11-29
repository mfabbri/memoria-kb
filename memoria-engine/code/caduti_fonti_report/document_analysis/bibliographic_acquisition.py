"""Approved text-asset acquisition into the evidence catalog, with exact lookup."""

from __future__ import annotations

import hashlib
import io
import json
import posixpath
import re
import shutil
import sqlite3
import xml.etree.ElementTree as ET
import zipfile
from bisect import bisect_right
from contextlib import closing
from dataclasses import asdict
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse, urlsplit

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from caduti_fonti_report.models import SearchRun, SourceDocument


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class _XhtmlBodyText(HTMLParser):
    _BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "section"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_body = False
        self.hidden = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
        if tag == "body":
            self.in_body = True
        elif tag in ("script", "style"):
            self.hidden += 1
        if self.in_body and tag in self._BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self.in_body and tag in self._BLOCK:
            self.parts.append("\n")
        if tag in ("script", "style") and self.hidden:
            self.hidden -= 1
        elif tag == "body":
            self.in_body = False

    def handle_data(self, data: str) -> None:
        if self.in_body and not self.hidden:
            self.parts.append(data)

    def text(self) -> str:
        lines = [re.sub(r"\s+", " ", line).strip() for line in "".join(self.parts).splitlines()]
        return "\n".join(line for line in lines if line)


def _epub_sections(raw: bytes) -> list[tuple[str, str]]:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            if archive.read("mimetype") != b"application/epub+zip" or "META-INF/encryption.xml" in archive.namelist():
                raise ValueError("Unsupported or encrypted EPUB")
            if len(archive.infolist()) > 300 or sum(item.file_size for item in archive.infolist()) > 50_000_000:
                raise ValueError("EPUB archive exceeds resource limits")
            container = ET.fromstring(archive.read("META-INF/container.xml"))
            rootfile = container.find(".//{*}rootfile")
            if rootfile is None:
                raise ValueError("EPUB has no package document")
            opf_path = rootfile.get("full-path", "")
            if not opf_path or opf_path.startswith("/") or ".." in opf_path.split("/"):
                raise ValueError("Invalid EPUB package path")
            package = ET.fromstring(archive.read(opf_path))
            manifest = package.find("{*}manifest")
            spine = package.find("{*}spine")
            if manifest is None or spine is None:
                raise ValueError("EPUB package needs manifest and spine")
            items = {item.get("id"): item for item in manifest.findall("{*}item")}
            references = spine.findall("{*}itemref")
            if not 1 <= len(references) <= 100:
                raise ValueError("EPUB spine length is unsupported")
            sections: list[tuple[str, str]] = []
            for reference in references:
                item = items.get(reference.get("idref"))
                if item is None or item.get("media-type") != "application/xhtml+xml":
                    raise ValueError("EPUB spine contains unsupported content")
                href = urlsplit(item.get("href", ""))
                relative = unquote(href.path)
                if href.scheme or href.netloc or href.query or href.fragment or not relative or relative.startswith("/") or ".." in relative.split("/"):
                    raise ValueError("Invalid EPUB spine href")
                member = posixpath.normpath(posixpath.join(posixpath.dirname(opf_path), relative))
                if member.startswith("../") or member == "..":
                    raise ValueError("EPUB spine escapes container")
                info = archive.getinfo(member)
                if info.file_size > 2_000_000:
                    raise ValueError("EPUB chapter exceeds size limit")
                chapter = archive.read(member)
                ET.fromstring(chapter)
                parser = _XhtmlBodyText()
                parser.feed(chapter.decode("utf-8-sig", errors="strict"))
                sections.append((member, parser.text()))
            return sections
    except (zipfile.BadZipFile, KeyError, ET.ParseError, UnicodeDecodeError, RuntimeError) as exc:
        raise ValueError("Invalid EPUB package or text") from exc


def _extract(raw: bytes, suffix: str, *, require_text: bool = True) -> tuple[str, list[int], list[str]]:
    if suffix == ".txt":
        text = raw.decode("utf-8-sig", errors="strict")
        return text, [0], []
    if suffix == ".epub":
        sections = _epub_sections(raw)
        parts = [content for _member, content in sections]
        starts = []
        position = 0
        for part in parts:
            starts.append(position)
            position += len(part) + 1
        text = "\f".join(parts)
        if require_text and not text.strip():
            raise ValueError("EPUB has no extractable spine text")
        return text, starts, [member for member, _content in sections]
    if suffix != ".pdf":
        raise ValueError("Unsupported text asset format")
    if not raw.startswith(b"%PDF-"):
        raise ValueError("Selected PDF has no PDF signature")
    try:
        reader = PdfReader(io.BytesIO(raw), strict=True)
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 200:
            raise ValueError("Encrypted or unsupported PDF page count")
        parts: list[str] = []
        starts: list[int] = []
        position = 0
        for page in reader.pages:
            starts.append(position)
            content = page.extract_text() or ""
            parts.append(content)
            position += len(content) + 1
    except PdfReadError as exc:
        raise ValueError("Invalid PDF or unreadable text layer") from exc
    text = "\f".join(parts)
    if require_text and not text.strip():
        raise ValueError("PDF has no extractable text layer; OCR is not enabled")
    return text, starts, []


def _empty_text_pages(text: str, starts: list[int]) -> list[int]:
    return [number for number, start in enumerate(starts, 1)
            if not text[start:(starts[number] - 1 if number < len(starts) else len(text))].strip()]


def pdf_coverage(selection: dict) -> dict:
    """Report page-level text coverage of one local PDF; no OCR or catalog writes."""
    if not isinstance(selection, dict):
        raise ValueError("PDF selection must be an object")
    path = Path(selection["local_path"])
    if path.suffix.lower() != ".pdf" or not path.is_file():
        raise ValueError("One local PDF is required")
    raw = path.read_bytes()
    digest = _sha(raw)
    if len(raw) > 30_000_000 or digest != selection["expected_sha256"]:
        raise ValueError("PDF hash/size mismatch")
    text, starts, _hrefs = _extract(raw, ".pdf", require_text=False)
    empty_pages = _empty_text_pages(text, starts)
    return {"type": "PdfTextCoverage", "local_path": str(path.resolve()), "original_sha256": digest,
            "page_count": len(starts), "text_page_count": len(starts) - len(empty_pages),
            "empty_text_pages": empty_pages, "character_count": len(text) - len(starts) + 1,
            "coverage_status": "none" if len(empty_pages) == len(starts) else "partial" if empty_pages else "complete",
            "ocr_used": False, "claim_eligible": False}


def acquisition_draft(selection: dict) -> dict:
    """Bind a selected local asset to a discovery snapshot without granting approval."""
    if not isinstance(selection, dict):
        raise ValueError("Asset selection must be an object")
    required = ("catalog_snapshot_path", "holding_id", "asset_id", "local_path", "rights_basis_url")
    if any(not isinstance(selection.get(key), str) or not selection[key].strip() for key in required):
        raise ValueError("Incomplete selected asset or rights basis")
    snapshot_path = Path(selection["catalog_snapshot_path"])
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    body = {"preview": snapshot.get("preview"), "assets": snapshot.get("assets")}
    digest = _sha(json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    if snapshot.get("snapshot_sha256") != digest:
        raise ValueError("Discovery catalog snapshot mismatch")
    holdings = [row for row in snapshot["preview"]["holdings"] if row.get("holding_id") == selection["holding_id"]]
    assets = [row for row in snapshot["assets"] if row.get("asset_id") == selection["asset_id"]]
    if len(holdings) != 1 or len(assets) != 1:
        raise ValueError("Holding or asset is not unique in snapshot")
    holding, asset = holdings[0], assets[0]
    editions = [row for row in snapshot["preview"]["editions"] if row.get("edition_id") == holding.get("edition_id")]
    if len(editions) != 1 or asset.get("holding_id") != holding["holding_id"]:
        raise ValueError("Asset does not identify one edition and holding")
    url = asset.get("evidence_url")
    rights_url = selection["rights_basis_url"]
    if (asset.get("access_status") != "FULL_TEXT_AVAILABLE" or asset.get("download_permission") != "ALLOWED"
            or not isinstance(url, str) or urlparse(url).scheme != "https"
            or rights_url != holding.get("record_url") or urlparse(rights_url).scheme != "https"):
        raise ValueError("Asset access, rights or provenance is not supported")
    path = Path(selection["local_path"])
    if not path.is_file() or path.suffix.lower() not in (".txt", ".pdf", ".epub"):
        raise ValueError("Selected local TXT, PDF or EPUB required")
    raw = path.read_bytes()
    if len(raw) > (30_000_000 if path.suffix.lower() in (".pdf", ".epub") else 10_000_000):
        raise ValueError("Selected asset exceeds size limit")
    _extract(raw, path.suffix.lower())
    title = editions[0].get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Edition title is required for approval draft")
    draft = {"source_id": holding["source_id"], "source_record_id": holding["source_record_id"],
             "edition_id": holding["edition_id"], "holding_id": holding["holding_id"],
             "asset_id": asset["asset_id"], "title": title, "url": url,
             "local_path": str(path.resolve()), "expected_sha256": _sha(raw),
             "approval_id": "pending-specific-approval", "approved": False,
             "download_permission": "ALLOWED", "rights_basis_url": rights_url,
             "catalog_snapshot_path": str(snapshot_path.resolve()), "catalog_snapshot_sha256": digest,
             "expires_at": None}
    return {"type": "BibliographicAcquisitionDraft", "status": "pending_specific_approval", "approval_draft": draft,
            "network_used": False, "claim_eligible": False}


def acquire_text(approval: dict, database: Path, run_dir: Path, *, apply: bool = False) -> dict:
    """Acquire one approved local TXT asset, without network, OCR or claims."""
    return _acquire_asset(approval, database, run_dir, suffix=".txt", apply=apply)


def acquire_pdf(approval: dict, database: Path, run_dir: Path, *, apply: bool = False) -> dict:
    """Acquire one approved PDF with an existing text layer, without OCR or claims."""
    return _acquire_asset(approval, database, run_dir, suffix=".pdf", apply=apply)


def acquire_epub(approval: dict, database: Path, run_dir: Path, *, apply: bool = False) -> dict:
    """Acquire one approved EPUB with ordered XHTML spine text, without OCR or claims."""
    return _acquire_asset(approval, database, run_dir, suffix=".epub", apply=apply)


def _acquire_asset(approval: dict, database: Path, run_dir: Path, *, suffix: str, apply: bool) -> dict:
    required = ("source_id", "source_record_id", "edition_id", "holding_id", "asset_id",
                "title", "url", "local_path", "expected_sha256", "approval_id",
                "catalog_snapshot_path", "catalog_snapshot_sha256")
    if any(not isinstance(approval.get(k), str) or not approval[k].strip() for k in required):
        raise ValueError("Incomplete selected asset/approval binding")
    if (approval.get("approved") is not True or approval.get("download_permission") != "ALLOWED"
            or approval.get("approval_id") == "pending-specific-approval"):
        raise ValueError("Explicit acquisition approval and rights are required")
    if not isinstance(approval.get("expires_at"), str):
        raise ValueError("Dated acquisition approval is required")
    expires = datetime.fromisoformat(approval["expires_at"].replace("Z", "+00:00"))
    if expires.tzinfo is None or expires <= datetime.now(UTC):
        raise ValueError("Acquisition approval expired")
    if not database.is_file():
        raise ValueError("Existing operational catalog required")
    snapshot = json.loads(Path(approval["catalog_snapshot_path"]).read_text(encoding="utf-8"))
    snapshot_body = {"preview": snapshot.get("preview"), "assets": snapshot.get("assets")}
    computed_snapshot = _sha(json.dumps(snapshot_body, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    if snapshot.get("snapshot_sha256") != computed_snapshot or approval["catalog_snapshot_sha256"] != computed_snapshot:
        raise ValueError("Discovery catalog snapshot binding mismatch")
    holding = next((h for h in snapshot["preview"]["holdings"] if h["holding_id"] == approval["holding_id"]), None)
    asset = next((a for a in snapshot["assets"] if a["asset_id"] == approval["asset_id"]), None)
    if not holding or not asset or holding["edition_id"] != approval["edition_id"] or holding["source_id"] != approval["source_id"] or holding["source_record_id"] != approval["source_record_id"] or asset.get("holding_id") != approval["holding_id"]:
        raise ValueError("Approved asset is not bound to its bibliographic holding")
    if asset.get("download_permission") != "ALLOWED" or asset.get("evidence_url") != approval["url"] or asset.get("access_status") != "FULL_TEXT_AVAILABLE":
        raise ValueError("Catalog asset lacks matching access/rights evidence")
    source_path = Path(approval["local_path"])
    if not source_path.is_file() or source_path.suffix.lower() != suffix:
        raise ValueError(f"Selected {suffix} asset required")
    raw = source_path.read_bytes()
    if len(raw) > (30_000_000 if suffix in (".pdf", ".epub") else 10_000_000) or _sha(raw) != approval["expected_sha256"]:
        raise ValueError("Original asset hash/size mismatch")
    text, page_starts, section_hrefs = _extract(raw, suffix)
    if not text.strip():
        raise ValueError("Empty text asset")
    empty_units = _empty_text_pages(text, page_starts) if suffix in (".pdf", ".epub") else []
    coverage_status = "partial" if empty_units else "complete"
    digest = _sha(raw)
    binding_digest = _sha(json.dumps([approval["source_id"], approval["source_record_id"],
                                     approval["edition_id"], approval["holding_id"], approval["asset_id"], digest]).encode())
    document_id = f"bibliography:{approval['source_id']}:{binding_digest[:20]}"
    run_id = "bibliographic-acquisition:" + binding_digest[:20]
    original = run_dir / "original" / (digest + suffix)
    receipt_path = run_dir / "acquisition-receipt.json"
    index_path = run_dir / "text-index.json"
    document = SourceDocument(document_id=document_id, source_id=approval["source_id"],
                              title=approval["title"], url=approval["url"],
                              access_date=datetime.now(UTC).date().isoformat(),
                              media_type={".pdf": "application/pdf", ".epub": "application/epub+zip", ".txt": "text/plain"}[suffix],
                              local_path=str(original.resolve()), content_hash=digest, raw_text="",
                              metadata={"access_mode": "approved_bibliographic_acquisition",
                                        "source_record_id": approval["source_record_id"],
                                        "edition_id": approval["edition_id"], "holding_id": approval["holding_id"],
                                        "asset_id": approval["asset_id"], "approval_id": approval["approval_id"],
                                        "review_status": "unreviewed", "claim_eligible": "false"})
    receipt = {"type": "BibliographicAcquisitionReceipt", "source_document_id": document_id,
               "source_id": document.source_id, "source_record_id": approval["source_record_id"],
               "edition_id": approval["edition_id"], "holding_id": approval["holding_id"],
               "asset_id": approval["asset_id"], "approval_id": approval["approval_id"],
               "original_path": str(original.resolve()), "original_sha256": digest,
               "text_sha256": _sha(text.encode("utf-8")), "byte_count": len(raw),
               "media_type": document.media_type, "page_count": len(page_starts) if suffix != ".epub" else None,
               "section_count": len(section_hrefs) if suffix == ".epub" else None,
               "text_coverage_status": coverage_status,
               "empty_text_pages": empty_units if suffix == ".pdf" else [],
               "empty_text_sections": empty_units if suffix == ".epub" else [],
               "database_path": str(database.resolve()), "review_status": "unreviewed",
               "catalog_snapshot_sha256": computed_snapshot,
               "claim_eligible": False, "indexed": False}
    index = {"source_document_id": document_id, "original_sha256": digest,
             "text_sha256": receipt["text_sha256"], "text": text,
             "locator_type": {".pdf": "pdf_page_character_offset", ".epub": "epub_spine_character_offset",
                              ".txt": "character_offset"}[suffix],
             "page_starts": page_starts, "text_coverage_status": coverage_status,
             "empty_text_pages": empty_units if suffix == ".pdf" else [],
             "empty_text_sections": empty_units if suffix == ".epub" else [],
             "section_hrefs": section_hrefs}
    if not apply:
        return {"status": "preview", "receipt": receipt}
    if original.exists() and original.read_bytes() != raw:
        raise ValueError("Original path collision")
    if receipt_path.exists():
        saved = json.loads(receipt_path.read_text(encoding="utf-8"))
        saved_fields = {k: v for k, v in saved.items() if k != "indexed"}
        optional_new = {"text_coverage_status", "empty_text_pages", "empty_text_sections", "section_count"}
        expected_fields = {k: v for k, v in receipt.items()
                           if k != "indexed" and (k not in optional_new or k in saved_fields)}
        if saved_fields != expected_fields:
            raise ValueError("Acquisition receipt differs")
    run_dir.mkdir(parents=True, exist_ok=True)
    original.parent.mkdir(parents=True, exist_ok=True)
    if not original.exists():
        shutil.copyfile(source_path, original)
    if _sha(original.read_bytes()) != digest:
        raise ValueError("Copied original differs")
    run = SearchRun(run_id=run_id, timestamp=datetime.now(UTC).isoformat(), input_file=str(source_path),
                    source_ids=[document.source_id], parameters={"operation": "bibliographic-acquisition"},
                    metadata={"approval_id": approval["approval_id"]})
    with closing(sqlite3.connect(database)) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT payload_json FROM source_documents WHERE document_id=?", (document_id,)).fetchone()
        if row and json.loads(row[0]) != asdict(document):
            raise ValueError("Existing SourceDocument collision")
        if not row:
            existing_run = db.execute("SELECT 1 FROM search_runs WHERE run_id=?", (run_id,)).fetchone()
            if existing_run:
                raise ValueError("Run ID collision")
            def encode(value: object) -> str:
                return json.dumps(value, ensure_ascii=False, sort_keys=True)
            db.execute("INSERT INTO search_runs (run_id,timestamp,input_file,source_ids_json,parameters_json,metadata_json,payload_json) VALUES (?,?,?,?,?,?,?)",
                       (run.run_id, run.timestamp, run.input_file, encode(run.source_ids), encode(run.parameters),
                        encode(run.metadata), encode(asdict(run))))
            db.execute("INSERT INTO source_documents (document_id,run_id,source_id,title,url,access_date,local_path,content_hash,payload_json) VALUES (?,?,?,?,?,?,?,?,?)",
                       (document.document_id, run_id, document.source_id, document.title, document.url,
                        document.access_date, document.local_path, document.content_hash, encode(asdict(document))))
        db.commit()
    index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    receipt["indexed"] = True
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": "already_registered" if row else "registered", "receipt": receipt}


def _verified_content(receipt_path: Path, database: Path) -> tuple[dict, dict, str, list[int], list[str], str]:
    """Load only text whose receipt, original, index and catalog still agree."""
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("indexed") is not True or receipt.get("database_path") != str(database.resolve()):
        raise ValueError("Receipt is not indexed in this catalog")
    index = json.loads((receipt_path.parent / "text-index.json").read_text(encoding="utf-8"))
    original = Path(receipt["original_path"])
    raw = original.read_bytes()
    if _sha(raw) != receipt["original_sha256"] or index["original_sha256"] != receipt["original_sha256"]:
        raise ValueError("Original binding mismatch")
    media = receipt.get("media_type", "text/plain")
    suffix = {"application/pdf": ".pdf", "application/epub+zip": ".epub", "text/plain": ".txt"}.get(media)
    if suffix is None:
        raise ValueError("Unsupported receipt media type")
    if original.suffix.lower() != suffix:
        raise ValueError("Receipt media type differs from original")
    text, page_starts, section_hrefs = _extract(raw, suffix)
    if text != index["text"] or _sha(text.encode("utf-8")) != receipt["text_sha256"]:
        raise ValueError("Indexed text differs from original")
    if index.get("page_starts", page_starts) != page_starts:
        raise ValueError("Indexed PDF page offsets differ from original")
    expected_page_count = len(page_starts) if suffix != ".epub" else None
    if receipt.get("page_count", expected_page_count) != expected_page_count:
        raise ValueError("Receipt page count differs from original")
    if receipt.get("section_count", len(section_hrefs) if suffix == ".epub" else None) != (len(section_hrefs) if suffix == ".epub" else None):
        raise ValueError("Receipt section count differs from original")
    if index.get("section_hrefs", section_hrefs) != section_hrefs:
        raise ValueError("Indexed EPUB spine differs from original")
    empty_units = _empty_text_pages(text, page_starts) if suffix in (".pdf", ".epub") else []
    empty_pages = empty_units if suffix == ".pdf" else []
    empty_sections = empty_units if suffix == ".epub" else []
    coverage_status = "partial" if empty_units else "complete"
    if (receipt.get("empty_text_pages", empty_pages) != empty_pages
            or index.get("empty_text_pages", empty_pages) != empty_pages
            or receipt.get("empty_text_sections", empty_sections) != empty_sections
            or index.get("empty_text_sections", empty_sections) != empty_sections
            or receipt.get("text_coverage_status", coverage_status) != coverage_status
            or index.get("text_coverage_status", coverage_status) != coverage_status):
        raise ValueError("Text coverage differs from original")
    with closing(sqlite3.connect(database)) as db:
        row = db.execute("SELECT payload_json FROM source_documents WHERE document_id=?", (receipt["source_document_id"],)).fetchone()
    if not row:
        raise ValueError("SourceDocument missing from catalog")
    document = json.loads(row[0])
    if (document["content_hash"] != receipt["original_sha256"] or document["local_path"] != str(original)
            or document["media_type"] != receipt.get("media_type", "text/plain")):
        raise ValueError("Catalog binding mismatch")
    for key in ("source_record_id", "edition_id", "holding_id", "asset_id", "approval_id"):
        if document["metadata"].get(key) != receipt.get(key):
            raise ValueError("Receipt/catalog provenance mismatch")
    return receipt, document, text, page_starts, section_hrefs, suffix


def _find_hits(text: str, page_starts: list[int], section_hrefs: list[str], suffix: str,
               query: str, limit: int, *, whole_word: bool = False) -> tuple[list[dict], bool]:
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 200:
        raise ValueError("Query must contain 1-200 nonblank characters")
    if not 1 <= limit <= 50:
        raise ValueError("Hit limit must be 1-50")
    hits = []
    truncated = False
    pattern = re.escape(query)
    if whole_word:
        pattern = rf"(?<!\w){pattern}(?!\w)"
    for match in re.finditer(pattern, text, flags=re.IGNORECASE):
        if len(hits) == limit:
            truncated = True
            break
        locator = {"type": "character_offset", "start": match.start(), "end": match.end()}
        if suffix == ".pdf":
            page = bisect_right(page_starts, match.start())
            locator.update({"type": "pdf_page_character_offset", "page": page,
                            "page_start": match.start() - page_starts[page - 1]})
        elif suffix == ".epub":
            section = bisect_right(page_starts, match.start())
            locator.update({"type": "epub_spine_character_offset", "section": section,
                            "section_href": section_hrefs[section - 1],
                            "section_start": match.start() - page_starts[section - 1]})
        hits.append({"locator": locator,
                     "passage": text[max(0, match.start() - 80):min(len(text), match.end() + 80)]})
    return hits, truncated


def retrieve_text(receipt_path: Path, database: Path, query: str) -> dict:
    """Backward compatible first match lookup."""
    receipt, _document, text, page_starts, section_hrefs, suffix = _verified_content(receipt_path, database)
    hits, _truncated = _find_hits(text, page_starts, section_hrefs, suffix, query, 1)
    return {"source_document_id": receipt["source_document_id"], "match": bool(hits),
            "locator": hits[0]["locator"] if hits else None,
            "passage": hits[0]["passage"] if hits else "",
            "original_sha256": receipt["original_sha256"], "review_status": "unreviewed",
            "text_coverage_status": receipt.get("text_coverage_status", "unknown"),
            "claim_eligible": False}


def retrieve_matches(receipt_path: Path, database: Path, query: str, *, limit: int = 20,
                     whole_word: bool = False) -> dict:
    """All bounded matches in one verified acquired document."""
    receipt, document, text, page_starts, section_hrefs, suffix = _verified_content(receipt_path, database)
    hits, truncated = _find_hits(text, page_starts, section_hrefs, suffix, query, limit, whole_word=whole_word)
    return {"type": "BibliographicDocumentMatches", "source_document_id": receipt["source_document_id"],
            "source_id": document["source_id"], "title": document["title"], "url": document["url"],
            "original_sha256": receipt["original_sha256"], "hits": hits, "hit_count": len(hits),
            "text_coverage_status": receipt.get("text_coverage_status", "unknown"),
            "truncated": truncated, "match_mode": "whole_word" if whole_word else "substring",
            "review_status": "unreviewed", "claim_eligible": False}


def search_corpus(manifest: dict, database: Path, query: str, *, limit: int = 20,
                  whole_word: bool = False) -> dict:
    """Search an explicit bounded receipt list; fail if any document binding fails."""
    if not isinstance(manifest, dict):
        raise ValueError("Corpus manifest must be an object")
    receipt_paths = manifest.get("receipt_paths")
    if (not isinstance(receipt_paths, list) or not 1 <= len(receipt_paths) <= 20
            or any(not isinstance(path, str) or not path.strip() for path in receipt_paths)):
        raise ValueError("Manifest needs 1-20 explicit receipt paths")
    if len({str(Path(path).resolve()) for path in receipt_paths}) != len(receipt_paths):
        raise ValueError("Duplicate receipt path")
    if not 1 <= limit <= 50:
        raise ValueError("Hit limit must be 1-50")
    documents = []
    seen_documents = set()
    total = 0
    truncated = False
    for path in receipt_paths:
        result = retrieve_matches(Path(path), database, query, limit=limit, whole_word=whole_word)
        document_id = result["source_document_id"]
        if document_id in seen_documents:
            raise ValueError("Duplicate SourceDocument in corpus")
        seen_documents.add(document_id)
        remaining = max(0, limit - total)
        selected = result["hits"][:remaining]
        truncated = truncated or result["truncated"] or len(result["hits"]) > remaining
        total += len(selected)
        documents.append({**result, "hits": selected, "hit_count": len(selected)})
    return {"type": "BibliographicCorpusMatches", "query": query,
            "match_mode": "whole_word" if whole_word else "substring", "document_count": len(documents),
            "hit_count": total, "truncated": truncated, "documents": documents,
            "network_used": False, "review_status": "unreviewed", "claim_eligible": False}


def read_pdf_pages(receipt_path: Path, database: Path, start: int, end: int) -> dict:
    """Read a small page range from a verified acquired PDF, without OCR."""
    receipt, document, text, starts, _hrefs, suffix = _verified_content(receipt_path, database)
    if suffix != ".pdf" or not 1 <= start <= end <= len(starts) or end - start >= 5:
        raise ValueError("Select 1-5 existing PDF pages")
    pages = []
    for page in range(start, end + 1):
        content = text[starts[page - 1]:(starts[page] - 1 if page < len(starts) else len(text))]
        if len(content) > 20_000:
            raise ValueError("Selected PDF page exceeds reading limit")
        pages.append({"page": page, "text": content, "text_sha256": _sha(content.encode("utf-8")),
                      "has_text": bool(content.strip())})
    return {"type": "BibliographicPdfPages", "source_document_id": receipt["source_document_id"],
            "source_id": document["source_id"], "title": document["title"], "url": document["url"],
            "original_sha256": receipt["original_sha256"], "page_count": len(starts), "pages": pages,
            "text_coverage_status": receipt.get("text_coverage_status", "unknown"),
            "review_status": "unreviewed", "claim_eligible": False}


def citation_packet(selection: dict, database: Path) -> dict:
    """Revalidate exact user-selected passages; never construct an EvidenceClaim."""
    if not isinstance(selection, dict) or not isinstance(selection.get("items"), list) or not 1 <= len(selection["items"]) <= 20:
        raise ValueError("Citation packet needs 1-20 selected passages")
    entries = []
    seen = set()
    for item in selection["items"]:
        if not isinstance(item, dict):
            raise ValueError("Selected passage must be an object")
        path = item.get("receipt_path")
        start, end = item.get("start"), item.get("end")
        expected = item.get("expected_quote")
        if (not isinstance(path, str) or not path.strip() or type(start) is not int or type(end) is not int
                or not isinstance(expected, str) or not expected):
            raise ValueError("Passage needs receipt, offsets and expected quote")
        key = (str(Path(path).resolve()), start, end)
        if key in seen:
            raise ValueError("Duplicate selected passage")
        seen.add(key)
        receipt, document, text, starts, hrefs, suffix = _verified_content(Path(path), database)
        if (not 0 <= start < end <= len(text) or end - start > 500 or "\f" in expected
                or text[start:end] != expected):
            raise ValueError("Selected quote differs from verified document")
        first_unit = bisect_right(starts, start)
        last_unit = bisect_right(starts, end - 1)
        if first_unit != last_unit:
            raise ValueError("Selected passage crosses page or EPUB section")
        locator = {"type": "character_offset", "start": start, "end": end}
        if suffix == ".pdf":
            locator.update({"type": "pdf_page_character_offset", "page": first_unit,
                            "page_start": start - starts[first_unit - 1]})
        elif suffix == ".epub":
            locator.update({"type": "epub_spine_character_offset", "section": first_unit,
                            "section_href": hrefs[first_unit - 1], "section_start": start - starts[first_unit - 1]})
        entries.append({"source_document_id": receipt["source_document_id"], "source_id": document["source_id"],
                        "title": document["title"], "url": document["url"],
                        "original_sha256": receipt["original_sha256"], "locator": locator,
                        "quote": expected, "method": "exact_offsets_from_acquired_text",
                        "confidence": "unassessed", "review_status": "unreviewed", "claim_eligible": False})
    digest = _sha(json.dumps(entries, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    return {"type": "BibliographicCitationPacket", "packet_sha256": digest,
            "passage_count": len(entries), "passages": entries,
            "network_used": False, "review_status": "unreviewed", "claim_eligible": False}
