"""Offline bibliographic audit of one already downloaded institutional PDF."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from .bibliographic_acquisition import _extract, acquisition_draft, pdf_coverage


def _words(value: str) -> str:
    return " ".join(re.findall(r"\w+", value.casefold()))


def audit_publication(draft: dict) -> dict:
    """Corroborate identity and expose completeness gaps; never register a document."""
    if not isinstance(draft, dict) or draft.get("source_id") != "istoreco_cne":
        raise ValueError("One Istoreco acquisition draft is required")
    selection = {"catalog_snapshot_path": draft["catalog_snapshot_path"],
                 "holding_id": draft["holding_id"], "asset_id": draft["asset_id"],
                 "local_path": draft["local_path"], "rights_basis_url": draft["rights_basis_url"]}
    rebuilt = acquisition_draft(selection)["approval_draft"]
    binding = ("source_id", "source_record_id", "edition_id", "holding_id", "asset_id", "title", "url",
               "local_path", "expected_sha256", "catalog_snapshot_sha256", "rights_basis_url")
    if any(draft.get(field) != rebuilt[field] for field in binding) or draft.get("approved") is True:
        raise ValueError("Draft does not match selected snapshot, asset or file")
    path = Path(rebuilt["local_path"])
    if path.suffix.lower() != ".pdf":
        raise ValueError("One selected PDF is required")
    coverage = pdf_coverage({"local_path": str(path), "expected_sha256": rebuilt["expected_sha256"]})
    raw = path.read_bytes()
    text, _starts, _ = _extract(raw, ".pdf", require_text=False)
    pages = text.split("\f")
    opening = " ".join(pages[:3])
    title_match = _words(rebuilt["title"]) in _words(opening)
    extract_marker = bool(re.search(r"\b(?:estratto|excerpt)\b", opening, re.IGNORECASE))
    selected_pages = list(dict.fromkeys([1, 2, 3, len(pages) - 1, len(pages)]))
    page_excerpts = [{"page": number, "text_sha256": hashlib.sha256(pages[number - 1].encode()).hexdigest(),
                      "text_excerpt": pages[number - 1][:1400],
                      "text_tail": pages[number - 1][-700:] if len(pages[number - 1]) > 1400 else "",
                      "excerpt_truncated": len(pages[number - 1]) > 1400}
                     for number in selected_pages if 1 <= number <= len(pages)]
    snapshot = json.loads(Path(rebuilt["catalog_snapshot_path"]).read_text(encoding="utf-8"))
    edition = next(row for row in snapshot["preview"]["editions"]
                   if row["edition_id"] == rebuilt["edition_id"])
    holding = next(row for row in snapshot["preview"]["holdings"]
                   if row["holding_id"] == rebuilt["holding_id"])
    authors = edition.get("authors", [])
    author_presence = [{"author": author, "found_in_opening_pages": _words(author) in _words(opening)}
                       for author in authors if isinstance(author, str)]
    return {"type": "BibliographicPublicationAudit", "source_id": rebuilt["source_id"],
            "source_record_id": rebuilt["source_record_id"], "edition_id": rebuilt["edition_id"],
            "holding_id": rebuilt["holding_id"], "asset_id": rebuilt["asset_id"],
            "title": rebuilt["title"], "record_url": holding["record_url"],
            "asset_url": rebuilt["url"], "rights_basis_url": rebuilt["rights_basis_url"],
            "catalog_snapshot_sha256": rebuilt["catalog_snapshot_sha256"],
            "local_path": str(path), "original_sha256": rebuilt["expected_sha256"],
            "page_count": coverage["page_count"], "text_page_count": coverage["text_page_count"],
            "text_coverage_status": coverage["coverage_status"],
            "edition_document_type_candidate": edition.get("document_type"),
            "authors_recorded": authors, "author_presence": author_presence,
            "author_list_completeness": "unverified",
            "opening_title_match": title_match,
            "identity_status": "title_corroborated" if title_match else "unresolved",
            "scope_status": "possible_extract" if extract_marker else "undetermined",
            "qualified_complete_monograph_count": 0, "full_text_verified": False,
            "missing_evidence": ["Institutional statement of publication extent and full editorial credits",
                                 "Independent comparison of PDF extent with the published edition",
                                 "Specific acquisition approval before SourceDocument registration"],
            "page_excerpts": page_excerpts, "method": "snapshot_binding_sha256_and_pdf_text_preview",
            "confidence": "unknown", "review_status": "unreviewed", "source_document_id": None,
            "claim_eligible": False, "network_used": False,
            "generated_at": datetime.now(UTC).isoformat()}


def read_publication_pages(draft: dict, page_numbers: list[int]) -> dict:
    """Read at most five selected pages from the same bound, unregistered PDF."""
    audit = audit_publication(draft)
    if (not isinstance(page_numbers, list) or not 1 <= len(page_numbers) <= 5
            or len(page_numbers) != len(set(page_numbers))
            or any(not isinstance(number, int) or isinstance(number, bool)
                   or not 1 <= number <= audit["page_count"] for number in page_numbers)):
        raise ValueError("Select one to five distinct PDF pages")
    text, _starts, _ = _extract(Path(audit["local_path"]).read_bytes(), ".pdf", require_text=False)
    pages = text.split("\f")
    selected = [{"page": number, "text_sha256": hashlib.sha256(pages[number - 1].encode()).hexdigest(),
                 "text": pages[number - 1][:4000], "truncated": len(pages[number - 1]) > 4000}
                for number in page_numbers]
    return {"type": "BibliographicPublicationPages", "source_id": audit["source_id"],
            "edition_id": audit["edition_id"], "holding_id": audit["holding_id"],
            "original_sha256": audit["original_sha256"], "catalog_snapshot_sha256": audit["catalog_snapshot_sha256"],
            "pages": selected, "source_document_id": None, "review_status": "unreviewed",
            "claim_eligible": False, "network_used": False}


def publication_dossier(draft: dict, *, index_pages: list[int], credits_page: int) -> dict:
    """Internal editorial concordance; independent published extent remains unknown."""
    audit = audit_publication(draft)
    if (not isinstance(index_pages, list) or not 1 <= len(index_pages) <= 6
            or len(index_pages) != len(set(index_pages))
            or any(not isinstance(number, int) or isinstance(number, bool)
                   or not 1 <= number <= audit["page_count"] for number in index_pages)
            or not isinstance(credits_page, int) or isinstance(credits_page, bool)
            or not 1 <= credits_page <= audit["page_count"]):
        raise ValueError("Invalid bounded editorial page selection")
    text, _starts, _ = _extract(Path(audit["local_path"]).read_bytes(), ".pdf", require_text=False)
    pages = text.split("\f")
    index_text = "\n".join(pages[number - 1] for number in index_pages)
    references = [int(value) for value in re.findall(r"\bp\s*\.\s*(\d{1,3})\b", index_text, re.IGNORECASE)]
    credits_text = pages[credits_page - 1]
    credits_match = re.search(r"\bAutori\s*:\s*(.*?)(?:\bProgetto e coordinamento\b|\bProgetto di ricerca\b|\bIndice\b)",
                              credits_text, re.IGNORECASE | re.DOTALL)
    file_authors = ([" ".join(part.split()).rstrip(" .;") for part in credits_match.group(1).split(",") if part.strip()]
                    if credits_match else [])
    recorded = [author for author in audit["authors_recorded"] if isinstance(author, str)]
    recorded_normalized = {_words(author) for author in recorded}
    file_normalized = {_words(author) for author in file_authors}
    last_page = pages[-1]
    printed = re.match(r"\s*(\d{1,3})\b", last_page)
    last_printed = int(printed.group(1)) if printed else None
    backmatter = bool(re.search(r"\b(?:abbreviazioni|bibliografia|indice)\b", last_page, re.IGNORECASE))
    max_index = max(references, default=None)
    internally_consistent = (last_printed is not None and max_index is not None
                             and last_printed >= max_index and last_printed <= len(pages) and backmatter)
    core = {"type": "BibliographicPublicationDossier", "source_id": audit["source_id"],
            "source_record_id": audit["source_record_id"], "edition_id": audit["edition_id"],
            "holding_id": audit["holding_id"], "asset_id": audit["asset_id"],
            "record_url": audit["record_url"], "asset_url": audit["asset_url"],
            "rights_basis_url": audit["rights_basis_url"],
            "original_sha256": audit["original_sha256"],
            "catalog_snapshot_sha256": audit["catalog_snapshot_sha256"],
            "page_count": audit["page_count"], "text_page_count": audit["text_page_count"],
            "index_pages": index_pages, "index_page_reference_count": len(references),
            "max_index_page_reference": max_index,
            "index_page_text_sha256": [{"page": number,
                                        "text_sha256": hashlib.sha256(pages[number - 1].encode()).hexdigest()}
                                       for number in index_pages],
            "credits_page": credits_page, "credits_page_text_sha256": hashlib.sha256(credits_text.encode()).hexdigest(),
            "credits_parse_status": "candidate_list_found" if credits_match else "unresolved",
            "file_author_candidates": file_authors, "record_authors": recorded,
            "record_authors_missing_in_file": [author for author in recorded if _words(author) not in file_normalized]
                                               if credits_match else [],
            "file_authors_unlisted_in_record": [author for author in file_authors
                                                if _words(author) not in recorded_normalized],
            "last_pdf_page_printed_number": last_printed,
            "last_page_text_sha256": hashlib.sha256(last_page.encode()).hexdigest(),
            "frontmatter_page_offset_candidate": len(pages) - last_printed if last_printed is not None else None,
            "backmatter_marker_on_last_page": backmatter,
            "internal_extent_status": "consistent_candidate" if internally_consistent else "unresolved",
            "independent_extent_status": "missing", "publication_scope_status": audit["scope_status"],
            "qualified_complete_monograph_count": 0, "full_text_verified": False,
            "missing_evidence": ["Independent institutional or editorial page extent",
                                 "Human reconciliation of complete editorial credits",
                                 "Specific asset acquisition approval before SourceDocument registration"],
            "handoff": {"cohort": "territorial_istoreco_separate_from_t100",
                        "requested_review": "Compare PDF extent and credits with an independent institutional edition statement",
                        "acquisition_approval_status": "pending_specific_approval",
                        "ready_for_source_document_registration": False},
            "method": "hash_bound_pdf_index_credits_and_page_concordance",
            "source_document_id": None, "review_status": "unreviewed", "confidence": "unknown",
            "claim_eligible": False, "network_used": False}
    core["dossier_sha256"] = hashlib.sha256(json.dumps(core, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return core
