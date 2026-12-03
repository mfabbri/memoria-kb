"""Offline inventory of individually verified SBN search runs."""

from __future__ import annotations

from pathlib import Path

from .bibliographic_z3950_inspect import inspect_z3950_records


def audit_z3950_coverage(manifest: dict) -> dict:
    run_dirs = manifest.get("run_dirs") if isinstance(manifest, dict) else None
    if not isinstance(run_dirs, list) or not 1 <= len(run_dirs) <= 10 or any(
        not isinstance(path, str) or not path.strip() for path in run_dirs
    ):
        raise ValueError("Coverage requires 1-10 explicit run directories")
    paths = [Path(path).resolve() for path in run_dirs]
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate SBN run directory")
    inspections = [inspect_z3950_records({"run_dir": str(path)}) for path in paths]
    query = inspections[0]["query"]
    counts = {packet["record_count"] for packet in inspections}
    if any(packet["query"] != query for packet in inspections):
        raise ValueError("SBN run queries differ")
    records = []
    by_index = {}
    for path, packet in zip(paths, inspections, strict=True):
        for row in packet["records"]:
            record = {**row, "run_dir": str(path), "inspection_report_sha256": packet["report_sha256"]}
            records.append(record)
            by_index.setdefault(row["index"], []).append(record)
    index_conflicts = sorted(index for index, rows in by_index.items()
                             if len({row["record_sha256"] for row in rows}) > 1)
    identifiers = [row["source_record_id"]["value"] for row in records if row["source_record_id"]]
    duplicate_ids = sorted({identifier for identifier in identifiers if identifiers.count(identifier) > 1})
    count = next(iter(counts)) if len(counts) == 1 else None
    missing = [index for index in range(count) if index not in by_index] if count is not None else []
    return {"type": "Z3950RunCoverageAudit", "source_id": "opac_sbn", "query": query,
            "run_count": len(paths), "record_count": count, "record_counts_differ": len(counts) != 1,
            "indices_seen": sorted(by_index), "indices_unread": missing,
            "index_conflicts": index_conflicts, "duplicate_source_record_ids": duplicate_ids,
            "records": records,
            "coverage_status": "all_indices_observed_across_runs" if count is not None and not missing and not index_conflicts else
                               "inconsistent_result_sets" if len(counts) != 1 or index_conflicts else "partial",
            "same_result_set_verified": False,
            "edition_identity_status": "unresolved", "claim_eligible": False,
            "review_status": "unreviewed", "network_used": False}
