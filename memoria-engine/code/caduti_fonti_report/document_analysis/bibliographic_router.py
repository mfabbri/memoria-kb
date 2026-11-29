"""Explicit routing between indexed TXT, metadata catalog and approved live search."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .bibliographic_acquisition import retrieve_text
from .bibliographic_campaign import run_campaign
from .bibliographic_discovery import catalog_query


def route_research(request: dict, *, live_runner: Callable = run_campaign) -> dict:
    mode = request.get("mode")
    query = request.get("query")
    if mode not in {"internal", "external_catalog", "external_live", "hybrid"} or not isinstance(query, str) or not query.strip():
        raise ValueError("Explicit mode and nonempty query required")
    results, warnings = [], []
    if mode in {"internal", "hybrid"}:
        for item in request.get("internal", []):
            hit = retrieve_text(Path(item["receipt_path"]), Path(item["database_path"]), query)
            if hit["match"]:
                results.append({"kind": "indexed_document_passage", "source_document_id": hit["source_document_id"],
                                "passage": hit["passage"], "locator": hit["locator"],
                                "original_sha256": hit["original_sha256"], "review_status": "unreviewed"})
    if mode in {"external_catalog", "hybrid"}:
        catalog = request.get("catalog_path")
        if catalog:
            matches = catalog_query(Path(catalog), query)
            results.extend({"kind": "external_metadata", "edition_id": row["edition_id"],
                            "source": "external_catalog", "title": row.get("title"),
                            "claim_eligible": False, "acquired": False}
                           for row in matches["editions"])
        else:
            warnings.append("catalog_unavailable")
    if mode in {"external_live", "hybrid"}:
        if not request.get("execute_live"):
            warnings.append("needs_authorization" if not request.get("live_authorized") else "live_not_requested")
        elif not request.get("live_authorized"):
            warnings.append("needs_authorization")
        else:
            config = request.get("campaign")
            run_dir = request.get("run_dir")
            if not isinstance(config, dict) or not run_dir or not config.get("authorized") or query not in config.get("queries", []):
                raise ValueError("Live campaign/query binding required")
            report = live_runner(config, Path(run_dir))
            for outcome in report["outcomes"]:
                if outcome["status"] != "completed":
                    warnings.append("live_source_partial_failure")
                for row in outcome.get("records", []):
                    results.append({"kind": "external_live_metadata", "source_id": row["source_id"],
                                    "source_record_id": row["source_record_id"], "title": row["title"],
                                    "claim_eligible": False, "acquired": False})
    if not results and mode in {"internal", "hybrid"} and not request.get("execute_live"):
        warnings.append("internal_insufficient_live_plan_available")
    return {"mode": mode, "query": query, "results": results, "warnings": sorted(set(warnings)),
            "live_executed": mode in {"external_live", "hybrid"} and bool(request.get("execute_live") and request.get("live_authorized")),
            "historical_claims_verified": 0}
