"""Offline bibliographic metadata preview. No SourceDocument or claim creation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _stable_id(kind: str, *parts: str) -> str:
    digest = hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode("utf-8")).hexdigest()[:20]
    return f"bibliographic:{kind}:{digest}"


def build_bibliographic_preview(payload: dict) -> dict:
    if payload.get("schema_version") != "1" or not isinstance(payload.get("records"), list):
        raise ValueError("Expected schema_version 1 and records list")
    editions: dict[str, dict] = {}
    holdings: list[dict] = []
    assertions: list[dict] = []
    seen = set()
    for record in payload["records"]:
        if not isinstance(record, dict):
            raise ValueError("Each record must be an object")
        source = record.get("source_id")
        source_record = record.get("source_record_id")
        title = record.get("title")
        institution = record.get("institution")
        locator = record.get("record_url")
        if not all(isinstance(x, str) and x.strip() for x in (source, source_record, title, institution, locator)):
            raise ValueError("source, record ID, title, institution and record URL are required")
        if (source, source_record) in seen:
            raise ValueError("Duplicate source record identity")
        seen.add((source, source_record))
        ids = record.get("identifiers", {})
        if not isinstance(ids, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in ids.items()):
            raise ValueError("identifiers must map namespaces to strings")
        # Merge only on a qualified edition identifier. Similar titles remain separate.
        qualified = [(k.upper(), v.strip()) for k, v in ids.items() if k.upper() in {"ISBN", "SBN"} and v.strip()]
        qualified.sort()
        edition_key = json.dumps(qualified, ensure_ascii=False) if qualified else f"{source}:{source_record}"
        edition_id = _stable_id("edition", edition_key)
        edition = editions.setdefault(edition_id, {"edition_id": edition_id, "work_id": record.get("work_key"),
                                                   "record_level": "work" if record.get("work_key") else "edition_candidate",
                                                   "identifiers": dict(qualified), "metadata_conflicts": [],
                                                   "claim_eligible": False, "review_status": "unreviewed"})
        for field in ("title", "subtitle", "authors", "publication_year", "publisher", "language", "document_type"):
            if field not in record or record[field] in (None, ""):
                continue
            value = record[field]
            assertion = {"field": field, "value": value, "source_id": source,
                         "source_record_id": source_record, "record_url": locator,
                         "method": "source_metadata", "confidence": "unknown", "review_status": "unreviewed"}
            assertions.append({"edition_id": edition_id, **assertion})
            if field not in edition:
                edition[field] = value
            elif edition[field] != value and field not in edition["metadata_conflicts"]:
                edition["metadata_conflicts"].append(field)
        holding_id = _stable_id("holding", source, source_record, institution)
        holdings.append({"holding_id": holding_id, "edition_id": edition_id,
                         "source_id": source, "source_record_id": source_record,
                         "institution": institution, "record_url": locator,
                         "asset_status": "ACCESS_UNVERIFIED", "claim_eligible": False,
                         "review_status": "unreviewed"})
    return {"schema_version": "1", "type": "BibliographicPreview", "network_used": False,
            "claim_eligible": False, "editions": sorted(editions.values(), key=lambda e: e["edition_id"]),
            "holdings": sorted(holdings, key=lambda h: h["holding_id"]),
            "metadata_assertions": sorted(assertions, key=lambda a: (a["edition_id"], a["field"], a["source_id"])),
            "counts": {"editions": len(editions), "holdings": len(holdings)}}


def preview_file(path: Path) -> dict:
    return build_bibliographic_preview(json.loads(path.read_text(encoding="utf-8")))
