"""Offline title comparison between inspected SBN records and Istoreco packet."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .bibliographic_institutional_evidence import publication_source_packet
from .bibliographic_publication_audit import _words
from .bibliographic_z3950_inspect import inspect_z3950_records


def compare_z3950_istoreco(manifest: dict) -> dict:
    """Produce edition leads without deciding identity or publication completeness."""
    run_dir = Path(manifest["run_dir"])
    inspection = inspect_z3950_records({"run_dir": str(run_dir)})
    inspection_raw = (run_dir / "z3950-inspection.json").read_bytes()
    packet = publication_source_packet(manifest["publication_manifest"])
    packet_path = manifest["publication_manifest"].get("packet_path")
    if packet_path and json.loads(Path(packet_path).read_text(encoding="utf-8")) != packet:
        raise ValueError("Saved Istoreco packet mismatch")
    targets = {"pdf_title": packet["pdf_title"], "institutional_title": packet["institutional_title"]}
    rows = []
    for record in inspection["records"]:
        fields = record["fields"]
        title_field = (fields.get("title") or [None])[0]
        title = title_field["value"].split(" / ", 1)[0].strip() if title_field else None
        matched = [name for name, value in targets.items() if title and _words(title) == _words(value)]
        rows.append({"index": record["index"], "source_record_id": record["source_record_id"],
                     "record_sha256": record["record_sha256"], "title": title_field,
                     "title_relation": "same_normalized_title_candidate" if matched else
                                       "title_missing" if title is None else "different_title",
                     "matched_title_variants": matched,
                     "physical_description": (fields.get("physical_description") or [None])[0],
                     "publication": (fields.get("publication") or [None])[0],
                     "names": fields.get("names", []),
                     "edition_identity_status": "unreviewed", "claim_eligible": False})
    candidate_count = sum(bool(row["matched_title_variants"]) for row in rows)
    result = {"type": "Z3950IstorecoEditionComparison", "source_id": "opac_sbn",
              "query": inspection["query"], "inspection_sha256": hashlib.sha256(inspection_raw).hexdigest(),
              "publication_packet_sha256": packet["packet_sha256"],
              "target_titles": targets, "record_count": inspection["record_count"],
              "records_compared": len(rows),
              "records_unread": inspection["record_count"] - len(rows),
              "title_candidate_count": candidate_count,
              "comparison_status": "title_candidates_require_review" if candidate_count else
                                   "no_title_candidate_in_inspected_subset",
              "records": rows, "edition_identity_status": "unresolved",
              "independent_extent_status": "unresolved",
              "independent_credits_status": "unresolved",
              "publication_scope_status": "undetermined",
              "qualified_complete_monograph_count": 0,
              "source_document_id": None, "review_status": "unreviewed",
              "confidence": "unknown", "claim_eligible": False, "network_used": False}
    (run_dir / "z3950-istoreco-comparison.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
