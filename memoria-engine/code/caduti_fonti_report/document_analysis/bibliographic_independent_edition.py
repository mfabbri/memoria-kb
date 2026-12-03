"""Inspect an explicitly supplied independent edition record without promoting it."""

from __future__ import annotations

import hashlib
from pathlib import Path

from .bibliographic_z3950_inspect import _sections


def inspect_independent_edition_record(manifest: dict) -> dict:
    if not isinstance(manifest, dict):
        raise ValueError("Independent record manifest must be an object")
    required = ("source_id", "source_record_id", "source_url", "record_path", "expected_sha256")
    if any(not isinstance(manifest.get(key), str) or not manifest[key].strip() for key in required):
        raise ValueError("Independent record needs source, record ID, URL, path and digest")
    path = Path(manifest["record_path"]).resolve()
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != manifest["expected_sha256"]:
        raise ValueError("Independent record digest mismatch")
    fields = _sections(raw.decode("utf-8-sig"))
    if not fields.get("title"):
        raise ValueError("Independent record needs an attributed title field")
    return {"type": "IndependentEditionRecordInspection",
            "source_id": manifest["source_id"], "source_record_id": manifest["source_record_id"],
            "source_url": manifest["source_url"], "record_path": str(path),
            "record_sha256": digest, "fields": fields,
            "provenance": {"method": "supplied_record_exact_digest", "record_path": str(path),
                           "record_sha256": digest, "source_url": manifest["source_url"]},
            "confidence": "unassessed",
            "edition_identity_status": "unreviewed", "publication_scope_status": "undetermined",
            "source_document_id": None, "review_status": "unreviewed", "claim_eligible": False,
            "network_used": False}
