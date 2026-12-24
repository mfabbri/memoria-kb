"""Register existing originals and diagnostic OCR artifacts without inference."""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import sqlite3
import tempfile
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from caduti_fonti_report.models import SearchRun, SourceDocument
from caduti_fonti_report.source_catalog import resolve_source_registry_path


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _read_json(path: Path) -> tuple[dict[str, Any], bytes]:
    raw = path.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value, raw


def _source_sidecars(root: Path, source_id: str, archival_reference: str):
    sidecars = sorted(root.rglob("*.document.yaml"))
    result, incompatible = [], []
    for path in sidecars:
        try:
            raw = path.read_bytes()
            payload = yaml.safe_load(raw)
            if not isinstance(payload, dict):
                raise ValueError("sidecar must be an object")
            meta = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
            actual_source = payload.get("source_id") or meta.get("source_id")
            actual_ref = payload.get("archival_reference") or meta.get("archival_reference")
            if actual_source != source_id:
                continue
            if actual_ref != archival_reference:
                incompatible.append({"path": str(path), "artifact_type": "DocumentSidecar",
                                     "reason": "archival_reference differs from requested source family"})
                continue
            document_id = payload.get("document_id") or meta.get("source_document_id")
            title = payload.get("title") or meta.get("title")
            file_value = (payload.get("file") or payload.get("raw_file") or payload.get("local_path")
                          or meta.get("file") or meta.get("raw_file") or meta.get("local_path"))
            expected_hash = payload.get("sha256") or payload.get("content_hash") or meta.get("sha256") or meta.get("content_hash")
            if not all(isinstance(value, str) and value.strip() for value in (document_id, title, file_value, expected_hash)):
                raise ValueError("sidecar lacks document_id/title/file/SHA-256")
            original = Path(file_value)
            original = (path.parent / original).resolve(strict=True) if not original.is_absolute() else original.resolve(strict=True)
            if not original.is_file() or _sha(original.read_bytes()) != expected_hash:
                raise ValueError("original file SHA-256 differs from sidecar")
            result.append({"document_id": document_id, "title": title, "source_id": actual_source,
                           "archival_reference": actual_ref, "original_path": str(original),
                           "original_sha256": expected_hash, "sidecar_path": str(path),
                           "sidecar_sha256": _sha(raw), "media_type": mimetypes.guess_type(original.name)[0] or "application/octet-stream",
                           "source_access_date": payload.get("access_date") or meta.get("access_date"),
                           "review_status": str(payload.get("review_status") or meta.get("review_status") or "unreviewed")})
        except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
            incompatible.append({"path": str(path), "artifact_type": "DocumentSidecar", "reason": str(exc)})
    seen = {}
    for item in result:
        prior = seen.get(item["document_id"])
        if prior is not None:
            incompatible.append({"path": item["sidecar_path"], "artifact_type": "DocumentSidecar",
                                 "reason": f"duplicate sidecar document_id also occurs at {prior}"})
        else:
            seen[item["document_id"]] = item["sidecar_path"]
    return result, incompatible


