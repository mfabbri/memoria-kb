"""Append-only acquisition enrichment for an existing SourceDocument."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from ..source_catalog import resolve_source_registry_path
from .online_capture_binding import load_online_text_capture
from .online_source_registration import _validate_registry_source


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def enrich_source_document_from_capture(*, database_path: Path, source_report: Path,
                                        profile_id: str, document_id: str,
                                        apply: bool = False,
                                        expected_preview_sha256: str | None = None,
                                        sources_registry: Path | None = None) -> dict[str, Any]:
    """Bind a verified T90 capture to an existing excerpt record without changing its ID.

    The SourceDocument row is a current projection. An immutable acquisition and
    transition record is appended to the existing EvidenceStore record tables.
    """
    capture = load_online_text_capture(source_report=source_report, profile_id=profile_id,
                                       document_id=document_id)
    _validate_registry_source(capture.source_id, sources_registry or resolve_source_registry_path())
    database_path = database_path.resolve(strict=True)
    if not database_path.is_file():
        raise ValueError("An existing Evidence Store is required")
    with closing(sqlite3.connect(database_path.as_uri() + "?mode=ro", uri=True)) as db:
        present = {row[1] for row in db.execute("PRAGMA table_info(source_documents)")}
        required = {"document_id", "run_id", "source_id", "title", "url", "access_date",
                    "local_path", "content_hash", "payload_json"}
        if not required.issubset(present):
            raise ValueError("Evidence Store has no compatible SourceDocument catalog")
        row = db.execute("SELECT run_id,payload_json FROM source_documents WHERE document_id=?",
                         (document_id,)).fetchone()
        if row is None:
            raise ValueError("Existing SourceDocument is required; use the initial registration path first")
        old_payload_json = row[1]
        old = json.loads(old_payload_json)
        if not isinstance(old, dict):
            raise ValueError("Existing SourceDocument payload is invalid")
        identity = (old.get("document_id"), old.get("source_id"), old.get("url"), old.get("access_date"))
        target = (capture.document_id, capture.source_id, capture.url, capture.access_date)
        if identity != target:
            raise ValueError("Capture identity differs from existing SourceDocument")
        if old.get("title") != capture.title:
            raise ValueError("Capture title differs from existing SourceDocument")
        metadata = old.get("metadata") if isinstance(old.get("metadata"), dict) else {}
        current_path, current_hash = old.get("local_path") or "", old.get("content_hash") or ""
        if current_path or current_hash:
            if current_path != capture.local_path or current_hash != capture.content_hash:
                raise ValueError("Existing SourceDocument has a divergent acquisition")
            if asdict(capture) != {**old, "run_id": row[0]}:
                # Metadata can retain prior associations and review state. Compare
                # the fields governed by this acquisition rather than the whole row.
                if any(old.get(key) != getattr(capture, key) for key in
                       ("document_id", "source_id", "title", "url", "access_date", "media_type", "raw_text")):
                    raise ValueError("Existing SourceDocument differs from acquired capture")
        elif metadata.get("capture_status") not in {"excerpt_only", None}:
            raise ValueError("Existing SourceDocument is not an excerpt-only record")
        if old.get("raw_text") not in (None, "", capture.raw_text):
            raise ValueError("Existing SourceDocument contains divergent text")

        merged = dict(metadata)
        merged.update(capture.metadata)
        merged.update({"capture_status": "complete", "full_page_archived": "true",
                       "review_status": str(metadata.get("review_status") or "unreviewed"),
                       "acquisition_enrichment": "append_only"})
        # A T90 capture can be claim eligible in its original workflow. Enrichment
        # never changes the eligibility of the pre-existing catalog record.
        if "claim_eligible" in metadata:
            merged["claim_eligible"] = metadata["claim_eligible"]
        else:
            merged["claim_eligible"] = False
        enriched = replace(capture, metadata=merged)
        old_hash, new_hash = _sha(_json(old).encode()), _sha(_json(asdict(enriched)).encode())
        report_path = Path(capture.metadata["source_report_path"])
        transition = {"@type": "SourceDocumentAcquisitionEnrichment", "schema_version": "1.0",
                      "source_document_id": document_id, "source_id": capture.source_id,
                      "profile_id": profile_id, "previous_source_document_sha256": old_hash,
                      "enriched_source_document_sha256": new_hash,
                      "source_report_path": str(report_path),
                      "source_report_sha256": capture.metadata["source_report_sha256"],
                      "capture_path": capture.local_path,
                      "capture_file_sha256": capture.metadata["capture_file_sha256"],
                      "capture_sidecar_path": capture.metadata["capture_sidecar_path"],
                      "capture_sidecar_sha256": capture.metadata["capture_sidecar_sha256"],
                      "review_status": merged["review_status"], "claim_eligible": merged["claim_eligible"],
                      "publication_status": "not_publishable_without_human_review"}
        transition["previous_source_document"] = old
        transition_hash = _sha(_json(transition).encode())
        run_id = "source-acquisition-enrichment:" + document_id + ":" + transition_hash[:16]
        record_id = "source-document-acquisition:" + document_id + ":" + transition_hash[:16]
        batch_id = "source-document-acquisition-batch:" + transition_hash[:16]
        record_payload = {**transition, "source_run_id": run_id, "review_status": "unreviewed"}
        record = {"@type": "EvidenceStoreRecord", "record_id": record_id,
                  "source_run_id": run_id, "record_kind": "source_document_acquisition",
                  "subject_id": None, "source_document_id": document_id,
                  "review_status": "unreviewed", "payload_hash": transition_hash,
                  "payload": record_payload}
        batch = {"@type": "EvidenceImportBatch", "import_batch_id": batch_id,
                 "source_run_id": run_id, "source_run_dir": str(report_path.parent),
                 "record_count": 1, "payload_hash": transition_hash,
                 "review_status": "unreviewed",
                 "publication_status": "not_publishable_without_human_review"}
        with closing(sqlite3.connect(database_path.as_uri() + "?mode=ro", uri=True)) as check:
            tables = {r[0] for r in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"search_runs", "evidence_import_batches", "evidence_records"}.issubset(tables):
                raise ValueError("Evidence Store lacks append-only audit tables")
            if current_path and current_hash:
                rows = check.execute("SELECT payload_json,payload_hash FROM evidence_records "
                                     "WHERE source_document_id=? AND record_kind='source_document_acquisition'",
                                     (document_id,)).fetchall()
                matching = []
                for payload_json, payload_hash in rows:
                    stored = json.loads(payload_json)
                    stored_payload = stored.get("payload", {})
                    if (stored_payload.get("capture_file_sha256") == capture.metadata["capture_file_sha256"]
                            and stored_payload.get("capture_sidecar_sha256") == capture.metadata["capture_sidecar_sha256"]
                            and stored_payload.get("source_report_sha256") == capture.metadata["source_report_sha256"]):
                        matching.append((stored, payload_hash))
                if len(matching) != 1:
                    raise ValueError("Complete SourceDocument has no matching immutable acquisition record")
                stored, stored_hash = matching[0]
                return {"status": "already_enriched", "apply": apply, "source_document": asdict(enriched),
                        "record_id": stored["record_id"], "run_id": stored["source_run_id"],
                        "transition_sha256": stored_hash}
            if check.execute("SELECT 1 FROM evidence_records WHERE record_id=?", (record_id,)).fetchone():
                raise ValueError("Acquisition transition ID collision")
        if not apply:
            return {"status": "would_enrich", "apply": False, "source_document": asdict(enriched),
                    "record_id": record_id, "run_id": run_id, "transition_sha256": transition_hash,
                    "preview_sha256": transition_hash,
                    "preserved_metadata": metadata}

        if expected_preview_sha256 != transition_hash:
            raise ValueError("Apply requires --expected-preview-sha256 matching the current preview")

    # Re-read all bound files immediately before the single atomic catalog write.
    current = load_online_text_capture(source_report=source_report, profile_id=profile_id,
                                       document_id=document_id)
    if current != capture:
        raise ValueError("Acquisition changed before apply")
    with closing(sqlite3.connect(database_path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT run_id,payload_json FROM source_documents WHERE document_id=?",
                         (document_id,)).fetchone()
        if row is None or row[1] != old_payload_json:
            raise ValueError("SourceDocument changed since preview")
        if db.execute("SELECT 1 FROM evidence_records WHERE record_id=?", (record_id,)).fetchone():
            raise ValueError("Acquisition transition already exists or collided")
        if db.execute("SELECT 1 FROM search_runs WHERE run_id=?", (run_id,)).fetchone():
            raise ValueError("Acquisition run ID already exists")
        db.execute("INSERT INTO search_runs VALUES (?,?,?,?,?,?,?)",
                   (run_id, capture.access_date, str(report_path), _json([capture.source_id]),
                    _json({"operation": "source-document-acquisition-enrichment"}),
                    _json({"transition_sha256": transition_hash}), _json({"@type": "SearchRun", "run_id": run_id,
                    "timestamp": capture.access_date, "input_file": str(report_path),
                    "source_ids": [capture.source_id], "parameters": {"operation": "source-document-acquisition-enrichment"},
                    "metadata": {"transition_sha256": transition_hash}})))
        db.execute("INSERT INTO evidence_import_batches VALUES (?,?,?,?,?,?,?)",
                   (batch_id, run_id, capture.access_date, str(report_path.parent), 1,
                    transition_hash, _json(batch)))
        db.execute("UPDATE source_documents SET local_path=?,content_hash=?,payload_json=? WHERE document_id=? AND payload_json=?",
                   (enriched.local_path, enriched.content_hash, _json(asdict(enriched)), document_id, old_payload_json))
        if db.execute("SELECT changes()").fetchone()[0] != 1:
            raise ValueError("SourceDocument compare-and-swap failed")
        db.execute("INSERT INTO evidence_records VALUES (?,?,?,?,?,?,?,?,?)",
                   (record_id, batch_id, run_id, "source_document_acquisition", None, document_id,
                    "unreviewed", transition_hash, _json(record)))
    return {"status": "enriched", "apply": True, "source_document": asdict(enriched),
            "record_id": record_id, "run_id": run_id, "transition_sha256": transition_hash}
