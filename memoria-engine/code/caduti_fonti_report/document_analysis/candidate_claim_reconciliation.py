"""Read-only comparison of independently validated candidate claim inputs."""

from __future__ import annotations

import json
import tempfile
from collections import defaultdict
from pathlib import Path

from .bibliographic_citation_claims import _publish_identical
from .bibliographic_review_decision import _publish_bytes
from .candidate_evidence_claim_review import (
    _build_review_queue,
    _checked_reference,
    _digest,
    _json_bytes,
    _protect_catalog_output,
    _review_only_flags,
)
from .source_document_catalog import resolve_source_documents


def _absolute_path(value: object) -> Path:
    if not isinstance(value, str) or not value.strip() or not Path(value).is_absolute():
        raise ValueError("Reconciliation inputs require absolute file paths")
    return Path(value).resolve(strict=True)


def _transcription_comparisons(selections, queue, reference, database):
    """Bind each manual receipt to its own selected claim and capture chain."""
    from .document_transcription_review import load_reviewed_manual_transcription
    from .online_capture_binding import load_online_image_capture, load_online_text_capture
    from .online_capture_review_handoff import _require_registered_capture

    if not isinstance(selections, list) or not selections:
        raise ValueError("Select explicit transcription comparisons")
    result = []
    seen = set()
    for selection in selections:
        if (not isinstance(selection, dict) or set(selection) - {"capture"} !=
                {"claim_id", "transcription_receipt", "transcription_document_id"}):
            raise ValueError("Comparison requires claim ID, receipt and image ID")
        claim_id, image_id = selection["claim_id"], selection["transcription_document_id"]
        if not all(isinstance(v, str) and v.strip() for v in (claim_id, image_id)):
            raise ValueError("Comparison IDs must be explicit")
        matches = [item for item in queue["items"] if item["claim_id"] == claim_id]
        if len(matches) != 1 or matches[0].get("evidence_quote_status") != "exact_match":
            raise ValueError("Comparison requires an exactly verified claim in this input")
        item = matches[0]
        capture = selection.get("capture")
        if capture is None:
            report_ref = reference.get("source_report")
            _checked_reference(report_ref, "source report")
            capture_profile, capture_parent = item["profile_id"], item["source_document_id"]
        else:
            if (not isinstance(capture, dict) or set(capture) != {"source_report", "profile_id", "source_document_id"}
                    or not all(isinstance(v, str) and v.strip() for v in capture.values())):
                raise ValueError("Explicit capture requires report, profile and parent document")
            report_path = _absolute_path(capture["source_report"])
            report_ref = {"path": str(report_path), "sha256": _digest(report_path.read_bytes())}
            capture_profile, capture_parent = capture["profile_id"], capture["source_document_id"]
        report = Path(report_ref["path"])
        receipt_path = _absolute_path(selection["transcription_receipt"])
        key = (claim_id, image_id, receipt_path)
        if key in seen:
            raise ValueError("Duplicate transcription comparison")
        seen.add(key)
        parent = load_online_text_capture(source_report=report, profile_id=capture_profile,
                                          document_id=capture_parent)
        image_parent, image = load_online_image_capture(source_report=report, profile_id=capture_profile,
                                                        image_id=image_id)
        if image_parent != parent:
            raise ValueError("Transcription image belongs to another parent")
        parent_catalog = _require_registered_capture(database, parent)
        image_catalog = _require_registered_capture(database, image)
        if (parent_catalog["sha256"] != image_catalog["sha256"]
                or parent_catalog["sha256"] != queue["source_documents_catalog"]["sha256"]):
            raise ValueError("Catalog changed during transcription comparison")
        reviewed = load_reviewed_manual_transcription(receipt_path=receipt_path, document_id=image_id)
        if (reviewed["parent_source_document_id"] != parent.document_id
                or reviewed["source_report"] != report_ref
                or _digest(report.read_bytes()) != report_ref["sha256"]):
            raise ValueError("Transcription receipt belongs to another capture")
        result.append({"claim_id": claim_id, "profile_id": item["profile_id"],
                       "capture_profile_id": capture_profile, "source_document_id": parent.document_id,
                       "image_id": image_id, "identity_review_status": "unreviewed",
                       "source_report": report_ref, "receipt": reviewed["receipt"],
                       "manifest": reviewed["manifest"], "processed_text": reviewed["processed_text"],
                       "scope": reviewed["scope"], "coverage": reviewed["coverage"],
                       "text": reviewed["text"], "claim_eligible": False})
    return result


