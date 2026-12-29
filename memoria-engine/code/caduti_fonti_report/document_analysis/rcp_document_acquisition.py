"""One-budget RCP bridge from a registry-authorized consultation to local retrieval."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from caduti_fonti_report.source_consultation import run_consultation, validate_plan

from . import local_corpus
from .online_source_registration import register_public_consultation_capture
from .text_extraction import extract_document_text


def document_identity(source_id: str, url: str) -> str:
    digest = hashlib.sha256((source_id + "\n" + url).encode("utf-8")).hexdigest()[:32]
    return "rcp-online-" + digest


def recover_public_document(payload: dict[str, Any], *, data_root: Path, evidence_store: Path,
                            index: Path, campaign_id: str) -> dict[str, Any]:
    """Verify a completed capture and its current index without dispatch or writes."""
    source_id, url = payload["source_id"], payload["url"]
    document_id = document_identity(source_id, url)
    root = Path(data_root).expanduser().resolve(strict=True)
    database = Path(evidence_store).expanduser().resolve(strict=True)
    index = Path(index).expanduser().resolve(strict=True)
    receipt_path = root / "risultati" / "rcp-document-acquisitions" / (document_id + ".receipt.json")
    if not receipt_path.is_file():
        raise ValueError("Completed document acquisition receipt is missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    capture = Path(str(receipt.get("capture_path", ""))).resolve(strict=True)
    sidecar = Path(str(receipt.get("capture_sidecar_path", ""))).resolve(strict=True)
    processed = Path(str(receipt.get("processed_text_path", ""))).resolve(strict=True)
    consultation_ledger = Path(str(receipt.get("consultation_ledger", ""))).resolve(strict=True)
    expected = {"type": "RcpDocumentAcquisitionReceipt", "campaign_id": campaign_id,
                "source_id": source_id, "url": url, "source_document_id": document_id,
                "index_reference": str(index), "evidence_store": str(database)}
    if (not isinstance(receipt, dict) or any(receipt.get(key) != value for key, value in expected.items())
            or any(not path.is_relative_to(root) for path in (capture, sidecar, processed, consultation_ledger))
            or hashlib.sha256(capture.read_bytes()).hexdigest() != receipt.get("capture_sha256")
            or hashlib.sha256(sidecar.read_bytes()).hexdigest() != receipt.get("capture_sidecar_sha256")
            or hashlib.sha256(processed.read_bytes()).hexdigest() != receipt.get("processed_text_sha256")
            or hashlib.sha256(consultation_ledger.read_bytes()).hexdigest() != receipt.get("consultation_ledger_sha256")):
        raise ValueError("Persisted document receipt or artifact binding is incoherent")
    from .research_integration import retrieve_document_context

    stored = retrieve_document_context(database, document_id)
    if (stored.get("status") != "READY"
            or stored.get("source_document", {}).get("content_hash") != receipt.get("capture_sha256")):
        raise ValueError("Registered SourceDocument differs from the persisted capture")
    inventory = local_corpus.inventory(index, limit=1, offset=0)
    if not isinstance(inventory.get("fingerprint"), str):
        raise ValueError("Bound corpus index fingerprint is unavailable")
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        indexed = db.execute("SELECT 1 FROM pages WHERE document_id=? LIMIT 1", (document_id,)).fetchone()
    if not indexed:
        raise ValueError("Acquired SourceDocument is not present in the bound corpus index")
    return {"status": "completed", "document_id": document_id, "source_document_id": document_id,
            "source_id": source_id, "url": url, "capture_sha256": receipt["capture_sha256"],
            "processed_text_sha256": receipt["processed_text_sha256"],
            "index_reference": str(index), "index_fingerprint": receipt["index_fingerprint"],
            "current_index_fingerprint": inventory["fingerprint"], "receipt_path": str(receipt_path),
            "receipt_sha256": hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
            "consultation_ledger": str(consultation_ledger), "requests_used": 0,
            "cost_external": 0, "network_used": False, "recovered": True,
            "review_status": "unreviewed", "claim_eligible": False,
            "claim_promotion": False, "canonical_write_allowed": False}


def acquire_public_document(payload: dict[str, Any], *, data_root: Path, evidence_store: Path,
                            index: Path, campaign_id: str, authorization_ref: str,
                            source_registry: Path, consultation=None) -> dict[str, Any]:
    """Acquire, register, extract and index one already-authorized public text page."""
    source_id, url, title = payload["source_id"], payload["url"], payload["title"]
    consultation = consultation or run_consultation
    document_id = document_identity(source_id, url)
    root = Path(data_root).expanduser().resolve(strict=True)
    database = Path(evidence_store).expanduser().resolve(strict=True)
    index = Path(index).expanduser().resolve()
    if database == index or not database.is_file():
        raise ValueError("Bound Evidence Store and corpus index must be separate local files")
    raw_dir = root / "raw" / "rcp-public-consultation" / document_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    capture = raw_dir / "capture.html"
    sidecar = raw_dir / "capture.html.metadata.json"
    consultation_ledger = root / "risultati" / "rcp-document-acquisitions" / (document_id + ".consultation.json")
    consultation_ledger.parent.mkdir(parents=True, exist_ok=True)
    registry = yaml.safe_load(Path(source_registry).read_text(encoding="utf-8-sig"))
    enabled = registry.get("enabled_sources", []) if isinstance(registry, dict) else []
    sources = registry.get("sources", []) if isinstance(registry, dict) else []
    matching = [item for item in sources if isinstance(item, dict) and item.get("id") == source_id]
    if source_id not in enabled or len(matching) != 1:
        raise ValueError("Document source is not uniquely enabled in the bound registry")
    policy = matching[0].get("public_consultation")
    if not isinstance(policy, dict):
        raise ValueError("Document source consultation policy is unavailable")
    receipt_path = root / "risultati" / "rcp-document-acquisitions" / (document_id + ".receipt.json")
    if receipt_path.is_file():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        inventory = local_corpus.inventory(index, limit=1, offset=0)
        expected = {"campaign_id": campaign_id, "source_id": source_id, "url": url,
                    "source_document_id": document_id, "index_reference": str(index)}
        processed_path = Path(str(receipt.get("processed_text_path", ""))) if isinstance(receipt, dict) else Path()
        from .research_integration import retrieve_document_context
        stored_document = retrieve_document_context(database, document_id)
        if (not isinstance(receipt, dict) or any(receipt.get(key) != value for key, value in expected.items())
                or not capture.is_file() or hashlib.sha256(capture.read_bytes()).hexdigest() != receipt.get("capture_sha256")
                or not sidecar.is_file()
                or hashlib.sha256(sidecar.read_bytes()).hexdigest() != receipt.get("capture_sidecar_sha256")
                or not processed_path.is_file()
                or hashlib.sha256(processed_path.read_bytes()).hexdigest() != receipt.get("processed_text_sha256")
                or stored_document.get("status") != "READY"
                or stored_document.get("source_document", {}).get("content_hash") != receipt.get("capture_sha256")):
            raise ValueError("Persisted document acquisition receipt or index binding is incoherent")
        return {"status": "completed", "document_id": document_id, "source_document_id": document_id,
                "source_id": source_id, "url": url, "capture_sha256": receipt["capture_sha256"],
                "processed_text_sha256": receipt["processed_text_sha256"],
                "index_reference": str(index), "index_fingerprint": inventory.get("fingerprint"),
                "receipt_path": str(receipt_path),
                "receipt_sha256": hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
                "consultation_ledger": str(consultation_ledger), "requests_used": 0,
                "cost_external": 0, "network_used": False, "recovered": True,
                "review_status": "unreviewed", "claim_eligible": False,
                "claim_promotion": False, "canonical_write_allowed": False}
    plan = {"authorization": authorization_ref, "max_requests": 1, "allow_browser": False,
            "items": [{"source_id": source_id, "url": url, "transport": "http"}]}
    validate_plan(plan, {source_id: policy})
    result = consultation(plan, consultation_ledger, policies={source_id: policy}, capture_path=capture)
    items = result.get("results") if isinstance(result, dict) else None
    item = items[0] if isinstance(items, list) and len(items) == 1 else None
    if not isinstance(item, dict) or item.get("status") != "success" or not isinstance(item.get("content"), str):
        return {"status": "failed", "reason": "public_consultation_not_successful",
                "consultation_status": result.get("status") if isinstance(result, dict) else "invalid_result",
                "source_id": source_id, "url": url, "document_id": document_id,
                "consultation_ledger": str(consultation_ledger), "network_used": True,
                "claim_eligible": False, "canonical_write_allowed": False}
    if not capture.is_file() or hashlib.sha256(capture.read_bytes()).hexdigest() != item.get("content_sha256"):
        raise ValueError("Consultation capture is missing or differs from its receipt")
    if sidecar.is_file():
        prior_sidecar = json.loads(sidecar.read_text(encoding="utf-8"))
        if any(prior_sidecar.get(key) != value for key, value in
               (("document_id", document_id), ("source_document_id", document_id),
                ("source_id", source_id), ("title", title),
                ("url", url), ("file", str(capture)))):
            raise ValueError("Existing document sidecar has a different identity; refusing overwrite")
        access_date = prior_sidecar.get("access_date")
        if not isinstance(access_date, str) or not access_date:
            raise ValueError("Existing document sidecar has no access date")
    else:
        access_date = datetime.now(UTC).date().isoformat()
    metadata = {"source_document_id": document_id, "source_id": source_id, "title": title,
                "source_url": url, "raw_file": str(capture), "media_type": "text/html",
                "document_type": "public_online_document",
                "review_status": "unreviewed", "claim_eligible": False,
                "provenance": "rcp_public_consultation", "consultation_ledger": str(consultation_ledger),
                "consultation_content_sha256": item["content_sha256"]}
    sidecar_body = {"document_id": document_id, "source_document_id": document_id,
                    "source_id": source_id, "title": title, "url": url, "access_date": access_date,
                    "file": str(capture), "raw_file": str(capture),
                    "sha256": hashlib.sha256(capture.read_bytes()).hexdigest(), "metadata": metadata}
    encoded_sidecar = json.dumps(sidecar_body, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if sidecar.exists():
        if sidecar.read_text(encoding="utf-8") != encoded_sidecar:
            raise ValueError("Existing document sidecar differs; refusing overwrite")
    else:
        with sidecar.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded_sidecar)
            stream.flush()
    text_set = extract_document_text(metadata_dir=raw_dir, output_dir=root / "documenti_processati",
                                     raw_root_dir=root, metadata_paths=[sidecar])
    processed = text_set.get("documents", [])
    if len(processed) != 1 or processed[0].get("text_status") != "extracted":
        return {"status": "failed", "reason": "document_text_extraction_failed",
                "document_id": document_id, "extraction": text_set,
                "consultation_ledger": str(consultation_ledger), "network_used": True,
                "claim_eligible": False, "canonical_write_allowed": False}
    registered = register_public_consultation_capture(
        database_path=database, source_id=source_id, document_id=document_id, title=title, url=url,
        access_date=access_date, capture_path=capture, sources_registry=source_registry,
        timestamp=datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
    )
    indexed = local_corpus.update(root, index)
    inventory = local_corpus.inventory(index, limit=1, offset=0)
    receipt = {"type": "RcpDocumentAcquisitionReceipt", "campaign_id": campaign_id,
               "source_id": source_id, "url": url, "source_document_id": document_id,
               "title": title, "capture_path": str(capture), "capture_sha256": item["content_sha256"],
               "capture_sidecar_path": str(sidecar),
               "capture_sidecar_sha256": hashlib.sha256(sidecar.read_bytes()).hexdigest(),
               "processed_text_path": processed[0]["text_path"],
               "processed_text_sha256": hashlib.sha256(Path(processed[0]["text_path"]).read_bytes()).hexdigest(),
               "consultation_ledger": str(consultation_ledger),
               "consultation_ledger_sha256": hashlib.sha256(consultation_ledger.read_bytes()).hexdigest(),
               "evidence_store": str(database), "index_reference": str(index),
               "index_fingerprint": inventory.get("fingerprint"), "index_update": indexed,
               "registration_status": registered["status"], "request_count": result.get("requests_used"),
               "cost_external": 1, "review_status": "unreviewed", "claim_eligible": False,
               "claim_promotion": False, "canonical_write_allowed": False}
    receipt_encoded = json.dumps(receipt, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if receipt_path.exists():
        if receipt_path.read_text(encoding="utf-8") != receipt_encoded:
            raise ValueError("Existing RCP document receipt differs; refusing overwrite")
    else:
        with receipt_path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(receipt_encoded)
            stream.flush()
    return {"status": "completed", "document_id": document_id, "source_document_id": document_id,
            "source_id": source_id, "url": url, "capture_sha256": item["content_sha256"],
            "processed_text_sha256": receipt["processed_text_sha256"],
            "index_reference": str(index), "index_fingerprint": inventory.get("fingerprint"),
            "receipt_path": str(receipt_path), "receipt_sha256": hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
            "consultation_ledger": str(consultation_ledger), "requests_used": result.get("requests_used"),
            "cost_external": 1, "network_used": True, "review_status": "unreviewed",
            "claim_eligible": False, "claim_promotion": False, "canonical_write_allowed": False}
