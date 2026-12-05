"""Preserve an existing human decision with independently replayable dossier inputs."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from .bibliographic_dossier_storage import _write, audit_dossier, prepare_dossier
from .bibliographic_review_decision import load_bibliographic_decision, validate_bibliographic_receipt
from .bibliographic_review_handoff import _digest, review_handoff


def archive_decision(receipt_path: Path, directory: Path) -> dict:
    """Preserve receipt bytes and build a separate dossier without issuing a new decision."""
    raw = receipt_path.read_bytes()
    receipt = json.loads(raw)
    validate_bibliographic_receipt(receipt)
    checked, original_handoff = load_bibliographic_decision(receipt_path)
    if checked != receipt:
        raise ValueError("Decision changed before archival")
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    storage = prepare_dossier(receipt["manifest"], directory / "inputs")
    if receipt_path.read_bytes() != raw:
        raise ValueError("Decision changed during archival")
    if original_handoff["handoff_sha256"] != receipt["handoff_sha256"]:
        raise ValueError("Archival requires an original decision receipt")
    original = directory / "original-decision.json"
    # The receipt is preserved byte-for-byte, including whitespace and original paths.
    with original.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    archive = {"type": "BibliographicDecisionArchive", "schema_version": 1,
               "original_receipt_path": str(original),
               "original_receipt_sha256": hashlib.sha256(raw).hexdigest(),
               "decision_receipt_sha256": receipt["receipt_sha256"],
               "manifest_path": storage["manifest_path"],
               "inventory_sha256": storage["inventory_sha256"],
               "source_document_id": None, "review_status": "unreviewed",
               "claim_eligible": False, "network_used": False}
    archive["archive_sha256"] = _digest(archive)
    _write(directory / "decision-archive.json", archive)
    return audit_decision_archive(directory / "decision-archive.json")


def _original_paths(value: object, mapping: dict[str, str]) -> object:
    """Restore only the exact copied paths when checking the original handoff digest."""
    if isinstance(value, dict):
        return {key: _original_paths(item, mapping) for key, item in value.items()}
    if isinstance(value, list):
        return [_original_paths(item, mapping) for item in value]
    if isinstance(value, str):
        return mapping.get(value, value)
    return value


def read_decision_archive(path: Path) -> dict:
    """Validate the archive envelope without following its stored input paths."""
    archive = json.loads(path.read_bytes())
    expected = {"type", "schema_version", "original_receipt_path", "original_receipt_sha256",
                "decision_receipt_sha256", "manifest_path", "inventory_sha256", "archive_sha256",
                "source_document_id", "review_status", "claim_eligible", "network_used"}
    if (not isinstance(archive, dict) or set(archive) - {"restored_from_archive_sha256"} != expected
            or archive["type"] != "BibliographicDecisionArchive" or archive["schema_version"] != 1
            or archive["archive_sha256"] != _digest({k: v for k, v in archive.items() if k != "archive_sha256"})
            or archive["source_document_id"] is not None or archive["review_status"] != "unreviewed"
            or archive["claim_eligible"] is not False or archive["network_used"] is not False):
        raise ValueError("Invalid bibliographic decision archive")
    for field in ("original_receipt_sha256", "decision_receipt_sha256", "inventory_sha256", "archive_sha256"):
        if not isinstance(archive[field], str) or len(archive[field]) != 64:
            raise ValueError("Invalid decision archive digest")
    if "restored_from_archive_sha256" in archive:
        value = archive["restored_from_archive_sha256"]
        if not isinstance(value, str) or len(value) != 64:
            raise ValueError("Invalid restoration provenance digest")
    return archive


def load_decision_archive(path: Path) -> tuple[dict, dict, dict, dict]:
    """Check receipt bytes, archived dependencies and the original decision's exact binding."""
    path = path.resolve()
    archive = read_decision_archive(path)
    original = Path(archive["original_receipt_path"]).resolve()
    manifest_path = Path(archive["manifest_path"]).resolve()
    if not original.is_relative_to(path.parent) or not manifest_path.is_relative_to(path.parent):
        raise ValueError("Archive dependencies must be inside the archive directory")
    raw = original.read_bytes()
    if hashlib.sha256(raw).hexdigest() != archive["original_receipt_sha256"]:
        raise ValueError("Archived original decision bytes changed")
    receipt = json.loads(raw)
    validate_bibliographic_receipt(receipt)
    if receipt["receipt_sha256"] != archive["decision_receipt_sha256"]:
        raise ValueError("Archived decision digest mismatch")
    audit_dossier(manifest_path, expected_digest=archive["inventory_sha256"])
    inventory = json.loads((manifest_path.parent / "inventory.json").read_bytes())
    handoff = verified_archive_handoff(receipt, inventory, manifest_path)
    manifest = json.loads(manifest_path.read_bytes())
    provenance = {"archive_sha256": archive["archive_sha256"],
                  "original_receipt_path": str(original),
                  "original_receipt_sha256": archive["original_receipt_sha256"],
                  "effective_handoff_sha256": handoff["handoff_sha256"]}
    if "restored_from_archive_sha256" in archive:
        provenance["restored_from_archive_sha256"] = archive["restored_from_archive_sha256"]
    return receipt, handoff, manifest, provenance


def verified_archive_handoff(receipt: dict, inventory: dict, manifest_path: Path) -> dict:
    """Replay the semantic binding using only copied dependency paths."""
    if (inventory["original_manifest_sha256"] != _digest(receipt["manifest"])
            or inventory["original_handoff_sha256"] != receipt["handoff_sha256"]):
        raise ValueError("Archived dossier does not bind to the original decision")
    manifest = json.loads(manifest_path.read_bytes())
    handoff = review_handoff(manifest)
    mapping = {str((manifest_path.parent / row["path"]).resolve()): row["original_path"]
               for row in inventory["files"]}
    restored = _original_paths({k: v for k, v in handoff.items() if k != "handoff_sha256"}, mapping)
    if _digest(restored) != receipt["handoff_sha256"]:
        raise ValueError("Archived handoff differs from the original decision beyond input paths")
    return handoff


def audit_decision_archive(path: Path) -> dict:
    receipt, handoff, _manifest, provenance = load_decision_archive(path)
    return {"type": "BibliographicDecisionArchiveAudit", "status": "verified",
            "archive_path": str(path.resolve()), "decision": receipt["decision"],
            "receipt_sha256": receipt["receipt_sha256"],
            "approval_id": "bibliographic-decision:" + receipt["receipt_sha256"],
            "original_handoff_sha256": receipt["handoff_sha256"],
            "original_sha256": handoff["original_sha256"], **provenance,
            "review_status": "unreviewed", "claim_eligible": False, "network_used": False}