def _processed_artifacts(processed_root: Path, sidecars: dict[str, dict[str, Any]]):
    artifacts, incompatible = [], []
    for path in sorted(processed_root.rglob("*.text.json")):
        try:
            payload, raw = _read_json(path)
            if payload.get("@type") != "ProcessedDocumentText":
                continue
            source_doc = payload.get("source_document_id")
            original = sidecars.get(str(source_doc))
            if original is None:
                incompatible.append({"path": str(path), "artifact_type": "ProcessedDocumentText",
                                     "reason": "source_document_id is not present among selected original sidecars"})
                continue
            if payload.get("source_id") not in (None, original["source_id"]):
                raise ValueError("ProcessedDocumentText source_id differs from original sidecar")
            text = payload.get("text")
            text_hash = payload.get("text_sha256")
            if not isinstance(text, str) or not isinstance(text_hash, str) or _sha(text.encode("utf-8")) != text_hash:
                raise ValueError("ProcessedDocumentText text_sha256 mismatch")
            raw_file = payload.get("raw_file")
            if not isinstance(raw_file, str) or Path(raw_file).name.casefold() != Path(original["original_path"]).name.casefold():
                raise ValueError("ProcessedDocumentText raw_file does not identify the sidecar original")
            provenance = payload.get("ocr_run_provenance")
            if not isinstance(provenance, dict):
                raise ValueError("OCR run provenance is absent")
            if provenance.get("source_document_id") not in (None, source_doc):
                raise ValueError("OCR run provenance source_document_id differs from ProcessedDocumentText")
            source_image = provenance.get("source_image") if isinstance(provenance.get("source_image"), dict) else {}
            source_hashes = [source_image.get(key) for key in ("sha256_before", "sha256_after")
                             if isinstance(source_image.get(key), str)]
            selected = provenance.get("selected_input") if isinstance(provenance.get("selected_input"), dict) else {}
            selected_hash = selected.get("sha256")
            selected_kind = selected.get("kind")
            selected_bound = selected_hash == original["original_sha256"]
            if selected_hash and not selected_bound:
                # Existing, explicit photometric preprocessing remains diagnostic
                # provenance when the original bytes are independently hash-bound.
                selected_bound = (selected_kind == "temporary_preprocessed"
                                  and isinstance(selected.get("transform"), str)
                                  and isinstance(selected.get("preprocessing"), dict))
            if (not source_hashes or any(value != original["original_sha256"] for value in source_hashes)
                    or not selected_bound):
                raise ValueError("OCR provenance does not bind to original SHA-256")
            metadata_file = payload.get("metadata_file")
            if not isinstance(metadata_file, str) or not metadata_file:
                raise ValueError("OCR metadata_file is absent")
            metadata_path = Path(metadata_file).resolve(strict=True)
            metadata, metadata_raw = _read_json(metadata_path)
            if (metadata.get("source_document_id") != source_doc
                    or metadata.get("source_id") != original["source_id"]
                    or metadata.get("sha256") != original["original_sha256"]):
                raise ValueError("OCR metadata sidecar identity or source hash mismatch")
            artifacts.append({"source_document_id": source_doc, "artifact_type": "ProcessedDocumentText",
                              "role": "ocr_diagnostic_text", "path": str(path), "sha256": _sha(raw),
                              "text_sha256": text_hash, "metadata_path": str(metadata_path),
                              "metadata_sha256": _sha(metadata_raw), "page_id": payload.get("page_id"),
                              "engine": payload.get("ocr_engine"), "language": payload.get("language"),
                              "selected_input_kind": selected_kind,
                              "selected_input_sha256": selected_hash,
                              "transformation": selected.get("transform"),
                              "coordinates_identical_to_source_pixels": provenance.get("coordinates_identical_to_source_pixels"),
                              "adapter_ready": provenance.get("adapter_ready"),
                              "geometry_status": "not_asserted_by_ProcessedDocumentText",
                              "quality_status": payload.get("ocr_quality_status"),
                              "quality_gate_status": payload.get("ocr_quality_gate_status"),
                              "review_status": payload.get("review_status") or "unreviewed",
                              "diagnostic_only": True, "machine_pass": False,
                              "human_verified": False, "claim_eligible": False})
        except (OSError, ValueError, TypeError, KeyError) as exc:
            incompatible.append({"path": str(path), "artifact_type": "ProcessedDocumentText", "reason": str(exc)})
    return artifacts, incompatible