def _reconciliation(request_path: Path, database: Path) -> dict:
    raw = request_path.read_bytes()
    request = json.loads(raw)
    if not isinstance(request, dict) or set(request) != {"profile_ids", "inputs"}:
        raise ValueError("Reconciliation requires explicit profile_ids and inputs")
    profiles = request["profile_ids"]
    inputs = request["inputs"]
    if (not isinstance(profiles, list) or not profiles
            or any(not isinstance(value, str) or not value.strip() or value != value.strip() for value in profiles)
            or len(profiles) != len(set(profiles)) or not isinstance(inputs, list) or len(inputs) < 2):
        raise ValueError("Select distinct exact profile IDs and at least two candidate inputs")
    queues = []
    seen_paths = set()
    references = []
    for selected in inputs:
        if not isinstance(selected, dict) or set(selected) - {"quote_verification", "transcription_comparisons"} != {"claims_json"}:
            raise ValueError("Each input needs claims_json and optional quote verification or transcriptions")
        path = _absolute_path(selected["claims_json"])
        if path in seen_paths:
            raise ValueError("Select each candidate input once")
        seen_paths.add(path)
        quote_path = _absolute_path(selected["quote_verification"]) if "quote_verification" in selected else None
        queue = _build_review_queue(claims_json=path, source_documents_db=database,
                                    quote_verification_path=quote_path)
        candidate_raw = path.read_bytes()
        if _digest(candidate_raw) != queue["claims_input"]["sha256"]:
            raise ValueError("Candidate input changed during reconciliation")
        payload = json.loads(candidate_raw)
        reference = {"claims_input": queue["claims_input"]}
        if "source_report" in payload:
            _checked_reference(payload["source_report"], "source report")
            reference["source_report"] = payload["source_report"]
        if quote_path is not None:
            reference["quote_verification"] = queue["quote_verification"]
        if "transcription_comparisons" in selected:
            reference["transcription_comparisons"] = _transcription_comparisons(
                selected["transcription_comparisons"], queue, reference, database)
        references.append(reference)
        queues.append(queue)
    document_ids = {item["source_document_id"] for queue in queues for item in queue["items"]}
    catalog = resolve_source_documents(database, document_ids, include_metadata=True)
    sources = {row["document_id"]: row.get("source_id", "") for row in catalog["documents"]}
    catalog = {key: value for key, value in catalog.items() if key != "documents"}
    observations = {}
    excluded = 0
    found = set()
    for queue, reference in zip(queues, references, strict=True):
        if any(queue["source_documents_catalog"][key] != catalog[key]
               for key in ("path", "sha256", "database_sha256", "wal_sha256")):
            raise ValueError("SourceDocument catalog changed during reconciliation")
        for item in queue["items"]:
            if item["source_id"] != sources[item["source_document_id"]]:
                raise ValueError("Candidate source ID differs from its catalog document")
            if item["source_claim"].get("subject_id", item["profile_id"]) != item["profile_id"]:
                raise ValueError("Candidate subject ID differs from its explicit profile ID")
            if item["profile_id"] not in profiles:
                excluded += 1
                continue
            found.add(item["profile_id"])
            existing = observations.get(item["claim_id"])
            if existing is not None:
                if existing["item"] != item:
                    raise ValueError("Conflicting duplicate claim ID across candidate inputs")
                existing["input_references"].append(queue["claims_input"])
            else:
                observations[item["claim_id"]] = {"item": item, "input_references": [queue["claims_input"]]}
            for comparison in reference.get("transcription_comparisons", []):
                if comparison["claim_id"] == item["claim_id"]:
                    row = observations[item["claim_id"]].setdefault("transcription_comparisons", [])
                    if comparison not in row:
                        row.append(comparison)
    if found != set(profiles):
        raise ValueError("Every selected profile ID must occur exactly in the candidate inputs")
    grouped = defaultdict(list)
    for _claim_id, observation in sorted(observations.items()):
        item = observation["item"]
        grouped[(item["profile_id"], item["candidate"]["field"])].append(observation)
    groups = []
    for (profile, field), rows in sorted(grouped.items()):
        values = sorted({row["item"]["candidate"]["value"] for row in rows})
        status = "different_values"
        if len(rows) == 1:
            status = "single_candidate"
        elif len(values) == 1:
            status = "same_value"
        groups.append({"group_id": "candidate-comparison:" + _digest(_json_bytes([profile, field])),
                       "profile_id": profile, "field": field, "status": status, "values": values,
                       "observations": rows,
                       "source_document_count": len({row["item"]["source_document_id"] for row in rows}),
                       "source_count": len({row["item"]["source_id"] for row in rows}),
                       "source_independence": "unassessed", "identity_review_status": "unreviewed"})
    return {"@type": "CandidateClaimReconciliationPreview", "schema_version": "1.0",
            "request": {"path": str(request_path.resolve()), "sha256": _digest(raw)},
            "inputs": sorted(references, key=lambda row: row["claims_input"]["path"]),
            "profile_ids": sorted(profiles), "claim_count": len(observations), "group_count": len(groups),
            "excluded_claim_count": excluded, "groups": groups, "source_documents_catalog": catalog,
            "review_status": "unreviewed", "network_used": False,
            "warnings": ["candidate_values_require_human_review", "source_independence_unassessed",
                         "catalog_membership_does_not_validate_claim_content"], **_review_only_flags()}


