"""Explicit routing between indexed TXT, metadata catalog and approved live search."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

from .bibliographic_acquisition import retrieve_text, search_corpus
from .bibliographic_campaign import run_campaign
from .bibliographic_discovery import catalog_query


def route_research(request: dict, *, live_runner: Callable = run_campaign) -> dict:
    mode = request.get("mode")
    query = request.get("query")
    if mode not in {"internal", "external_catalog", "external_live", "hybrid"} or not isinstance(query, str) or not query.strip():
        raise ValueError("Explicit mode and nonempty query required")
    results, warnings = [], []
    corpus_reference = None
    catalog_references = []
    if mode in {"internal", "hybrid"}:
        if "corpus_manifest" in request or "corpus_manifest_path" in request:
            if request.get("internal"):
                raise ValueError("Select either corpus_manifest or internal receipts")
            if "corpus_manifest" in request and "corpus_manifest_path" in request:
                raise ValueError("Select one corpus manifest input")
            if "corpus_manifest_path" in request:
                manifest_path = Path(request["corpus_manifest_path"]).resolve()
                raw = manifest_path.read_bytes()
                corpus = json.loads(raw)
                corpus_reference = {"path": str(manifest_path), "sha256": hashlib.sha256(raw).hexdigest()}
            else:
                corpus = request["corpus_manifest"]
            database = request.get("database_path")
            if not isinstance(database, str) or not database.strip():
                raise ValueError("Corpus routing requires database_path")
            matches = search_corpus(corpus, Path(database), query,
                                    limit=request.get("limit", 20),
                                    whole_word=request.get("whole_word", False))
            for document in matches["documents"]:
                for hit in document["hits"]:
                    results.append({"kind": "indexed_document_passage",
                                    "source_document_id": document["source_document_id"],
                                    "passage": hit["passage"], "locator": hit["locator"],
                                    "original_sha256": document["original_sha256"],
                                    "review_status": "unreviewed"})
            if matches["truncated"]:
                warnings.append("internal_results_truncated")
        for item in request.get("internal", []):
            hit = retrieve_text(Path(item["receipt_path"]), Path(item["database_path"]), query)
            if hit["match"]:
                results.append({"kind": "indexed_document_passage", "source_document_id": hit["source_document_id"],
                                "passage": hit["passage"], "locator": hit["locator"],
                                "original_sha256": hit["original_sha256"], "review_status": "unreviewed"})
    if mode in {"external_catalog", "hybrid"}:
        if "catalog_paths" in request and "catalog_path" in request:
            raise ValueError("Select catalog_path or catalog_paths")
        catalogs = request.get("catalog_paths")
        if "catalog_paths" in request:
            if (not isinstance(catalogs, list) or not catalogs
                    or any(not isinstance(path, str) or not path.strip() for path in catalogs)):
                raise ValueError("catalog_paths must contain explicit nonempty paths")
        else:
            catalog = request.get("catalog_path")
            catalogs = [catalog] if catalog else []
        paths = [Path(path).resolve(strict=True) for path in catalogs]
        if len(set(paths)) != len(paths):
            raise ValueError("Select each catalog path once")
        if paths:
            for path in paths:
                matches = catalog_query(path, query)
                catalog_references.append(matches["snapshot"])
                for match in matches["matches"]:
                    row = match["edition"]
                    results.append({"kind": "external_metadata", "edition_id": row["edition_id"],
                                    "source": "external_catalog", "title": row.get("title"),
                                    "matched_titles": match["matched_titles"], "holdings": match["holdings"],
                                    "metadata_conflicts": row.get("metadata_conflicts", []),
                                    "snapshot": matches["snapshot"], "review_status": "unreviewed",
                                    "claim_eligible": False, "acquired": False})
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
            **({"catalogs": catalog_references} if catalog_references else {}),
            **({"corpus_manifest": corpus_reference} if corpus_reference else {}),
            "live_executed": mode in {"external_live", "hybrid"} and bool(request.get("execute_live") and request.get("live_authorized")),
            "historical_claims_verified": 0}
