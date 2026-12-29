"""Preview/apply registration of an explicitly catalogued online SourceDocument."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

from caduti_fonti_report.models import SearchRun, SourceDocument
from caduti_fonti_report.source_catalog import resolve_source_registry_path

from .online_capture_binding import load_online_image_capture, load_online_text_capture


def _matches_capture_projection(stored: dict[str, Any], capture: SourceDocument, run_id: str,
                                connection: sqlite3.Connection) -> bool:
    """Accept only the exact capture plus a verified append-only enrichment."""
    expected = asdict(capture)
    if stored == expected:
        return True
    if not all(stored.get(key) == value for key, value in expected.items()
               if key not in {"metadata", "run_id"}):
        return False
    stored_meta = stored.get("metadata") if isinstance(stored.get("metadata"), dict) else {}
    expected_meta = expected["metadata"]
    for key, value in expected_meta.items():
        if key in {"capture_status", "full_page_archived", "acquisition_enrichment", "claim_eligible"}:
            continue
        if stored_meta.get(key) != value:
            return False
    if stored_meta.get("capture_status") != "complete" or stored_meta.get("full_page_archived") != "true":
        return False
    if stored_meta.get("acquisition_enrichment") != "append_only":
        return False
    records = connection.execute(
        "SELECT payload_json,payload_hash FROM evidence_records WHERE source_document_id=? "
        "AND record_kind='source_document_acquisition'", (capture.document_id,)).fetchall()
    matches = []
    for payload_json, payload_hash in records:
        record = json.loads(payload_json)
        payload = record.get("payload") if isinstance(record, dict) else None
        if not isinstance(payload, dict) or payload.get("@type") != "SourceDocumentAcquisitionEnrichment":
            continue
        previous = payload.get("previous_source_document")
        previous_meta = previous.get("metadata") if isinstance(previous, dict) else None
        previous_hash = (hashlib.sha256(json.dumps(previous, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")).encode()).hexdigest() if isinstance(previous, dict) else None)
        if (isinstance(previous, dict) and isinstance(previous_meta, dict)
                and previous_hash == payload.get("previous_source_document_sha256")
                and previous_meta.get("capture_status") in {"excerpt_only", None}
                and all(previous.get(key) == expected.get(key) for key in
                        ("document_id", "source_id", "title", "url", "access_date"))
                and payload.get("source_document_id") == capture.document_id
                and payload.get("enriched_source_document_sha256") == hashlib.sha256(
                    json.dumps(stored, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                and payload.get("capture_file_sha256") == expected_meta.get("capture_file_sha256")
                and payload.get("capture_sidecar_sha256") == expected_meta.get("capture_sidecar_sha256")
                and payload.get("source_report_sha256") == expected_meta.get("source_report_sha256")):
            matches.append(payload_hash)
    return len(matches) == 1


def register_acquired_online_source_document(
    *, database_path: Path, source_report: Path, profile_id: str, document_id: str,
    sources_registry: Path | None = None, apply: bool = False, timestamp: str, image: bool = False,
) -> dict[str, Any]:
    """Register one report-bound capture under its original online ID."""
    binding = {"source_report": source_report, "profile_id": profile_id}
    if image:
        parent, source = load_online_image_capture(**binding, image_id=document_id)
    else:
        parent = None
        source = load_online_text_capture(**binding, document_id=document_id)
    _validate_registry_source(source.source_id, sources_registry or resolve_source_registry_path())
    if not database_path.is_file():
        raise ValueError("Operational SQLite database must already exist; registration will not create it.")
    run_id = "source-registration-" + source.document_id
    run = SearchRun(
        run_id=run_id, timestamp=timestamp, input_file=source.metadata["source_report_path"],
        source_ids=[source.source_id],
        parameters={"operation": "register-acquired-online-image" if image else "register-acquired-online-source-document"},
        metadata={"document_id": source.document_id, "profile_id": profile_id,
                  "source_report_sha256": source.metadata["source_report_sha256"]},
    )
    columns = {"document_id", "run_id", "source_id", "title", "url", "access_date",
               "local_path", "content_hash", "payload_json"}
    uri = database_path.resolve().as_uri() + "?mode=ro" if not apply else str(database_path)
    with closing(sqlite3.connect(uri, uri=not apply)) as connection:
        if apply:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN IMMEDIATE")
        present = {row[1] for row in connection.execute("PRAGMA table_info(source_documents)")}
        if not columns.issubset(present):
            raise ValueError("Operational database has no compatible source_documents table.")
        if parent is not None:
            parent_row = connection.execute(
                "SELECT run_id,payload_json FROM source_documents WHERE document_id=?", (parent.document_id,)
            ).fetchone()
            if not parent_row or not _matches_capture_projection(json.loads(parent_row[1]), parent, parent_row[0], connection):
                raise ValueError("Image parent must be the matching registered text capture.")
        row = connection.execute(
            "SELECT payload_json FROM source_documents WHERE document_id=?", (source.document_id,)
        ).fetchone()
        if row:
            stored = json.loads(row[0])
            stored_run = connection.execute("SELECT run_id FROM source_documents WHERE document_id=?", (source.document_id,)).fetchone()[0]
            if stored != asdict(source) and not _matches_capture_projection(stored, source, stored_run, connection):
                raise ValueError("Existing SourceDocument differs from acquired capture; refusing overwrite.")
            status = "already_registered"
        else:
            if connection.execute("SELECT 1 FROM search_runs WHERE run_id=?", (run_id,)).fetchone():
                raise ValueError("Registration run ID already exists without its SourceDocument; refusing overwrite.")
            status = "registered" if apply else "would_register"
            if apply:
                # Revalidate local files and report immediately before the catalog write.
                current = (load_online_image_capture(**binding, image_id=document_id)[1] if image
                           else load_online_text_capture(**binding, document_id=document_id))
                if current != source:
                    raise ValueError("Acquired capture changed before registration; refusing write.")
                def encode(value: Any) -> str:
                    return json.dumps(value, ensure_ascii=False, sort_keys=True)
                connection.execute(
                    "INSERT INTO search_runs (run_id,timestamp,input_file,source_ids_json,parameters_json,metadata_json,payload_json) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (run.run_id, run.timestamp, run.input_file, encode(run.source_ids), encode(run.parameters),
                     encode(run.metadata), encode(asdict(run))),
                )
                connection.execute(
                    "INSERT INTO source_documents "
                    "(document_id,run_id,source_id,title,url,access_date,local_path,content_hash,payload_json) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (source.document_id, run.run_id, source.source_id, source.title, source.url, source.access_date,
                     source.local_path, source.content_hash, encode(asdict(source))),
                )
        if apply:
            connection.commit()
        output_source = source
        stored_source = connection.execute(
            "SELECT payload_json FROM source_documents WHERE document_id=?", (source.document_id,)).fetchone()
        if stored_source:
            output_source = SourceDocument(**json.loads(stored_source[0]))
    return {"status": status, "apply": apply, "database_path": str(database_path.resolve()),
            "source_document": asdict(output_source), "run_id": run_id}


def register_acquired_online_source_family(
    *, database_path: Path, source_report: Path, profile_id: str, document_id: str,
    sources_registry: Path | None = None, apply: bool = False, timestamp: str,
) -> dict[str, Any]:
    """Atomically register one text capture and all its acquired image children."""
    parent = load_online_text_capture(
        source_report=source_report, profile_id=profile_id, document_id=document_id,
    )
    report_path = source_report.resolve(strict=True)
    report = json.loads(report_path.read_bytes())
    items = report["acquired_documents_summary"]["items"]
    selected = [item for item in items if isinstance(item, dict)
                and item.get("source_document_id") == document_id]
    if len(selected) != 1 or not isinstance(selected[0].get("related_documents"), list):
        raise ValueError("Selected text capture has ambiguous related documents.")
    image_ids = [item["source_document_id"] for item in selected[0]["related_documents"]
                 if isinstance(item, dict) and item.get("status") == "acquired"]
    if len(image_ids) != len(set(image_ids)) or any(not isinstance(value, str) or not value for value in image_ids):
        raise ValueError("Related image IDs must be distinct and explicit.")
    documents = [parent]
    for image_id in image_ids:
        verified_parent, image = load_online_image_capture(
            source_report=report_path, profile_id=profile_id, image_id=image_id,
        )
        if verified_parent != parent:
            raise ValueError("Related image parent differs from selected text capture.")
        documents.append(image)
    _validate_registry_source(parent.source_id, sources_registry or resolve_source_registry_path())
    if not database_path.is_file():
        raise ValueError("Operational SQLite database must already exist; registration will not create it.")
    uri = database_path.resolve().as_uri() + "?mode=ro" if not apply else str(database_path)
    with closing(sqlite3.connect(uri, uri=not apply)) as connection:
        if apply:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN IMMEDIATE")
        columns = {row[1] for row in connection.execute("PRAGMA table_info(source_documents)")}
        if not {"document_id", "run_id", "source_id", "title", "url", "access_date",
                "local_path", "content_hash", "payload_json"}.issubset(columns):
            raise ValueError("Operational database has no compatible source_documents table.")
        statuses = []
        for source in documents:
            row = connection.execute(
                "SELECT payload_json FROM source_documents WHERE document_id=?", (source.document_id,)
            ).fetchone()
            if row:
                stored = json.loads(row[0])
                stored_run = connection.execute("SELECT run_id FROM source_documents WHERE document_id=?", (source.document_id,)).fetchone()[0]
                if stored != asdict(source) and not _matches_capture_projection(stored, source, stored_run, connection):
                    raise ValueError("Existing SourceDocument differs from acquired family; refusing overwrite.")
                statuses.append("already_registered")
            else:
                run_id = "source-registration-" + source.document_id
                if connection.execute("SELECT 1 FROM search_runs WHERE run_id=?", (run_id,)).fetchone():
                    raise ValueError("Registration run ID exists without its SourceDocument; refusing overwrite.")
                statuses.append("registered" if apply else "would_register")
        if apply:
            # Re-read every artifact before the first write, after all collision checks.
            if load_online_text_capture(
                source_report=report_path, profile_id=profile_id, document_id=document_id,
            ) != parent or any(
                load_online_image_capture(source_report=report_path, profile_id=profile_id, image_id=image_id)[1]
                != source for image_id, source in zip(image_ids, documents[1:], strict=True)
            ):
                raise ValueError("Acquired family changed before registration; refusing write.")
            for source, status in zip(documents, statuses, strict=True):
                if status == "already_registered":
                    continue
                run = SearchRun(
                    run_id="source-registration-" + source.document_id, timestamp=timestamp,
                    input_file=source.metadata["source_report_path"], source_ids=[source.source_id],
                    parameters={"operation": "register-acquired-online-family"},
                    metadata={"document_id": source.document_id, "profile_id": profile_id,
                              "source_report_sha256": source.metadata["source_report_sha256"]},
                )

                def encode(value: Any) -> str:
                    return json.dumps(value, ensure_ascii=False, sort_keys=True)

                connection.execute(
                    "INSERT INTO search_runs (run_id,timestamp,input_file,source_ids_json,parameters_json,metadata_json,payload_json) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (run.run_id, run.timestamp, run.input_file, encode(run.source_ids), encode(run.parameters),
                     encode(run.metadata), encode(asdict(run))),
                )
                connection.execute(
                    "INSERT INTO source_documents "
                    "(document_id,run_id,source_id,title,url,access_date,local_path,content_hash,payload_json) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (source.document_id, run.run_id, source.source_id, source.title, source.url, source.access_date,
                     source.local_path, source.content_hash, encode(asdict(source))),
                )
            connection.commit()
        output_documents = []
        for source in documents:
            stored = connection.execute("SELECT payload_json FROM source_documents WHERE document_id=?",
                                        (source.document_id,)).fetchone()
            output_documents.append(json.loads(stored[0]) if stored else asdict(source))
    return {"status": "registered" if any(value == "registered" for value in statuses) else
            "would_register" if any(value == "would_register" for value in statuses) else "already_registered",
            "apply": apply, "database_path": str(database_path.resolve()),
            "source_documents": output_documents,
            "document_statuses": dict(zip((source.document_id for source in documents), statuses, strict=True))}


def register_online_source_document(
    *, database_path: Path, source_id: str, document_id: str, title: str,
    url: str, access_date: str, sources_registry: Path | None = None,
    apply: bool = False, timestamp: str, expected_existing_title: str | None = None,
) -> dict[str, Any]:
    source_id = _required(source_id, "source_id")
    document_id = _required(document_id, "document_id")
    title = _required(title, "title")
    url = _required(url, "url")
    access_date = _required(access_date, "access_date")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Online SourceDocument URL must be an absolute HTTPS URL.")
    try:
        date.fromisoformat(access_date)
    except ValueError as error:
        raise ValueError("access_date must use YYYY-MM-DD.") from error
    _validate_registry_source(source_id, sources_registry or resolve_source_registry_path())
    if not database_path.is_file():
        raise ValueError("Operational SQLite database must already exist; registration will not create it.")
    run_id = "source-registration-" + document_id
    source = SourceDocument(
        document_id=document_id, source_id=source_id, title=title, url=url,
        access_date=access_date, media_type="text/html", local_path="", content_hash="",
        metadata={"source_registry_id": source_id, "registration_method": "manual_online_source",
                  "capture_status": "excerpt_only", "full_page_archived": "false",
                  "review_status": "unreviewed"},
    )
    run = SearchRun(
        run_id=run_id, timestamp=timestamp, input_file=url, source_ids=[source_id],
        parameters={"operation": "register-online-source-document"},
        metadata={"document_id": document_id, "source_registry_id": source_id},
    )
    if not apply:
        status = _check_existing(database_path, source, expected_existing_title)
        return {"status": status,
                "apply": False, "database_path": str(database_path.resolve()),
                "source_document": asdict(source), "run_id": run_id}

    columns = {"document_id", "run_id", "source_id", "title", "url", "access_date",
               "local_path", "content_hash", "payload_json"}
    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("BEGIN IMMEDIATE")
        table_columns = {row[1] for row in connection.execute("PRAGMA table_info(source_documents)")}
        if not columns.issubset(table_columns):
            raise ValueError("Operational database has no compatible source_documents table.")
        existing = connection.execute(
            "SELECT source_id, title, url, access_date, payload_json FROM source_documents WHERE document_id=?", (document_id,)
        ).fetchone()
        if existing:
            if (existing[0], existing[2], existing[3]) != (source.source_id, source.url, source.access_date):
                raise ValueError("SourceDocument ID exists with different identity metadata; refusing overwrite.")
            if existing[1] != source.title:
                if expected_existing_title is None or existing[1] != expected_existing_title:
                    raise ValueError("SourceDocument title differs; refusing overwrite without --expected-existing-title compare-and-swap confirmation.")
                payload = json.loads(existing[4])
                if not isinstance(payload, dict) or payload.get("title") != existing[1]:
                    raise ValueError("SourceDocument payload title is inconsistent; refusing correction.")
                payload["title"] = source.title
                connection.execute(
                    "UPDATE source_documents SET title=?, payload_json=? WHERE document_id=? AND title=?",
                    (source.title, json.dumps(payload, ensure_ascii=False, sort_keys=True), document_id, existing[1]),
                )
                connection.commit()
                return {"status": "title_corrected", "apply": True,
                        "database_path": str(database_path.resolve()), "source_document": asdict(source),
                        "run_id": run_id}
            connection.rollback()
            return {"status": "already_registered", "apply": True,
                    "database_path": str(database_path.resolve()), "source_document": asdict(source),
                    "run_id": run_id}
        if connection.execute("SELECT 1 FROM search_runs WHERE run_id=?", (run_id,)).fetchone():
            raise ValueError("Registration run ID already exists without its SourceDocument; refusing overwrite.")
        def encode(value: Any) -> str:
            return json.dumps(value, ensure_ascii=False, sort_keys=True)
        connection.execute(
            "INSERT INTO search_runs (run_id,timestamp,input_file,source_ids_json,parameters_json,metadata_json,payload_json) "
            "VALUES (?,?,?,?,?,?,?)",
            (run.run_id, run.timestamp, run.input_file, encode(run.source_ids), encode(run.parameters),
             encode(run.metadata), encode(asdict(run))),
        )
        connection.execute(
            "INSERT INTO source_documents (document_id,run_id,source_id,title,url,access_date,local_path,content_hash,payload_json) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (source.document_id, run.run_id, source.source_id, source.title, source.url, source.access_date,
             source.local_path, source.content_hash, encode(asdict(source))),
        )
        connection.commit()
    return {"status": "registered", "apply": True, "database_path": str(database_path.resolve()),
            "source_document": asdict(source), "run_id": run_id}


def register_public_consultation_capture(
    *, database_path: Path, source_id: str, document_id: str, title: str, url: str,
    access_date: str, capture_path: Path, sources_registry: Path | None = None,
    timestamp: str,
) -> dict[str, Any]:
    """Append one hash-bound RCP public consultation capture to the Evidence Store."""
    source_id, document_id, title, url = (_required(source_id, "source_id"),
                                          _required(document_id, "document_id"),
                                          _required(title, "title"), _required(url, "url"))
    try:
        date.fromisoformat(access_date)
    except (TypeError, ValueError) as error:
        raise ValueError("access_date must use YYYY-MM-DD.") from error
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Online SourceDocument URL must be an absolute HTTPS URL.")
    capture = Path(capture_path).resolve(strict=True)
    if not capture.is_file():
        raise ValueError("Consultation capture must be a regular local file.")
    digest = hashlib.sha256(capture.read_bytes()).hexdigest()
    source = SourceDocument(
        document_id=document_id, source_id=source_id, title=title, url=url,
        access_date=access_date, media_type="text/html", local_path=str(capture),
        content_hash=digest,
        metadata={"source_registry_id": source_id, "registration_method": "rcp_public_consultation",
                  "capture_status": "complete", "full_page_archived": "true",
                  "review_status": "unreviewed", "claim_eligible": False,
                  "content_hash_kind": "sha256_captured_utf8"},
    )
    _validate_registry_source(source_id, sources_registry or resolve_source_registry_path())
    database_path = Path(database_path)
    if not database_path.is_file():
        raise ValueError("Operational SQLite database must already exist; registration will not create it.")
    run_id = "source-registration-" + document_id
    run = SearchRun(
        run_id=run_id, timestamp=timestamp, input_file=str(capture), source_ids=[source_id],
        parameters={"operation": "register-rcp-public-consultation-capture"},
        metadata={"document_id": document_id, "source_registry_id": source_id,
                  "content_sha256": digest, "review_status": "unreviewed"},
    )
    columns = {"document_id", "run_id", "source_id", "title", "url", "access_date",
               "local_path", "content_hash", "payload_json"}
    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("BEGIN IMMEDIATE")
        present = {row[1] for row in connection.execute("PRAGMA table_info(source_documents)")}
        if not columns.issubset(present):
            raise ValueError("Operational database has no compatible source_documents table.")
        existing = connection.execute(
            "SELECT payload_json FROM source_documents WHERE document_id=?", (document_id,)
        ).fetchone()
        if existing:
            stored = json.loads(existing[0])
            if stored != asdict(source):
                raise ValueError("SourceDocument ID exists with different capture; refusing overwrite.")
            connection.rollback()
            return {"status": "already_registered", "apply": True,
                    "database_path": str(database_path.resolve()),
                    "source_document": stored, "run_id": run_id}
        if connection.execute("SELECT 1 FROM search_runs WHERE run_id=?", (run_id,)).fetchone():
            raise ValueError("Registration run ID exists without its SourceDocument; refusing overwrite.")
        def encode(value: Any) -> str:
            return json.dumps(value, ensure_ascii=False, sort_keys=True)
        connection.execute(
            "INSERT INTO search_runs (run_id,timestamp,input_file,source_ids_json,parameters_json,metadata_json,payload_json) "
            "VALUES (?,?,?,?,?,?,?)",
            (run.run_id, run.timestamp, run.input_file, encode(run.source_ids), encode(run.parameters),
             encode(run.metadata), encode(asdict(run))),
        )
        connection.execute(
            "INSERT INTO source_documents (document_id,run_id,source_id,title,url,access_date,local_path,content_hash,payload_json) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (source.document_id, run.run_id, source.source_id, source.title, source.url, source.access_date,
             source.local_path, source.content_hash, encode(asdict(source))),
        )
        connection.commit()
    return {"status": "registered", "apply": True,
            "database_path": str(database_path.resolve()),
            "source_document": asdict(source), "run_id": run_id}


def _validate_registry_source(source_id: str, registry_path: Path) -> None:
    if not registry_path.is_file():
        raise ValueError("Source registry file does not exist.")
    try:
        payload = yaml.safe_load(registry_path.read_text(encoding="utf-8-sig")) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ValueError("Could not read the source registry.") from error
    enabled = payload.get("enabled_sources") if isinstance(payload, dict) else None
    if not isinstance(enabled, list) or source_id not in enabled:
        raise ValueError("source_id is not enabled in the source registry.")


def _check_existing(database_path: Path, source: SourceDocument, expected_existing_title: str | None = None) -> str:
    uri = database_path.resolve().as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(source_documents)")}
            needed = {"document_id", "source_id", "title", "url", "access_date"}
            if not needed.issubset(columns):
                raise ValueError("Operational database has no compatible source_documents table.")
            row = connection.execute(
                "SELECT source_id,title,url,access_date FROM source_documents WHERE document_id=?",
                (source.document_id,),
            ).fetchone()
    except sqlite3.Error as error:
        raise ValueError("Could not read the operational SourceDocument catalog.") from error
    if not row:
        return "would_register"
    if (row[0], row[2], row[3]) != (source.source_id, source.url, source.access_date):
        raise ValueError("SourceDocument ID exists with different identity metadata; refusing overwrite.")
    if row[1] != source.title:
        if expected_existing_title is not None and row[1] == expected_existing_title:
            return "would_correct_title"
        raise ValueError("SourceDocument title differs; refusing overwrite without --expected-existing-title compare-and-swap confirmation.")
    return "already_registered"


def _required(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required.")
    return value.strip()
