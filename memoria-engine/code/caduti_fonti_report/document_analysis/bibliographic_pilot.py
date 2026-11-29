"""Conservative evaluation of a bounded bibliographic discovery campaign."""

from __future__ import annotations

from collections import Counter


def evaluate_pilot(report: dict, *, target: int = 50) -> dict:
    if target < 1 or report.get("source_id") != "open_library":
        raise ValueError("Invalid pilot report or target")
    outcomes = report.get("outcomes", [])
    records = {(row["source_id"], row["source_record_id"]): row
               for outcome in outcomes for row in outcome.get("records", [])}
    work_count = len(records)
    # Open Library search returns works, and this pilot has not selected or
    # checked individual editions/holdings. Do not count them toward the target.
    edition_count = 0
    full_text_count = 0
    buckets = Counter("unclassified_work_candidate" for _ in records.values())
    return {"type": "BibliographicPilotEvaluation", "campaign_config_sha256": report.get("config_sha256"),
            "source_id": "open_library", "queries_completed": sum(o.get("status") == "completed" for o in outcomes),
            "queries_failed": sum(o.get("status") != "completed" for o in outcomes),
            "work_records": work_count, "distinct_monograph_editions": edition_count,
            "full_text_verified_editions": full_text_count, "target": target,
            "target_met": False, "target_blocking": False,
            "other_types": {"periodical": None, "scientific_article": None, "archival_document": None},
            "candidate_types": dict(buckets), "request_count": report.get("metrics", {}).get("requests"),
            "llm_tokens": report.get("metrics", {}).get("llm_tokens"),
            "historical_review_status": "unreviewed", "limitations": [
                "Work-level metadata does not identify a verified digital edition.",
                "No asset completeness, rights, or searchable text was verified.",
                "Classification of non-monograph types is unavailable in this source snapshot.",
            ]}
