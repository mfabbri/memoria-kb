"""Offline reconciliation of one institutional page observation and a PDF dossier."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from .bibliographic_publication_audit import _words, audit_publication


def _digest(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def institutional_evidence(manifest: dict) -> dict:
    """Validate a dated, single-attempt observation; do not refetch the page."""
    page_path = Path(manifest["page_evidence_path"])
    ledger_path = Path(manifest["access_ledger_path"])
    raw = page_path.read_bytes()
    page = json.loads(raw)
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    parsed = urlparse(page.get("page_url", ""))
    if (page.get("type") != "InstitutionalPageObservation" or page.get("source_id") != "istoreco_cne"
            or parsed.scheme != "https" or parsed.hostname not in {"istoreco.re.it", "www.istoreco.re.it"}
            or parsed.query or parsed.fragment or page.get("retrieval_method") != "web_cached_page"
            or page.get("attempt") != 1 or page.get("source_document_id") is not None
            or page.get("claim_eligible") is not False):
        raise ValueError("Invalid institutional page observation")
    try:
        observed = datetime.fromisoformat(page["observed_at"].replace("Z", "+00:00"))
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError("Invalid dated page observation") from exc
    if observed.tzinfo is None or not isinstance(page.get("article_title"), str):
        raise ValueError("Invalid dated page observation")
    assertions = page.get("assertions")
    if (not isinstance(assertions, list) or not 1 <= len(assertions) <= 5
            or len({row.get("field") for row in assertions if isinstance(row, dict)}) != len(assertions)):
        raise ValueError("Invalid bounded page assertions")
    for row in assertions:
        if (not isinstance(row, dict) or not isinstance(row.get("field"), str)
                or not isinstance(row.get("value"), str) or not isinstance(row.get("quote"), str)
                or not 1 <= len(row["quote"]) <= 200 or not isinstance(row.get("source_line"), int)
                or not 1 <= row["source_line"] <= 10000):
            raise ValueError("Invalid page assertion or locator")
    extent = page.get("page_extent_statement")
    if extent is not None:
        if (not isinstance(extent, dict) or not isinstance(extent.get("pages"), int)
                or not 1 <= extent["pages"] <= 2000 or not isinstance(extent.get("quote"), str)
                or str(extent["pages"]) not in extent["quote"]
                or not isinstance(extent.get("source_line"), int)):
            raise ValueError("Invalid attributed page extent")
    if (ledger.get("type") != "OnlineSourceAccessLedger" or ledger.get("source_id") != "istoreco_cne"
            or ledger.get("page_url") != page["page_url"]
            or ledger.get("page_evidence_sha256") != hashlib.sha256(raw).hexdigest()
            or ledger.get("further_attempts_authorized") is not False
            or not isinstance(ledger.get("attempts"), list) or len(ledger["attempts"]) != 1
            or ledger["attempts"][0].get("attempt") != 1
            or ledger["attempts"][0].get("result") != "cached_web_result_observed"
            or ledger["attempts"][0].get("download_started") is not False):
        raise ValueError("Institutional observation ledger mismatch")
    return {"type": "InstitutionalPageEvidence", "source_id": "istoreco_cne",
            "page_url": page["page_url"], "article_title": page["article_title"],
            "article_date": page.get("article_date"), "observed_at": page["observed_at"],
            "retrieval_method": "web_cached_page", "crawl_age_note": page.get("crawl_age_note"),
            "assertions": assertions, "page_extent_statement": extent,
            "editorial_credits_statement": page.get("editorial_credits_statement"),
            "page_evidence_sha256": hashlib.sha256(raw).hexdigest(),
            "access_ledger_sha256": hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
            "transcription_status": "reported_from_cached_result_unreviewed",
            "source_document_id": None, "review_status": "unreviewed", "claim_eligible": False,
            "network_used": False}


def publication_source_packet(manifest: dict) -> dict:
    """Bind page, prior asset snapshot, current PDF and dossier without promotion."""
    evidence = institutional_evidence(manifest)
    draft = json.loads(Path(manifest["draft_path"]).read_text(encoding="utf-8"))
    audit = audit_publication(draft)
    dossier = json.loads(Path(manifest["dossier_path"]).read_text(encoding="utf-8"))
    stated_digest = dossier.get("dossier_sha256")
    if not isinstance(stated_digest, str) or stated_digest != _digest({k: v for k, v in dossier.items()
                                                                       if k != "dossier_sha256"}):
        raise ValueError("Dossier digest mismatch")
    if (evidence["page_url"] != audit["rights_basis_url"]
            or dossier.get("edition_id") != audit["edition_id"]
            or dossier.get("holding_id") != audit["holding_id"]
            or dossier.get("asset_id") != audit["asset_id"]
            or dossier.get("original_sha256") != audit["original_sha256"]
            or dossier.get("catalog_snapshot_sha256") != audit["catalog_snapshot_sha256"]
            or dossier.get("independent_extent_status") != "missing"):
        raise ValueError("Page, draft and dossier binding mismatch")
    by_field = {row["field"]: row for row in evidence["assertions"]}
    title = by_field.get("publication_title")
    access = by_field.get("pdf_access")
    if not title or not access:
        raise ValueError("Institutional title and PDF access assertions required")
    if _words(title["value"]) not in _words(title["quote"]):
        raise ValueError("Institutional title not present in attributed quote")
    words = _words(access["quote"])
    access_stated = all(word in words.split() for word in ("consultabile", "scaricabile", "pdf"))
    extent = evidence["page_extent_statement"]
    if extent is None:
        extent_status = "not_stated_on_page"
    elif extent["pages"] == dossier["page_count"]:
        extent_status = "physical_page_count_matches_statement_candidate"
    else:
        extent_status = "physical_page_count_conflicts_with_statement"
    relation = "exact_title" if _words(title["value"]) == _words(audit["title"]) else "different_titles_unresolved"
    core = {"type": "InstitutionalPublicationDecisionPacket", "source_id": "istoreco_cne",
            "source_record_id": audit["source_record_id"], "edition_id": audit["edition_id"],
            "holding_id": audit["holding_id"], "asset_id": audit["asset_id"],
            "page_url": evidence["page_url"], "page_evidence_sha256": evidence["page_evidence_sha256"],
            "access_ledger_sha256": evidence["access_ledger_sha256"],
            "dossier_sha256": stated_digest, "original_sha256": audit["original_sha256"],
            "catalog_snapshot_sha256": audit["catalog_snapshot_sha256"],
            "pdf_url_from_prior_snapshot": audit["asset_url"],
            "pdf_link_current_page_verified": False,
            "institutional_title": title["value"], "pdf_title": audit["title"],
            "title_relation": relation, "title_review_required": relation != "exact_title",
            "institutional_pdf_access_statement": access,
            "pdf_access_stated_on_cached_page": access_stated,
            "institutional_credits_status": "not_stated_on_page" if evidence["editorial_credits_statement"] is None
                                            else "statement_supplied_unreviewed",
            "file_author_candidate_count": len(dossier["file_author_candidates"]),
            "record_author_count": len(dossier["record_authors"]),
            "extent_status": extent_status,
            "internal_extent_status": dossier["internal_extent_status"],
            "publication_scope_status": "undetermined", "qualified_complete_monograph_count": 0,
            "full_text_verified": False, "acquisition_approval_status": "pending_specific_approval",
            "handoff": ["Review title variant against institutional PDF and edition record",
                        "Find an independent statement of full publication extent and editorial credits",
                        "Obtain specific asset acquisition approval before SourceDocument registration"],
            "cohort": "territorial_istoreco_separate_from_t100", "source_document_id": None,
            "review_status": "unreviewed", "confidence": "unknown", "claim_eligible": False,
            "network_used": False}
    core["packet_sha256"] = _digest(core)
    return core