def _pilot_artifacts(pilot_manifest: Path | None, originals: list[dict[str, Any]]):
    if pilot_manifest is None:
        return [], []
    path = pilot_manifest.resolve(strict=True)
    payload, raw = _read_json(path)
    if payload.get("@type") != "OcrTransformPilot" or payload.get("schema_version") != "1.0":
        raise ValueError("Expected an existing OcrTransformPilot v1.0")
    by_path = {str(Path(item["original_path"]).resolve()).casefold(): item for item in originals}
    artifacts, incompatible = [], []
    manifest_hash = _sha(raw)
    for page_index, page in enumerate(payload.get("pages", [])):
        if not isinstance(page, dict):
            continue
        for variant_index, variant in enumerate(page.get("variants", [])):
            if not isinstance(variant, dict):
                continue
            for output_index, output in enumerate(variant.get("ocr_outputs", [])):
                evidence = output.get("structured_evidence") if isinstance(output, dict) else None
                if not isinstance(evidence, dict):
                    continue
                regions = evidence.get("regions")
                if not isinstance(regions, list) or not any(
                        isinstance(region, dict) and isinstance(region.get("text"), str)
                        and region["text"].strip() for region in regions):
                    continue
                source_page = evidence.get("source_page") if isinstance(evidence.get("source_page"), dict) else {}
                original_page = source_page.get("original_page") if isinstance(source_page.get("original_page"), dict) else {}
                source_path = original_page.get("source_file") or (page.get("source") or {}).get("path")
                source_hash = original_page.get("source_image_hash") or evidence.get("source_image_hash")
                original = by_path.get(str(Path(source_path).resolve()).casefold()) if isinstance(source_path, str) else None
                hash_matches = [item for item in originals if item["original_sha256"] == source_hash]
                if original is None and len(hash_matches) > 1:
                    incompatible.append({"path": str(path), "artifact_type": "OcrPageEvidence",
                                         "page_id": page.get("page_id"), "reason": "T36 original hash is ambiguous across sidecars"})
                    continue
                original = original or (hash_matches[0] if hash_matches else None)
                if original is None or source_hash != original["original_sha256"]:
                    incompatible.append({"path": str(path), "artifact_type": "OcrPageEvidence",
                                         "page_id": page.get("page_id"), "reason": "T36 original path/hash does not match sidecar"})
                    continue
                evidence_hash = _sha(_json(evidence).encode("utf-8"))
                artifacts.append({"source_document_id": original["document_id"],
                                  "artifact_type": "OcrPageEvidence", "role": "ocr_diagnostic_evidence",
                                  "manifest_path": str(path), "manifest_sha256": manifest_hash,
                                  "json_pointer": f"/pages/{page_index}/variants/{variant_index}/ocr_outputs/{output_index}/structured_evidence",
                                  "evidence_sha256": evidence_hash, "page_id": evidence.get("page_id"),
                                  "variant_id": variant.get("variant_id"), "target": output.get("target"),
                                  "tile_id": output.get("tile_id"), "engine": evidence.get("engine"),
                                  "language": evidence.get("language"), "review_status": "unreviewed",
                                  "diagnostic_only": True, "machine_pass": False,
                                  "human_verified": False, "claim_eligible": False})
    return artifacts, incompatible


