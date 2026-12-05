"""Verify transported archive bytes and restore a persistent working copy."""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path

from .bibliographic_decision_archive import (
    _original_paths,
    audit_decision_archive,
    read_decision_archive,
    verified_archive_handoff,
)
from .bibliographic_dossier_storage import _write
from .bibliographic_review_decision import validate_bibliographic_receipt
from .bibliographic_review_handoff import _digest


def _local_file(directory: Path, relative: str) -> Path:
    part = Path(relative)
    path = (directory / part).resolve()
    if part.is_absolute() or ".." in part.parts or not path.is_relative_to(directory):
        raise ValueError("Archive file path escapes its directory")
    return path


def _package(path: Path) -> tuple[dict, dict, dict, Path]:
    """Read only the transported package, with no access to the recorded root."""
    path = path.resolve()
    archive = read_decision_archive(path)
    recorded_root = Path(archive["original_receipt_path"]).parent
    if (Path(archive["original_receipt_path"]).name != "original-decision.json"
            or Path(archive["manifest_path"]) != recorded_root / "inputs" / "manifest.json"):
        raise ValueError("Unsupported archive layout")
    original = _local_file(path.parent, "original-decision.json")
    raw = original.read_bytes()
    if hashlib.sha256(raw).hexdigest() != archive["original_receipt_sha256"]:
        raise ValueError("Transported decision bytes changed")
    receipt = json.loads(raw)
    validate_bibliographic_receipt(receipt)
    if receipt["receipt_sha256"] != archive["decision_receipt_sha256"]:
        raise ValueError("Transported decision digest mismatch")
    inputs = (path.parent / "inputs").resolve()
    if not inputs.is_relative_to(path.parent):
        raise ValueError("Transported input directory escapes archive")
    inventory = json.loads(_local_file(inputs, "inventory.json").read_bytes())
    if (not isinstance(inventory, dict) or inventory.get("type") != "BibliographicDossierInventory"
            or inventory.get("schema_version") != 1
            or inventory.get("inventory_sha256") != archive["inventory_sha256"]
            or inventory.get("inventory_sha256") != _digest({
                k: v for k, v in inventory.items() if k != "inventory_sha256"})
            or inventory.get("original_manifest_sha256") != _digest(receipt["manifest"])
            or inventory.get("original_handoff_sha256") != receipt["handoff_sha256"]):
        raise ValueError("Transported inventory binding mismatch")
    manifest = json.loads(_local_file(inputs, "manifest.json").read_bytes())
    if manifest != inventory.get("manifest"):
        raise ValueError("Transported manifest changed")
    rows = inventory.get("files")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Transported inventory requires files")
    names = set()
    for row in rows:
        if (not isinstance(row, dict) or not isinstance(row.get("path"), str)
                or not isinstance(row.get("original_path"), str)
                or not isinstance(row.get("sha256"), str) or row["path"] in names):
            raise ValueError("Invalid transported file entry")
        names.add(row["path"])
        if hashlib.sha256(_local_file(inputs, row["path"]).read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("Transported file hash mismatch: " + row["path"])
    recorded_inputs = Path(archive["manifest_path"]).parent

    def included(value: str) -> Path:
        relative = Path(value).relative_to(recorded_inputs)
        if value != str(recorded_inputs / relative) or relative not in {Path(name) for name in names}:
            raise ValueError("Dossier dependency is absent from the transported inventory")
        return _local_file(inputs, str(relative))

    for key in ("draft_path", "page_evidence_path", "access_ledger_path", "dossier_path", "packet_path"):
        if key in manifest:
            included(manifest[key])
    draft = json.loads(included(manifest["draft_path"]).read_bytes())
    included(draft["local_path"])
    included(draft["catalog_snapshot_path"])
    if "independent_record_manifest" in manifest:
        included(manifest["independent_record_manifest"]["record_path"])
    if "z3950_comparison_manifest" in manifest:
        run = Path(manifest["z3950_comparison_manifest"]["run_dir"])
        if str(run) != manifest["z3950_comparison_manifest"]["run_dir"] or run != recorded_inputs / "sbn":
            raise ValueError("Transported SBN inputs must be inside the archive")
        for name in ("z3950-config.json", "z3950-report.json", "z3950-ledger.json"):
            included(str(run / name))
    return archive, inventory, receipt, inputs


def check_archive_package(path: Path) -> dict:
    archive, inventory, receipt, _inputs = _package(path)
    return {"type": "BibliographicArchivePackageCheck", "status": "storage_verified",
            "archive_path": str(path.resolve()), "archive_sha256": archive["archive_sha256"],
            "receipt_sha256": receipt["receipt_sha256"], "file_count": len(inventory["files"]),
            "review_status": "unreviewed", "claim_eligible": False, "network_used": False}


def restore_decision_archive(path: Path, directory: Path) -> dict:
    """Rebind verified copies to a new persistent root and replay the original decision."""
    archive, inventory, receipt, inputs = _package(path)
    directory = directory.resolve()
    output = directory / "decision-archive.json"
    if directory.exists():
        saved = read_decision_archive(output)
        if saved.get("restored_from_archive_sha256") != archive["archive_sha256"]:
            raise ValueError("Restore destination belongs to another archive")
        return audit_decision_archive(output)
    directory.mkdir(parents=True, exist_ok=False)
    target_inputs = directory / "inputs"
    target_inputs.mkdir()
    recorded_inputs = Path(archive["manifest_path"]).parent
    mapping = {str(recorded_inputs / row["path"]): str(target_inputs / row["path"])
               for row in inventory["files"]}
    mapping[str(recorded_inputs / "sbn")] = str(target_inputs / "sbn")
    prepared = copy.deepcopy(inventory)
    for row in prepared["files"]:
        source = _local_file(inputs, row["path"])
        target = _local_file(target_inputs, row["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Transported file changed during restore")
        if row["path"] == "draft.json":
            draft = _original_paths(json.loads(raw), mapping)
            _write(target, draft)
            row["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
        else:
            with target.open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
    prepared["manifest"] = _original_paths(prepared["manifest"], mapping)
    prepared["inventory_sha256"] = _digest({k: v for k, v in prepared.items() if k != "inventory_sha256"})
    _write(target_inputs / "manifest.json", prepared["manifest"])
    _write(target_inputs / "inventory.json", prepared)
    original = _local_file(path.resolve().parent, "original-decision.json").read_bytes()
    if hashlib.sha256(original).hexdigest() != archive["original_receipt_sha256"]:
        raise ValueError("Transported decision changed during restore")
    with (directory / "original-decision.json").open("xb") as stream:
        stream.write(original)
        stream.flush()
        os.fsync(stream.fileno())
    restored = dict(archive)
    restored.update(original_receipt_path=str(directory / "original-decision.json"),
                    manifest_path=str(target_inputs / "manifest.json"),
                    inventory_sha256=prepared["inventory_sha256"],
                    restored_from_archive_sha256=archive["archive_sha256"])
    restored["archive_sha256"] = _digest({k: v for k, v in restored.items() if k != "archive_sha256"})
    # Validate semantic bindings before publishing the new archive marker.
    from .bibliographic_dossier_storage import audit_dossier

    audit_dossier(target_inputs / "manifest.json", expected_digest=prepared["inventory_sha256"])
    verified_archive_handoff(receipt, prepared, target_inputs / "manifest.json")
    _write(output, restored)
    return audit_decision_archive(output)