def load_claim_reconciliation(path: Path, database: Path) -> tuple[dict, dict]:
    raw = path.read_bytes()
    payload = json.loads(raw)
    if not isinstance(payload, dict) or payload.get("@type") != "CandidateClaimReconciliationPreview":
        raise ValueError("Expected CandidateClaimReconciliationPreview")
    request_path, _raw = _checked_reference(payload.get("request"), "reconciliation request")
    expected = _reconciliation(request_path, database)
    if payload != expected:
        raise ValueError("Reconciliation differs from its current candidate inputs")
    return payload, {"path": str(path.resolve()), "sha256": _digest(raw)}


def _markdown(payload: dict) -> bytes:
    lines = ["# Confronto di claim candidati", "", "Stato unreviewed e identita da revisionare.", ""]
    for group in payload["groups"]:
        lines += [f"## {group['profile_id']} · {group['field']}", "", f"Esito lessicale {group['status']}.",
                  "Indipendenza delle fonti da verificare.", ""]
        for observation in group["observations"]:
            item = observation["item"]
            lines += [f"- Claim `{item['claim_id']}` con valore `{item['candidate']['value']}`",
                      f"- Fonte `{item['source_id']}` e documento `{item['source_document_id']}`", "",
                      item["evidence_span"] or item["context"], ""]
            for comparison in observation.get("transcription_comparisons", []):
                lines += [f"Trascrizione `{comparison['image_id']}` · {comparison['scope']} ({comparison['coverage']})",
                          comparison["text"], f"Receipt SHA-256: {comparison['receipt']['sha256']}", ""]
    return ("\n".join(lines) + "\n").encode("utf-8")


def prepare_claim_reconciliation(*, request_json: Path, database: Path, output_dir: Path) -> dict:
    payload = _reconciliation(request_json, database)
    raw_request = request_json.read_bytes()
    if _digest(raw_request) != payload["request"]["sha256"]:
        raise ValueError("Reconciliation request changed during preparation")
    output_dir = output_dir.resolve()
    _protect_catalog_output(output_dir, {"path": str(database.resolve())})
    allowed = {"reconciliation-request.json", "claim-reconciliation.json", "claim-reconciliation.md"}
    if output_dir.exists() and (not output_dir.is_dir() or any(p.name not in allowed for p in output_dir.iterdir())):
        raise ValueError("Reconciliation output must be new or an identical prior preparation")
    output_dir.mkdir(parents=True, exist_ok=True)
    request_copy = output_dir / "reconciliation-request.json"
    markdown_path = output_dir / "claim-reconciliation.md"
    for path, raw in ((request_copy, raw_request), (markdown_path, _markdown(payload))):
        try:
            _publish_bytes(raw, path)
        except FileExistsError:
            if path.read_bytes() != raw:
                raise ValueError("Reconciliation output contains different artifacts") from None
    payload["request"]["path"] = str(request_copy)
    _publish_identical(payload, output_dir / "claim-reconciliation.json")
    return payload


def prepare_guided_claim_reconciliation(*, profiles, candidates, comparisons, database, output_dir):
    """Build the same checked request from explicit CLI selections."""
    inputs = []
    by_path = {}
    for claims, quote in candidates:
        path = str(Path(claims).resolve(strict=True))
        if path in by_path:
            raise ValueError("Select each candidate input once")
        selected = {"claims_json": path}
        if quote != "-":
            selected["quote_verification"] = str(Path(quote).resolve(strict=True))
        inputs.append(selected)
        by_path[path] = selected
    for claims, claim_id, receipt, image, report, profile, parent in comparisons or []:
        path = str(Path(claims).resolve(strict=True))
        if path not in by_path:
            raise ValueError("Comparison target is not a selected candidate input")
        by_path[path].setdefault("transcription_comparisons", []).append({
            "claim_id": claim_id, "transcription_receipt": str(Path(receipt).resolve(strict=True)),
            "transcription_document_id": image, "capture": {
                "source_report": str(Path(report).resolve(strict=True)), "profile_id": profile,
                "source_document_id": parent}})
    request = {"profile_ids": profiles or [], "inputs": inputs}
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "request.json"
        path.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
        return prepare_claim_reconciliation(request_json=path, database=database, output_dir=output_dir)