def bridge_legacy_ocr(*, original_root: Path, processed_root: Path, pilot_manifest: Path | None,
                      database_path: Path, output_dir: Path, source_id: str,
                      archival_reference: str, access_date: str, apply: bool = False,
                      sources_registry: Path | None = None,
                      expected_preview_sha256: str | None = None) -> dict[str, Any]:
    """Derive a hash-bound legacy bridge manifest and register it in an isolated Evidence Store."""
    original_root = original_root.resolve(strict=True)
    processed_root = processed_root.resolve(strict=True)
    database_path = database_path.resolve(strict=True)
    output_dir = output_dir.resolve()
    repo = Path(__file__).resolve().parents[4]
    if output_dir == repo or repo in output_dir.parents:
        raise ValueError("Bridge output must remain outside the repository")
    output_exists = output_dir.exists()
    try:
        parsed_date = datetime.fromisoformat(access_date.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("access_date must be an ISO timestamp or date") from exc
    if parsed_date.tzinfo is None:
        raise ValueError("access_date must include UTC timezone")
    registry_path = sources_registry or resolve_source_registry_path()
    registry_payload = yaml.safe_load(registry_path.read_text(encoding="utf-8-sig")) or {}
    if source_id not in {item.get("id") for item in registry_payload.get("sources", []) if isinstance(item, dict)}:
        raise ValueError("source_id is not present in the source registry")

    originals, incompatible = _source_sidecars(original_root, source_id, archival_reference)
    if not originals:
        return {"status": "blocked_no_compatible_originals", "apply": False,
                "counts": {"originals": 0, "processed_document_text": 0,
                           "ocr_page_evidence": 0, "incompatible_artifacts": len(incompatible)},
                "incompatible_artifacts": incompatible, "claim_eligible": False}
    by_sidecar = {item["document_id"]: item for item in originals}
    text_artifacts, text_errors = _processed_artifacts(processed_root, by_sidecar)
    pilot_artifacts, pilot_errors = _pilot_artifacts(pilot_manifest, originals)
    incompatible.extend(text_errors)
    incompatible.extend(pilot_errors)
    artifacts = text_artifacts + pilot_artifacts
    for item in originals:
        item["diagnostic_artifacts"] = [a for a in artifacts if a["source_document_id"] == item["document_id"]]
        item["access_date"] = item.get("source_access_date") or access_date
    manifest = {"@type": "LegacyOcrSourceDocumentBridge", "schema_version": "1.0",
                "source_id": source_id, "archival_reference": archival_reference,
                "access_date": access_date, "review_status": "unreviewed",
                "originals": originals, "diagnostic_artifacts": artifacts,
                "incompatible_artifacts": incompatible,
                "counts": {"originals": len(originals), "processed_document_text": len(text_artifacts),
                           "ocr_page_evidence": len(pilot_artifacts),
                           "images_with_ocr": len({a["source_document_id"] for a in artifacts}),
                           "images_without_ocr": len(originals) - len({a["source_document_id"] for a in artifacts})},
                "machine_pass": False, "human_verified": False, "claim_eligible": False}
    input_fingerprint = _sha(_json(manifest).encode("utf-8"))

    with closing(sqlite3.connect(database_path.as_uri() + "?mode=ro", uri=True)) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"source_documents", "search_runs", "evidence_import_batches", "evidence_records"}.issubset(tables):
            raise ValueError("Existing Evidence Store lacks required registration and audit tables")
        resolved = {}
        for item in originals:
            rows = db.execute("SELECT document_id,source_id,local_path,content_hash,payload_json FROM source_documents "
                              "WHERE source_id=? AND local_path=? AND content_hash=?",
                              (source_id, item["original_path"], item["original_sha256"])).fetchall()
            if len(rows) > 1:
                raise ValueError("Multiple existing SourceDocuments bind to the same original; refusing duplicate")
            same_content_elsewhere = db.execute(
                "SELECT document_id,local_path FROM source_documents WHERE source_id=? AND content_hash=?",
                (source_id, item["original_sha256"])).fetchall()
            if not rows and same_content_elsewhere:
                raise ValueError("Same source/hash exists at a different path; refusing duplicate identity without explicit binding")
            doc_id = rows[0][0] if rows else item["document_id"]
            collision = db.execute("SELECT source_id,local_path,content_hash FROM source_documents WHERE document_id=?",
                                   (doc_id,)).fetchone()
            if collision and tuple(collision) != (source_id, item["original_path"], item["original_sha256"]):
                raise ValueError("Existing SourceDocument ID has divergent source/path/hash")
            resolved[item["document_id"]] = doc_id
            item["resolved_source_document_id"] = doc_id
    run_id = "legacy-ocr-bridge:" + input_fingerprint[:20]
    batch_id = "legacy-ocr-bridge-batch:" + input_fingerprint[:20]
    records = []
    for artifact in artifacts:
        canonical_id = resolved[artifact["source_document_id"]]
        record_payload = {"@type": "LegacyOcrDiagnosticArtifact", **artifact,
                          "source_document_id": canonical_id,
                          "sidecar_document_id": artifact["source_document_id"],
                          "review_status": "unreviewed", "diagnostic_only": True,
                          "machine_pass": False, "human_verified": False, "claim_eligible": False,
                          "publication_status": "not_publishable_without_human_review"}
        record_hash = _sha(_json(record_payload).encode())
        records.append({"@type": "EvidenceStoreRecord",
                        "record_id": "legacy-ocr-diagnostic:" + record_hash[:24],
                        "source_run_id": run_id, "record_kind": "legacy_ocr_diagnostic",
                        "subject_id": None, "source_document_id": canonical_id,
                        "review_status": "unreviewed", "payload_hash": record_hash,
                        "payload": record_payload})
    manifest["resolved_document_ids"] = resolved
    manifest["evidence_record_ids"] = [record["record_id"] for record in records]
    manifest["input_fingerprint"] = input_fingerprint
    manifest_hash = _sha(_json(manifest).encode("utf-8"))
    manifest["manifest_sha256"] = manifest_hash
    output_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if output_exists:
        existing_manifest = output_dir / "legacy-ocr-bridge-manifest.json"
        if not existing_manifest.is_file() or existing_manifest.read_bytes() != output_bytes:
            raise FileExistsError("Existing bridge output differs; refusing overwrite")
    if not apply:
        return {"status": "would_register", "apply": False, "database_path": str(database_path),
                "manifest": manifest, "manifest_sha256": manifest_hash}
    if expected_preview_sha256 != manifest_hash:
        raise ValueError("Apply requires --expected-preview-sha256 matching the current preview")

    # Stage the generated manifest outside the repository before the atomic DB transaction.
    if not output_dir.parent.is_dir():
        raise FileNotFoundError("Bridge output parent directory must exist")
    if output_exists:
        staging = None
    else:
        staging = Path(tempfile.mkdtemp(prefix=".legacy-ocr-bridge-", dir=output_dir.parent))
    try:
        manifest_path = output_dir / "legacy-ocr-bridge-manifest.json" if output_exists else staging / "legacy-ocr-bridge-manifest.json"
        if not output_exists:
            manifest_path.write_bytes(output_bytes)
        db = sqlite3.connect(database_path)
        moved_output = False
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            new_docs = []
            for item in originals:
                doc_id = resolved[item["document_id"]]
                existing = db.execute("SELECT payload_json FROM source_documents WHERE document_id=?", (doc_id,)).fetchone()
                if existing:
                    payload = json.loads(existing[0])
                    if (payload.get("source_id") != source_id or payload.get("local_path") != item["original_path"]
                            or payload.get("content_hash") != item["original_sha256"]):
                        raise ValueError("Existing SourceDocument differs from verified original")
                    continue
                media = item["media_type"]
                document = SourceDocument(document_id=doc_id, source_id=source_id, title=item["title"],
                    access_date=item["access_date"], media_type=media, local_path=item["original_path"],
                    content_hash=item["original_sha256"], metadata={
                        "registration_method": "legacy_ocr_bridge", "capture_status": "original_available",
                        "source_sidecar_path": item["sidecar_path"], "source_sidecar_sha256": item["sidecar_sha256"],
                        "sidecar_document_id": item["document_id"], "archival_reference": archival_reference,
                        "review_status": "unreviewed", "claim_eligible": False,
                        "machine_pass": False, "human_verified": False})
                reg_run = SearchRun(run_id="legacy-original-registration:" + doc_id,
                    timestamp=access_date, input_file=item["sidecar_path"], source_ids=[source_id],
                    parameters={"operation": "legacy-original-registration"},
                    metadata={"sidecar_sha256": item["sidecar_sha256"], "original_sha256": item["original_sha256"]})
                encoded = _json(asdict(document))
                db.execute("INSERT INTO search_runs VALUES (?,?,?,?,?,?,?)", (
                    reg_run.run_id, reg_run.timestamp, reg_run.input_file, _json(reg_run.source_ids),
                    _json(reg_run.parameters), _json(reg_run.metadata), _json(asdict(reg_run))))
                db.execute("INSERT INTO source_documents VALUES (?,?,?,?,?,?,?,?,?)", (
                    doc_id, reg_run.run_id, source_id, document.title, document.url, item["access_date"],
                    document.local_path, document.content_hash, encoded))
                new_docs.append(doc_id)
            old_batch = db.execute("SELECT payload_hash FROM evidence_import_batches WHERE import_batch_id=?",
                                   (batch_id,)).fetchone()
            if old_batch and old_batch[0] != manifest_hash:
                raise ValueError("Legacy OCR bridge batch collision")
            if not old_batch:
                bridge_run = SearchRun(run_id=run_id, timestamp=access_date, input_file=str(output_dir / "legacy-ocr-bridge-manifest.json"),
                    source_ids=[source_id], parameters={"operation": "legacy-ocr-diagnostic-bridge"},
                    metadata={"manifest_sha256": manifest_hash, "artifact_count": len(records)})
                db.execute("INSERT INTO search_runs VALUES (?,?,?,?,?,?,?)", (
                    bridge_run.run_id, bridge_run.timestamp, bridge_run.input_file, _json(bridge_run.source_ids),
                    _json(bridge_run.parameters), _json(bridge_run.metadata), _json(asdict(bridge_run))))
                db.execute("INSERT INTO evidence_import_batches VALUES (?,?,?,?,?,?,?)", (
                    batch_id, run_id, access_date, str(output_dir), len(records), manifest_hash,
                    _json({"@type": "EvidenceImportBatch", "import_batch_id": batch_id,
                           "source_run_id": run_id, "record_count": len(records), "payload_hash": manifest_hash,
                           "review_status": "unreviewed", "publication_status": "not_publishable_without_human_review"})))
            new_records = []
            for record in records:
                prior = db.execute("SELECT payload_hash FROM evidence_records WHERE record_id=?",
                                   (record["record_id"],)).fetchone()
                if prior:
                    if prior[0] != record["payload_hash"]:
                        raise ValueError("Legacy OCR diagnostic record collision")
                    continue
                db.execute("INSERT INTO evidence_records VALUES (?,?,?,?,?,?,?,?,?)", (
                    record["record_id"], batch_id, run_id, record["record_kind"], None,
                    record["source_document_id"], "unreviewed", record["payload_hash"], _json(record)))
                new_records.append(record["record_id"])
            # The manifest is durable before COMMIT while rollback can still remove it.
            if staging is not None:
                os.rename(staging, output_dir)
                moved_output = True
            db.commit()
        except BaseException:
            db.rollback()
            if moved_output and output_dir.exists():
                import shutil
                shutil.rmtree(output_dir)
            raise
        finally:
            db.close()
    except BaseException:
        if staging is not None and staging.exists():
            import shutil
            shutil.rmtree(staging)
        raise
    return {"status": "already_registered" if output_exists and not new_docs and not new_records else "registered",
            "apply": True, "database_path": str(database_path),
            "output_dir": str(output_dir), "manifest_path": str(output_dir / "legacy-ocr-bridge-manifest.json"),
            "manifest_sha256": manifest_hash, "source_document_count": len(originals),
            "new_source_document_ids": new_docs, "diagnostic_artifact_count": len(records),
            "new_diagnostic_record_ids": new_records,
            "incompatible_artifacts": incompatible,
            "machine_pass": False, "human_verified": False, "claim_eligible": False}
