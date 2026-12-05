"""Persistent, byte-checked dependencies for a bibliographic review dossier."""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path

from .bibliographic_review_handoff import _digest, review_handoff


def _write(path: Path, value: dict) -> None:
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def prepare_dossier(manifest: dict, directory: Path) -> dict:
    """Copy explicit dependencies into a new directory before requesting a decision."""
    original_handoff = review_handoff(manifest)
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    files = []

    def preserve(source: str, name: str) -> str:
        source_path = Path(source).resolve()
        raw = source_path.read_bytes()
        target = directory / name
        with target.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        files.append({"path": name, "original_path": str(source_path),
                      "sha256": hashlib.sha256(raw).hexdigest()})
        return str(target)

    prepared = copy.deepcopy(manifest)
    for key in ("page_evidence_path", "access_ledger_path", "dossier_path", "packet_path"):
        if key in prepared:
            prepared[key] = preserve(prepared[key], key + ".json")
    draft = json.loads(Path(manifest["draft_path"]).read_bytes())
    draft["local_path"] = preserve(draft["local_path"], "asset" + Path(draft["local_path"]).suffix)
    draft["catalog_snapshot_path"] = preserve(draft["catalog_snapshot_path"], "catalog-snapshot.json")
    draft_path = directory / "draft.json"
    _write(draft_path, draft)
    files.append({"path": draft_path.name, "original_path": manifest["draft_path"],
                  "original_sha256": hashlib.sha256(Path(manifest["draft_path"]).read_bytes()).hexdigest(),
                  "sha256": hashlib.sha256(draft_path.read_bytes()).hexdigest()})
    prepared["draft_path"] = str(draft_path)
    if "independent_record_manifest" in prepared:
        record = prepared["independent_record_manifest"]
        record["record_path"] = preserve(record["record_path"], "independent-record.txt")
    if "z3950_comparison_manifest" in prepared:
        comparison = prepared["z3950_comparison_manifest"]
        run = Path(comparison["run_dir"])
        target = directory / "sbn"
        target.mkdir()
        for name in ("z3950-config.json", "z3950-report.json", "z3950-ledger.json"):
            preserve(str(run / name), "sbn/" + name)
        comparison["run_dir"] = str(target)
        comparison["publication_manifest"] = {
            key: value for key, value in prepared.items() if key != "z3950_comparison_manifest"}
    # Validate the copied asset and bindings using the ordinary domain consumers.
    review_handoff(prepared)
    if review_handoff(manifest)["handoff_sha256"] != original_handoff["handoff_sha256"]:
        raise ValueError("Dossier changed during persistent preparation")
    _write(directory / "manifest.json", prepared)
    inventory = {"type": "BibliographicDossierInventory", "schema_version": 1,
                 "original_manifest_sha256": _digest(manifest),
                 "original_handoff_sha256": original_handoff["handoff_sha256"],
                 "manifest": prepared, "files": files, "review_status": "unreviewed",
                 "claim_eligible": False, "network_used": False}
    inventory["inventory_sha256"] = _digest(inventory)
    # Completion marker is written last. Interrupted directories cannot pass audit.
    _write(directory / "inventory.json", inventory)
    return audit_dossier(directory / "manifest.json")


def audit_dossier(manifest_path: Path, *, expected_digest: str | None = None) -> dict:
    """Verify every preserved dependency, then recompute the domain handoff."""
    manifest_path = manifest_path.resolve()
    directory = manifest_path.parent
    inventory = json.loads((directory / "inventory.json").read_bytes())
    if not isinstance(inventory, dict) or not isinstance(inventory.get("files"), list) or not inventory["files"]:
        raise ValueError("Invalid persistent dossier inventory")
    digest = inventory.get("inventory_sha256")
    if (inventory.get("type") != "BibliographicDossierInventory"
            or inventory.get("schema_version") != 1
            or digest != _digest({k: v for k, v in inventory.items() if k != "inventory_sha256"})
            or expected_digest is not None and digest != expected_digest):
        raise ValueError("Persistent dossier inventory digest mismatch")
    manifest = json.loads(manifest_path.read_bytes())
    if manifest != inventory["manifest"]:
        raise ValueError("Persistent dossier manifest changed")
    for row in inventory["files"]:
        if (not isinstance(row, dict) or not isinstance(row.get("path"), str)
                or not isinstance(row.get("sha256"), str)):
            raise ValueError("Invalid persistent dossier file entry")
        path = (directory / row["path"]).resolve()
        if not path.is_relative_to(directory) or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("Persistent dossier file mismatch: " + row["path"])
    handoff = review_handoff(manifest)
    return {"type": "BibliographicDossierAudit", "status": "verified",
            "manifest_path": str(manifest_path), "inventory_sha256": digest,
            "file_count": len(inventory["files"]), "handoff_sha256": handoff["handoff_sha256"],
            "review_status": "unreviewed", "claim_eligible": False, "network_used": False}
