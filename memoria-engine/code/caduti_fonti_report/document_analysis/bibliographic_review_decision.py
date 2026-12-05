"""Guided human decisions bound to an existing bibliographic handoff."""

from __future__ import annotations

import copy
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .bibliographic_review_handoff import _digest, review_handoff


def _dated(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("Serve una data ISO 8601 con fuso orario.") from exc
    return parsed


def _approval(receipt: dict, handoff: dict) -> dict:
    request = dict(handoff["acquisition_request"])
    request.update(approved=receipt["decision"] == "authorize",
                   approval_id="bibliographic-decision:" + receipt["receipt_sha256"],
                   reviewer_id=receipt["reviewer_id"], decision_at=receipt["decision_at"],
                   expires_at=receipt["expires_at"],
                   unresolved_items_acknowledged=receipt["unresolved_items_acknowledged"])
    return request


def _publish(receipt: dict, output: Path) -> None:
    """Publish a complete new receipt without overwriting a concurrent decision."""
    _publish_bytes((json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode(), output)


def _publish_bytes(raw: bytes, output: Path) -> None:
    """Publish complete bytes exclusively, reusing the receipt publication contract."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        if os.name == "nt":
            os.rename(temporary, output)
        else:
            os.link(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


def validate_bibliographic_receipt(receipt: dict) -> None:
    """Check a decision's content and digest independently of its stored input paths."""
    if not isinstance(receipt, dict):
        raise ValueError("Invalid bibliographic decision receipt")
    expected_keys = {"type", "schema_version", "manifest", "handoff_sha256", "decision",
                     "reviewer_id", "reviewer_identity_authenticated", "note", "decision_at",
                     "expires_at", "unresolved_items_acknowledged", "authorized_scope",
                     "source_document_id", "review_status", "claim_eligible", "receipt_sha256"}
    if (set(receipt) - {"dossier_storage"} != expected_keys or receipt.get("type") != "BibliographicReviewDecisionReceipt"
            or receipt.get("schema_version") != 1 or receipt.get("decision") not in {"authorize", "defer"}
            or receipt.get("receipt_sha256") != _digest({k: v for k, v in receipt.items() if k != "receipt_sha256"})
            or receipt.get("source_document_id") is not None or receipt.get("claim_eligible") is not False
            or receipt.get("review_status") != "unreviewed" or receipt.get("reviewer_identity_authenticated") is not False
            or receipt.get("authorized_scope") != "register_unreviewed_source_document"):
        raise ValueError("Invalid bibliographic decision receipt or digest")
    for field in ("reviewer_id", "note"):
        if not isinstance(receipt.get(field), str) or not receipt[field].strip():
            raise ValueError("Decision requires reviewer and explanatory note")
    decided = _dated(receipt["decision_at"])
    if decided > datetime.now(UTC):
        raise ValueError("Decision date is in the future")
    if receipt["decision"] == "authorize":
        if receipt["unresolved_items_acknowledged"] is not True or _dated(receipt["expires_at"]) <= decided:
            raise ValueError("Invalid authorization scope or expiry")
    elif receipt["expires_at"] is not None or receipt["unresolved_items_acknowledged"] is not False:
        raise ValueError("A deferred decision cannot authorize acquisition")


def _load_decision_context(path: Path) -> tuple[dict, dict, dict, dict]:
    receipt = json.loads(path.read_bytes())
    if isinstance(receipt, dict) and receipt.get("type") == "BibliographicDecisionArchive":
        from .bibliographic_decision_archive import load_decision_archive

        return load_decision_archive(path)
    validate_bibliographic_receipt(receipt)
    if "dossier_storage" in receipt:
        from .bibliographic_dossier_storage import audit_dossier

        storage = receipt["dossier_storage"]
        if (not isinstance(storage, dict) or set(storage) != {"manifest_path", "inventory_sha256"}
                or not isinstance(storage["manifest_path"], str)
                or not isinstance(storage["inventory_sha256"], str) or len(storage["inventory_sha256"]) != 64):
            raise ValueError("Invalid persistent dossier binding")
        audit = audit_dossier(Path(storage["manifest_path"]), expected_digest=storage["inventory_sha256"])
        saved = json.loads(Path(audit["manifest_path"]).read_bytes())
        if saved != receipt["manifest"]:
            raise ValueError("Receipt does not bind to the persistent dossier manifest")
    handoff = review_handoff(receipt["manifest"])
    if handoff["handoff_sha256"] != receipt["handoff_sha256"]:
        raise ValueError("Bibliographic dossier changed since the decision")
    return receipt, handoff, receipt["manifest"], {}


def load_bibliographic_decision(path: Path) -> tuple[dict, dict]:
    """Revalidate an original receipt or an archive using its preserved inputs."""
    receipt, handoff, _manifest, _archive = _load_decision_context(path)
    return receipt, handoff


def _checked_preflight(path: Path) -> tuple[dict, dict]:
    from .bibliographic_review_handoff import review_preflight

    receipt, handoff, manifest, archive = _load_decision_context(path)
    approval = _approval(receipt, handoff)
    result = review_preflight({"manifest": manifest, "approval": approval})
    if receipt["decision"] == "defer":
        result.update(status="blocked", reasons=["decision_deferred"])
    result["decision"] = receipt["decision"]
    result["reviewer_note"] = receipt["note"]
    result["decision_receipt"] = {"path": str(path.resolve()), "receipt_sha256": receipt["receipt_sha256"],
                                  "handoff_sha256": receipt["handoff_sha256"],
                                  "reviewer_id": receipt["reviewer_id"],
                                  "reviewer_identity_authenticated": False}
    if archive:
        result["decision_receipt"].update(archive)
    return approval, result


def preflight_bibliographic_decision(path: Path) -> dict:
    """Expose a deferral or validate authorization for the existing preview path."""
    return _checked_preflight(path)[1]


def preview_bibliographic_decision(path: Path, database: Path, run_dir: Path) -> dict:
    """Preview the exact approved PDF through existing acquisition validation."""
    return acquire_bibliographic_decision(path, database, run_dir)


def acquire_bibliographic_decision(path: Path, database: Path, run_dir: Path, *, apply: bool = False) -> dict:
    """Reuse a checked human authorization for explicit PDF preview or apply."""
    from .bibliographic_acquisition import acquire_pdf

    approval, preflight = _checked_preflight(path)
    if preflight["status"] != "ready_for_preview":
        raise ValueError("Bibliographic decision blocks acquisition: " + ", ".join(preflight["reasons"]))
    result = acquire_pdf(approval, database, run_dir, apply=apply)
    result.update(preflight=preflight, decision_receipt=preflight["decision_receipt"], applied=apply)
    return result


def run_bibliographic_review_wizard(manifest: dict, output: Path, *, input_fn=input, output_fn=print) -> dict:
    """Collect a declared reviewer's explicit decision, checking sources again at confirmation."""
    if output.exists():
        raise ValueError("Decision output already exists; choose a new receipt path")
    from .bibliographic_dossier_storage import audit_dossier, prepare_dossier

    original_manifest = copy.deepcopy(manifest)
    original_digest = review_handoff(original_manifest)["handoff_sha256"]
    storage = prepare_dossier(manifest, output.with_name(output.stem + ".inputs-" + uuid4().hex))
    manifest = json.loads(Path(storage["manifest_path"]).read_bytes())
    handoff = review_handoff(manifest)
    request = handoff["acquisition_request"]
    output_fn("Dossier bibliografico " + handoff["handoff_sha256"])
    output_fn("Asset e ambito della decisione")
    output_fn(json.dumps(request, ensure_ascii=False, indent=2))
    for key in ("independent_edition_records", "supplied_independent_record"):
        if key in handoff:
            output_fn(json.dumps(handoff[key], ensure_ascii=False, indent=2))
    output_fn("La decisione riguarda l'acquisizione dell'asset indicato. Completezza editoriale e contenuti restano da revisionare.")
    output_fn("Il revisore e dichiarato e non autenticato.")
    try:
        choice = input_fn("[r] rinvia, [a] autorizza acquisizione dell'asset, [q] annulla: ").strip().lower()
        if choice == "q":
            return {"status": "cancelled", "receipt": None, "applied": False}
        if choice not in {"a", "r"}:
            raise ValueError("Scelta richiesta: r, a oppure q")
        reviewer = input_fn("Identificativo del revisore: ").strip()
        note = input_fn("Motivazione e lacune da approfondire: ").strip()
        if not reviewer or not note:
            raise ValueError("Revisore e motivazione sono obbligatori")
        expires = None
        acknowledged = False
        if choice == "a":
            acknowledged = input_fn("Presa d'atto delle lacune elencate [si/no]: ").strip().lower() == "si"
            if not acknowledged:
                return {"status": "cancelled", "receipt": None, "applied": False}
            expires = input_fn("Scadenza autorizzazione ISO 8601 con fuso orario: ").strip()
            if _dated(expires) <= datetime.now(UTC):
                raise ValueError("L'autorizzazione richiede una scadenza futura")
        output_fn(json.dumps({"decision": "authorize" if choice == "a" else "defer", "reviewer_id": reviewer,
                              "note": note, "asset_id": request["asset_id"], "original_sha256": request["expected_sha256"],
                              "authorized_scope": request["authorized_scope"], "expires_at": expires},
                             ensure_ascii=False, indent=2))
        if input_fn("Scrivi CONFERMO per salvare la decisione: ").strip() != "CONFERMO":
            return {"status": "cancelled", "receipt": None, "applied": False}
    except (EOFError, KeyboardInterrupt):
        return {"status": "cancelled", "receipt": None, "applied": False}
    if (review_handoff(original_manifest)["handoff_sha256"] != original_digest
            or review_handoff(manifest)["handoff_sha256"] != handoff["handoff_sha256"]):
        raise ValueError("Bibliographic dossier changed before confirmation")
    audit_dossier(Path(storage["manifest_path"]), expected_digest=storage["inventory_sha256"])
    now = datetime.now(UTC)
    if expires is not None and _dated(expires) <= now:
        raise ValueError("Authorization expired before confirmation")
    receipt = {"type": "BibliographicReviewDecisionReceipt", "schema_version": 1,
               "manifest": manifest, "handoff_sha256": handoff["handoff_sha256"],
               "decision": "authorize" if choice == "a" else "defer", "reviewer_id": reviewer,
               "reviewer_identity_authenticated": False, "note": note, "decision_at": now.isoformat(),
               "expires_at": expires, "unresolved_items_acknowledged": acknowledged,
               "authorized_scope": request["authorized_scope"], "source_document_id": None,
               "review_status": "unreviewed", "claim_eligible": False,
               "dossier_storage": {"manifest_path": storage["manifest_path"],
                                   "inventory_sha256": storage["inventory_sha256"]}}
    receipt["receipt_sha256"] = _digest(receipt)
    _publish(receipt, output)
    return {"status": "saved", "decision": receipt["decision"], "receipt": str(output.resolve()),
            "receipt_sha256": receipt["receipt_sha256"], "applied": False}
