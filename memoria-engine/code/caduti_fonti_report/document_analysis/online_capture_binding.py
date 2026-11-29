"""Bind one saved online acquisition to its report and immutable local files."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

from caduti_fonti_report.models import SourceDocument


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _local_path(value: Any, base: Path) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Acquisition requires an explicit local file path.")
    path = Path(value)
    resolved = (path if path.is_absolute() else base / path).resolve(strict=True)
    if not resolved.is_file():
        raise ValueError("Acquisition path must identify a regular file.")
    return resolved


def _object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"Expected {name} object in acquisition report.")
    return value


def _list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"Expected {name} list in acquisition report.")
    return value


def _sidecar(raw: bytes) -> dict[str, Any]:
    try:
        return _object(yaml.safe_load(raw), "acquisition sidecar")
    except yaml.YAMLError as exc:
        raise ValueError("Acquisition sidecar is invalid YAML.") from exc


def load_online_text_capture(*, source_report: Path, profile_id: str, document_id: str) -> SourceDocument:
    """Validate an explicitly selected text capture; no catalog writes."""
    if not profile_id or not document_id:
        raise ValueError("profile_id and document_id are required for captured registration.")
    report_path = source_report.resolve(strict=True)
    report_raw = report_path.read_bytes()
    report = _object(json.loads(report_raw), "source report")
    if report.get("input_mode") != "person_profiles_jsonld":
        raise ValueError("Expected a saved person_profiles_jsonld acquisition report.")
    profiles = [_object(value, "profile") for value in _list(report.get("profiles"), "profiles")]
    matches = [value for value in profiles if value.get("profile_id") == profile_id]
    if len(matches) != 1:
        raise ValueError("Selected profile must occur exactly once in the report.")
    summary = _object(report.get("acquired_documents_summary"), "acquisition summary")
    summary_matches = [value for value in _list(summary.get("items"), "acquisition items")
                       if isinstance(value, dict) and value.get("source_document_id") == document_id]
    if len(summary_matches) != 1:
        raise ValueError("Selected text ID must occur exactly once in acquisition summary.")
    report_item = summary_matches[0]
    found: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for entry_value in _list(matches[0].get("results"), "profile results"):
        entry = _object(entry_value, "profile result")
        if entry.get("profile_id") != profile_id:
            raise ValueError("Result profile reference differs from selected profile.")
        documents = [_object(value, "source document") for value in _list(entry.get("documents"), "result documents")]
        acquired = [_object(value, "acquired document") for value in _list(entry.get("acquired_documents"), "result acquisitions")]
        for document in documents:
            if document.get("document_id") == document_id:
                items = [item for item in acquired if item.get("source_document_id") == document_id]
                if len(items) != 1:
                    raise ValueError("Selected document must have one acquisition in its report result.")
                found.append((document, items[0]))
    if len(found) != 1 or found[0][1] != report_item:
        raise ValueError("Selected document/acquisition binding is ambiguous or inconsistent.")
    document, acquired = found[0]
    if acquired.get("status") != "acquired" or acquired.get("claim_eligible") is not True:
        raise ValueError("Selected ID is not an acquired claim-eligible text detail.")
    source_id = document.get("source_id")
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("Selected online detail has no source ID.")
    url = document.get("url")
    parsed = urlparse(url if isinstance(url, str) else "")
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Selected online detail URL must be HTTPS.")
    try:
        date.fromisoformat(document.get("access_date"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Selected online detail has an invalid access date.") from exc
    for key, expected in (("source_document_id", document_id), ("source_id", source_id),
                          ("title", document.get("title")), ("url", document.get("url")),
                          ("profile_id", profile_id)):
        if acquired.get(key) != expected:
            raise ValueError(f"Acquisition {key} differs from the selected document.")
    selection = _object(report.get("source_selection"), "source selection")
    selected_sources = selection.get("selected_source_ids")
    if not isinstance(selected_sources, list) or source_id not in selected_sources:
        raise ValueError("Document source is outside the report's selected sources.")
    raw_text = document.get("raw_text")
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("Selected document has no report raw_text.")
    logical_text = raw_text.strip()
    logical_hash = _sha256(logical_text.encode("utf-8"))
    if acquired.get("content_hash") != logical_hash:
        raise ValueError("Acquisition logical text SHA-256 differs from report raw_text.")
    file_path = _local_path(acquired.get("file"), report_path.parent)
    sidecar_path = _local_path(acquired.get("sidecar"), report_path.parent)
    file_raw = file_path.read_bytes()
    serialized = logical_text + "\n"
    if file_raw not in (serialized.encode("utf-8"), serialized.replace("\n", "\r\n").encode("utf-8")):
        raise ValueError("Acquired text file differs from report serialization.")
    sidecar_raw = sidecar_path.read_bytes()
    sidecar = _sidecar(sidecar_raw)
    metadata = _object(sidecar.get("metadata"), "acquisition sidecar metadata")
    for key, expected in (("document_id", document_id), ("source_id", source_id),
                          ("title", document.get("title")), ("url", document.get("url")),
                          ("access_date", document.get("access_date"))):
        if sidecar.get(key) != expected or metadata.get(key) != expected:
            raise ValueError(f"Acquisition sidecar {key} differs from report.")
    if (_local_path(sidecar.get("file"), sidecar_path.parent) != file_path
            or metadata.get("profile_id") != profile_id
            or metadata.get("source_document_id") != document_id
            or metadata.get("source_url") != document.get("url")
            or metadata.get("content_hash") != logical_hash
            or metadata.get("document_type") != "online_detail_document"
            or metadata.get("provenance") != "online_source_acquisition"
            or metadata.get("claim_eligible") is not True
            or acquired.get("review_status") != "unreviewed"
            or metadata.get("review_status") != "unreviewed"):
        raise ValueError("Acquisition sidecar binding or review flags differ from report.")
    return SourceDocument(
        document_id=document_id, source_id=source_id, title=document["title"],
        url=document["url"], access_date=document["access_date"],
        media_type=metadata.get("media_type", "text/plain"),
        local_path=str(file_path), content_hash=logical_hash,
        metadata={
            "registration_method": "acquired_online_text",
            "capture_status": "detail_captured",
            "review_status": "unreviewed",
            "claim_eligible": True,
            "profile_id": profile_id,
            "source_registry_id": source_id,
            "content_hash_kind": "sha256_stripped_raw_text_utf8",
            "capture_file_sha256": _sha256(file_raw),
            "capture_sidecar_path": str(sidecar_path),
            "capture_sidecar_sha256": _sha256(sidecar_raw),
            "source_report_path": str(report_path),
            "source_report_sha256": _sha256(report_raw),
        },
    )


def load_online_image_capture(*, source_report: Path, profile_id: str, image_id: str) -> tuple[SourceDocument, SourceDocument]:
    """Validate an acquired image and return its text parent and image record."""
    report_path = source_report.resolve(strict=True)
    report_raw = report_path.read_bytes()
    report = _object(json.loads(report_raw), "source report")
    summary = _object(report.get("acquired_documents_summary"), "acquisition summary")
    parents = [_object(item, "acquisition item") for item in _list(summary.get("items"), "acquisition items")]
    matches = [(parent, image) for parent in parents
               for image in _list(parent.get("related_documents"), "related documents")
               if isinstance(image, dict) and image.get("source_document_id") == image_id]
    if len(matches) != 1:
        raise ValueError("Selected image ID must occur exactly once in acquisition summary.")
    parent_item, image_item = matches[0]
    parent_id = parent_item.get("source_document_id")
    if not isinstance(parent_id, str) or not parent_id or parent_id == image_id:
        raise ValueError("Acquired image has no distinct text parent ID.")
    parent = load_online_text_capture(source_report=report_path, profile_id=profile_id, document_id=parent_id)
    if (image_item.get("status") != "acquired"
            or image_item.get("parent_source_document_id") != parent_id
            or image_item.get("source_id") != parent.source_id
            or image_item.get("claim_eligible") is not False
            or image_item.get("review_status") != "unreviewed"):
        raise ValueError("Acquired image parent, source or review flags differ from report.")
    profiles = [_object(value, "profile") for value in _list(report.get("profiles"), "profiles")]
    selected = [value for value in profiles if value.get("profile_id") == profile_id]
    if len(selected) != 1:
        raise ValueError("Selected image profile must occur exactly once in report.")
    nested = [image for entry in _list(selected[0].get("results"), "profile results")
              if isinstance(entry, dict)
              for acquired in _list(entry.get("acquired_documents"), "result acquisitions")
              if isinstance(acquired, dict) and acquired.get("source_document_id") == parent_id
              for image in _list(acquired.get("related_documents"), "related documents")
              if isinstance(image, dict) and image.get("source_document_id") == image_id]
    if len(nested) != 1 or nested[0] != image_item:
        raise ValueError("Image/parent acquisition binding differs from profile result.")
    image_path = _local_path(image_item.get("file"), report_path.parent)
    sidecar_path = _local_path(image_item.get("sidecar"), report_path.parent)
    image_raw = image_path.read_bytes()
    image_hash = _sha256(image_raw)
    if image_item.get("content_hash") != image_hash:
        raise ValueError("Acquired image SHA-256 differs from report.")
    sidecar_raw = sidecar_path.read_bytes()
    sidecar = _sidecar(sidecar_raw)
    metadata = _object(sidecar.get("metadata"), "image sidecar metadata")
    image_url = image_item.get("url")
    parsed = urlparse(image_url if isinstance(image_url, str) else "")
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Acquired image URL must be HTTPS.")
    for key, expected in (("document_id", image_id), ("source_id", parent.source_id),
                          ("title", image_item.get("title")), ("url", image_item.get("url")),
                          ("access_date", parent.access_date)):
        if sidecar.get(key) != expected or metadata.get(key) != expected:
            raise ValueError(f"Acquired image sidecar {key} differs from report.")
    if (_local_path(sidecar.get("file"), sidecar_path.parent) != image_path
            or metadata.get("source_document_id") != parent_id
            or metadata.get("profile_id") != profile_id
            or metadata.get("source_url") != parent.url
            or metadata.get("content_hash") != image_hash
            or metadata.get("document_type") != "online_detail_image"
            or metadata.get("document_class") != "image_scan"
            or metadata.get("provenance") != "online_source_acquisition"
            or metadata.get("claim_eligible") is not False
            or metadata.get("review_status") != "unreviewed"
            or not isinstance(metadata.get("media_type"), str)
            or not metadata["media_type"].startswith("image/")):
        raise ValueError("Acquired image sidecar binding or eligibility differs from report.")
    image = SourceDocument(
        document_id=image_id, source_id=parent.source_id, title=image_item["title"],
        url=image_item["url"], access_date=parent.access_date,
        media_type=metadata["media_type"], local_path=str(image_path), content_hash=image_hash,
        metadata={
            "registration_method": "acquired_online_image",
            "capture_status": "image_captured",
            "review_status": "unreviewed",
            "claim_eligible": False,
            "document_class": "image_scan",
            "parent_source_document_id": parent_id,
            "profile_id": profile_id,
            "source_registry_id": parent.source_id,
            "content_hash_kind": "sha256_file_bytes",
            "capture_file_sha256": image_hash,
            "capture_sidecar_path": str(sidecar_path),
            "capture_sidecar_sha256": _sha256(sidecar_raw),
            "source_report_path": str(report_path),
            "source_report_sha256": _sha256(report_raw),
        },
    )
    return parent, image
