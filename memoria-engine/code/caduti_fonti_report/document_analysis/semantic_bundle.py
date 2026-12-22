"""Semantic artifacts appended through the existing research import transaction."""
from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .evidence_store_import import _record_from_item
from .candidate_evidence_claim_review import _json_bytes
from caduti_fonti_report.models import place_from_jsonld, place_to_jsonld


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def place_identity_to_place(payload: dict) -> dict:
    """Map a research identity without changing its ID or scientific status."""
    if payload.get("@type") != "PlaceResearchIdentity":
        raise ValueError("Expected PlaceResearchIdentity")
    key = payload.get("place_id") or payload.get("@id")
    if not isinstance(key, str) or not key or payload.get("@id", key) != key:
        raise ValueError("Inconsistent place identity")
    mapped = place_to_jsonld(place_from_jsonld(payload))
    mapped["confidence"] = payload.get("confidence")
    # Keep fields not represented by the Place dataclass in the audit envelope.
    mapped["research_identity"] = payload
    return mapped


def event_identity(payload: dict) -> str:
    if payload.get("@type") != "HistoricalEvent":
        raise ValueError("Expected HistoricalEvent")
    key = payload.get("event_id") or payload.get("@id")
    if not isinstance(key, str) or not key or payload.get("@id", key) != key:
        raise ValueError("Inconsistent event identity")
    return key


def prepare_semantic_bundle(*, manifest: Path, database: Path, run_id: str, apply: bool,
                            expected_payload_hash: str = "") -> dict:
    from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore

    if not database.is_file() or not run_id.strip() or run_id != run_id.strip():
        raise ValueError("Existing database and stable run ID required")
    manifest = manifest.resolve(strict=True)
    raw_manifest = manifest.read_bytes()
    spec = json.loads(raw_manifest)
    if spec.get("@type") != "SemanticResearchBundleManifest" or not isinstance(spec.get("artifacts"), list):
        raise ValueError("Invalid semantic bundle manifest")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        catalog = {row[0] for row in conn.execute("SELECT document_id FROM source_documents")}
    records, missing, seen = [], set(), set()

    def add(kind, key, payload, path):
        if (kind, key) in seen:
            raise ValueError("Duplicate semantic record: " + key)
        seen.add((kind, key))
        record = _record_from_item(item={**payload, "@id": key}, source_run_id=run_id,
                                  record_kind=kind, source_file=path)
        if record is None:
            raise ValueError("Invalid semantic record")
        records.append(record)

    def archive(path, raw, kind, scopes):
        sha = digest(raw)
        add("workflow_artifact", "workflow-artifact:" + sha, {
            "@type": "WorkflowArtifact", "artifact_kind": kind, "sha256": sha,
            "original_path": str(path), "original_base64": base64.b64encode(raw).decode("ascii"),
            "retrieval_scope_ids": sorted(scopes),
            "review_status": "preview-only", "applied": False}, path)

    all_scopes = set()
    formats = {
        "CandidateProfileUpdateSet": ("candidate_updates", "CandidateProfileUpdate", "candidate_profile_update"),
        "CandidateEntityRelationshipSet": ("candidate_relationships", "CandidateEntityRelationship", "candidate_entity_relationship"),
        "ProfilePatchPreviewBatch": ("profile_patches", "ProfilePatch", "profile_patch_artifact"),
    }
    for ref in spec["artifacts"]:
        path = (manifest.parent / ref["path"]).resolve(strict=True)
        raw = path.read_bytes()
        if digest(raw) != ref.get("sha256"):
            raise ValueError("Artifact digest mismatch: " + str(path))
        obj = json.loads(raw)
        typ = obj.get("@type")
        if typ not in formats:
            raise ValueError("Unsupported semantic artifact: " + str(typ))
        field, item_type, kind = formats[typ]
        if not isinstance(obj.get(field), list):
            raise ValueError("Missing semantic items")
        artifact_scopes = set()
        for item in obj[field]:
            if not isinstance(item, dict) or item.get("@type") != item_type:
                raise ValueError("Invalid semantic item")
            key = item.get("@id")
            if item_type == "ProfilePatch":
                if obj.get("preview_only") is not True or item.get("preview_only") is not True:
                    raise ValueError("Only unapplied patch previews are permitted")
                key = "profile-patch-artifact:" + digest(_json_bytes(item))
            elif item.get("review_status") not in {"pending", "unreviewed"}:
                raise ValueError("Candidate must remain pending or unreviewed")
            if not isinstance(key, str) or not key:
                raise ValueError("Missing candidate ID")
            docs = set(item.get("source_document_ids", []))
            if item.get("source_document_id"):
                docs.add(item["source_document_id"])
            unresolved = sorted(docs - catalog)
            missing.update(unresolved)
            scopes = {item.get("profile_id")} if item.get("profile_id") else set()
            if item_type == "CandidateEntityRelationship":
                scopes.update(item.get(k) for k in ("subject_entity_id", "target_entity_id") if item.get(k))
            artifact_scopes.update(scopes)
            add(kind, key, {**item, "retrieval_scope_ids": sorted(scopes),
                            "catalog_unresolved_document_ids": unresolved}, path)
        archive(path, raw, typ, artifact_scopes)
        all_scopes.update(artifact_scopes)
    if not spec["artifacts"]:
        raise ValueError("Empty semantic bundle")
    supplied_hashes = {r.get("sha256") for r in spec["artifacts"] + spec.get("attachments", [])}
    for ref in spec.get("attachments", []):
        path = (manifest.parent / ref["path"]).resolve(strict=True)
        raw = path.read_bytes()
        if digest(raw) != ref.get("sha256"):
            raise ValueError("Attachment digest mismatch: " + str(path))
        if path.suffix.lower() == ".json":
            obj = json.loads(raw)
            if isinstance(obj, dict) and obj.get("@type") == "CandidateEntityRelationshipManifest":
                references = list(obj.get("artifacts", {}).values()) + list(obj.get("input_link_sets", {}).values())
                if any(r.get("sha256") not in supplied_hashes for r in references):
                    raise ValueError("Relationship manifest references an artifact not included in the bundle")
        archive(path, raw, "attachment", all_scopes)
    archive(manifest, raw_manifest, "manifest", all_scopes)
    if len(records) == 1:
        raise ValueError("Empty semantic bundle")
    records.sort(key=lambda r: r["record_id"])
    sha = digest(_json_bytes({"records": records}))
    if apply and (not expected_payload_hash or expected_payload_hash != sha):
        raise ValueError("Apply requires the exact payload hash from the consolidated preview")
    batch = {"@type": "EvidenceImportBatch", "import_batch_id": f"evidence-import:{run_id}:{sha[:16]}",
             "source_run_id": run_id, "source_run_dir": str(manifest.parent), "record_count": len(records),
             "payload_hash": sha, "review_status": "unreviewed",
             "publication_status": "not_publishable_without_human_review"}
    for record in records:
        record["import_batch_id"] = batch["import_batch_id"]
    outcome = SQLiteEvidenceStore(database).import_research_bundle(batch=batch, records=records,
                                                                  documents={}, apply=apply)
    from collections import Counter
    return {"@type": "ResearchImportResult" if apply else "ResearchImportPreview", "apply": apply,
            "batch": batch, "record_kind_counts": dict(Counter(r["record_kind"] for r in records)),
            "unresolved_document_ids": sorted(missing), "records": records, **outcome,
            "canonical_write_allowed": False, "claim_promotion_allowed": False}
