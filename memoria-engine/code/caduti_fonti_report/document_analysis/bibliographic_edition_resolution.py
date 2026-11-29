"""Conservative work-to-edition and edition-to-asset candidate resolution."""

from __future__ import annotations

from collections.abc import Callable


def resolve_editions(work: dict, fetch: Callable[[str], dict], *, limit: int = 10) -> dict:
    key = work.get("source_record_id", "")
    if work.get("source_id") != "open_library" or not key.startswith("/works/OL") or not key.endswith("W"):
        raise ValueError("Qualified Open Library work required")
    if not 1 <= limit <= 25:
        raise ValueError("Invalid edition limit")
    url = f"https://openlibrary.org{key}/editions.json?limit={limit}"
    payload = fetch(url)
    entries = payload.get("entries")
    if not isinstance(entries, list) or len(entries) > limit:
        raise ValueError("Invalid edition response")
    editions = []
    for item in entries:
        edition_key = item.get("key", "")
        if not edition_key.startswith("/books/OL") or not edition_key.endswith("M") or not item.get("title"):
            raise ValueError("Invalid edition identity")
        editions.append({"source_id": "open_library", "work_id": key, "edition_id": edition_key,
                         "title": item["title"], "isbn_candidates": item.get("isbn_13", []),
                         "record_url": "https://openlibrary.org" + edition_key,
                         "access_status": "ACCESS_UNVERIFIED", "claim_eligible": False})
    return {"work_id": key, "editions": editions, "total_reported": payload.get("size"),
            "truncated": len(entries) == limit, "claim_eligible": False}


def assess_edition_asset(edition: dict, *, probe: dict | None = None, rights: dict | None = None) -> dict:
    """Only an independent probe and rights statement can establish access."""
    if not edition.get("edition_id", "").startswith("/books/OL"):
        raise ValueError("Qualified edition required")
    reachable = bool(probe and probe.get("reachable_document") and probe.get("url"))
    allowed = bool(rights and rights.get("download_permission") == "ALLOWED"
                   and rights.get("asset_url") == (probe or {}).get("url"))
    return {"edition_id": edition["edition_id"],
            "access_status": "ACCESS_UNVERIFIED",
            "download_permission": "ALLOWED" if allowed else "UNKNOWN",
            "text_status": "UNKNOWN", "verification_status": "UNVERIFIED",
            "prefix_reachable_and_rights_declared": reachable and allowed,
            "evidence_url": (probe or {}).get("url"), "claim_eligible": False,
            "full_text_verified": False}
