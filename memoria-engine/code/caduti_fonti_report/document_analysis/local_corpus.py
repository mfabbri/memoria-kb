"""Derived, rebuildable local OCR search index. Never writes the evidence store."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from itertools import islice
from pathlib import Path

import yaml


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _connect(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    app_id = db.execute("PRAGMA application_id").fetchone()[0]
    has_tables = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1").fetchone()
    if app_id != 0x4D4D5241 and (app_id or has_tables):
        db.close()
        raise ValueError("Refusing to modify a database that is not a Me.Mo.Ri.A. derived corpus index")
    db.execute("PRAGMA application_id=1296912961")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS artifacts(path TEXT PRIMARY KEY, sha TEXT NOT NULL, kind TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS pages(path TEXT PRIMARY KEY, document_id TEXT, page_id TEXT,
          text TEXT NOT NULL, metadata TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS originals(path TEXT PRIMARY KEY, document_id TEXT, metadata TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS image_paths(name TEXT, path TEXT PRIMARY KEY);
        CREATE INDEX IF NOT EXISTS image_name ON image_paths(name);
        CREATE INDEX IF NOT EXISTS pages_document ON pages(document_id);
        CREATE INDEX IF NOT EXISTS originals_document ON originals(document_id);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE VIRTUAL TABLE IF NOT EXISTS page_fts USING fts5(text, content='pages', content_rowid='rowid',
          tokenize='unicode61 remove_diacritics 2');
        CREATE TRIGGER IF NOT EXISTS pages_ai AFTER INSERT ON pages BEGIN
          INSERT INTO page_fts(rowid,text) VALUES(new.rowid,new.text); END;
        CREATE TRIGGER IF NOT EXISTS pages_ad AFTER DELETE ON pages BEGIN
          INSERT INTO page_fts(page_fts,rowid,text) VALUES('delete',old.rowid,old.text); END;
    """)
    return db


def _page(payload: dict, path: Path) -> tuple[str, str, str, dict] | None:
    kind = payload.get("@type")
    if kind == "ProcessedDocumentText":
        rcp_public_capture = (payload.get("document_class") == "public_online_document"
                              and payload.get("claim_eligible") is False)
        if not (payload.get("transcription_method") or payload.get("ocr_engine")
                or payload.get("ocr_run_provenance") or rcp_public_capture):
            return None
        text = payload.get("text", "")
        document = payload.get("source_document_id", "")
        lines = payload.get("ocr_layout_lines") or []
        page_ids = {str(line["page_id"]) for line in lines if isinstance(line, dict) and line.get("page_id")}
        page = str(payload.get("page_id") or (next(iter(page_ids)) if len(page_ids) == 1 else path.stem))
        expected = payload.get("text_sha256")
        if expected and isinstance(text, str) and digest(text.encode()) != expected:
            raise ValueError("text_sha256 mismatch")
        meta = {
            k: payload.get(k)
            for k in (
                "source_id",
                "document_class",
                "raw_file",
                "metadata_file",
                "review_status",
                "transcription_method",
                "ocr_engine",
                "ocr_quality_status",
                "ocr_quality_gate_status",
                "ocr_mean_confidence",
                "diagnostic_only",
                "machine_pass",
                "human_verified",
                "provenance",
                "ocr_run_provenance",
            )
        }
        ranges, cursor = [], 0
        for line in lines:
            if not isinstance(line, dict) or not line.get("text") or not line.get("page_id"):
                continue
            start = text.find(line["text"], cursor)
            if start >= 0:
                cursor = start + len(line["text"])
                ranges.append(
                    {"page_id": line["page_id"], "start": start, "end": cursor, "region_id": line.get("region_id")}
                )
        meta["page_ranges"] = ranges
    elif kind == "OcrPageEvidence":
        text = "\n".join(str(r.get("text", "")) for r in payload.get("regions", []) if isinstance(r, dict))
        document = payload.get("source_document_id", "")
        page = str(payload.get("page_id") or "")
        meta = {
            k: payload.get(k)
            for k in (
                "source_page",
                "source_image_hash",
                "engine",
                "language",
                "transform_id",
                "model",
                "review_status",
            )
        }
        confidences = [r["confidence"] for r in payload.get("regions", [])
                       if isinstance(r, dict) and isinstance(r.get("confidence"), (int, float))
                       and 0 <= r["confidence"] <= 1]
        meta["confidence"] = sum(confidences) / len(confidences) if confidences else None
        meta["review_status"] = meta.get("review_status") or "unreviewed"
    else:
        return None
    if not isinstance(text, str) or not text.strip():
        return None
    # A missing binding remains searchable for diagnosis, with explicit limitations.
    meta.update(
        kind=kind,
        provenance_status="unverified",
        claim_eligible=False,
        text_sha256=digest(text.encode()),
        page_locator_status="artifact_local",
    )
    return str(document), page, text, meta


def _bound_provenance(meta: dict, document: str, db) -> dict:
    """Verify local sidecar and original only for returned hits."""
    root = Path(meta["corpus_root"]).resolve()

    def local(value):
        if not isinstance(value, str) or not value:
            raise ValueError("Missing local path")
        path = Path(value)
        path = (root / path if not path.is_absolute() else path).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Path outside corpus")
        return path

    try:
        if meta.get("kind") == "OcrPageEvidence":
            source_page = meta.get("source_page") or {}
            original_page = source_page.get("original_page") or {}
            original = local(original_page.get("source_file"))
            expected = original_page.get("source_image_hash")
            if not expected:
                raise ValueError("Original image hash missing")
            with original.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != expected:
                raise ValueError("Original SHA-256 mismatch")
            meta.update(original_path=str(original), original_sha256=actual, provenance_status="source_hash_verified")
            if not document:
                meta["provenance_warning"] = "SourceDocument identity not bound"
            return meta
        sidecar = local(meta.get("metadata_file"))
        raw = sidecar.read_bytes()
        data = yaml.safe_load(raw)
        if not isinstance(data, dict) or data.get("source_document_id") != document:
            raise ValueError("Sidecar identity mismatch")
        meta["archival_reference"] = data.get("archival_reference", "")
        meta["source_metadata_sha256"] = digest(raw)
        meta["provenance_status"] = "metadata_bound"
        original = local(data.get("raw_file"))
        expected = data.get("sha256")
        if not expected:
            return meta
        with original.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected:
            raise ValueError("Original SHA-256 mismatch")
        meta.update(original_path=str(original), original_sha256=actual, provenance_status="source_hash_verified")
    except (OSError, ValueError, yaml.YAMLError) as exc:
        meta["provenance_warning"] = str(exc)
    if meta.get("provenance_status") != "source_hash_verified" and document:
        # Older metadata often stores only the basename. Resolve through the
        # original's own indexed sidecar, retaining the exact document ID.
        candidates = db.execute("SELECT path,metadata FROM originals WHERE document_id=?", (document,)).fetchall()
        run = meta.get("ocr_run_provenance") or {}
        expected = (run.get("source_image") or {}).get("sha256_before")
        for candidate in candidates:
            data = json.loads(candidate["metadata"])
            sidecar = Path(candidate["path"])
            names = [data.get("raw_file"), data.get("file")]
            if sidecar.name.lower().endswith(".document.yaml"):
                names.insert(0, sidecar.name[: -len(".document.yaml")])
            for name in list(names):
                if isinstance(name, str) and name:
                    names.extend(
                        row[0]
                        for row in db.execute(
                            "SELECT path FROM image_paths WHERE name=?", (Path(name).name.casefold(),)
                        )
                    )
            for name in names:
                if not name:
                    continue
                for value in (str(sidecar.parent / name), name):
                    try:
                        original = local(value)
                        if not original.is_file():
                            continue
                        with original.open("rb") as stream:
                            actual = hashlib.file_digest(stream, "sha256").hexdigest()
                        target = expected or data.get("sha256")
                        if target and actual == target:
                            meta.update(
                                original_path=str(original),
                                original_sha256=actual,
                                original_metadata_path=str(sidecar),
                                provenance_status="source_hash_verified",
                            )
                            meta["archival_reference"] = data.get("archival_reference") or meta.get(
                                "archival_reference"
                            )
                            meta.pop("provenance_warning", None)
                            return meta
                    except (OSError, ValueError):
                        continue
    return meta


def _artifacts(base: Path, images=None):
    pending = [base]
    directories = 0
    while pending:
        directory = pending.pop()
        directories += 1
        if directories % 100 == 0:
            print(f"Inventario: {directories} directory, {directory}", file=sys.stderr, flush=True)
        with os.scandir(directory) as entries:
            for entry in entries:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if not getattr(entry, "is_junction", lambda: False)():
                        pending.append(Path(entry.path))
                elif (
                    entry.name.lower().endswith((".text.json", ".evidence.json", ".metadata.json", ".document.yaml"))
                    or entry.name.lower() == "pilot-manifest.json"
                ):
                    yield Path(entry.path)
                elif images is not None and Path(entry.name).suffix.lower() in (
                    ".jpg",
                    ".jpeg",
                    ".tif",
                    ".tiff",
                    ".png",
                    ".heic",
                ):
                    images.append((entry.name.casefold(), entry.path))


def _original(payload: dict) -> tuple[str, dict] | None:
    if payload.get("@type") == "ProcessedDocumentMetadata":
        return str(payload.get("source_document_id") or ""), {
            key: payload.get(key)
            for key in ("source_id", "raw_file", "sha256", "archival_reference", "title", "page_count")
        }
    if "document_id" in payload and ("file" in payload or "raw_file" in payload):
        return str(payload["document_id"]), {
            key: payload.get(key)
            for key in ("source_id", "file", "raw_file", "sha256", "archival_reference", "title", "page_count")
        }
    return None


def _pilot_pages(payload: dict, path: Path):
    if payload.get("@type") != "OcrTransformPilot":
        return []
    pages = []
    for page in payload.get("pages", []):
        if not isinstance(page, dict):
            continue
        for variant in page.get("variants", []):
            if not isinstance(variant, dict):
                continue
            for output in variant.get("ocr_outputs", []):
                if not isinstance(output, dict):
                    continue
                evidence = output.get("structured_evidence")
                if isinstance(evidence, dict) and (item := _page(evidence, path)):
                    document, page_id, text, meta = item
                    variant_id = str(variant.get("variant_id") or "")
                    target = str(output.get("target") or "")
                    tile = str(output.get("tile_id") or "")
                    meta.update(variant_id=variant_id, target=target, tile_id=tile)
                    key = "|".join((str(page["page_id"]), variant_id, target, tile))
                    pages.append((key, (document, page_id, text, meta)))
    return pages


def _text_segments(page: str, text: str, meta: dict):
    """Split multi-page layouts while retaining offsets in the original text."""
    ranges = meta.get("page_ranges") or []
    starts = {}
    for item in ranges:
        starts.setdefault(str(item["page_id"]), item["start"])
    if len(starts) < 2:
        return [(page, text, meta)]
    ordered = sorted(starts.items(), key=lambda item: item[1])
    segments = []
    for i, (page_id, start) in enumerate(ordered):
        start = start if i else 0
        end = ordered[i + 1][1] if i + 1 < len(ordered) else len(text)
        part = text[start:end]
        local_ranges = [dict(r, start=r["start"] - start, end=r["end"] - start)
                        for r in ranges if str(r["page_id"]) == page_id]
        segment_meta = dict(meta, page_ranges=local_ranges, segment_start=start, segment_end=end,
                            artifact_text_sha256=meta["text_sha256"], text_sha256=digest(part.encode()))
        segments.append((page_id, part, segment_meta))
    return segments


def _delete_pages(db, path: str):
    db.execute("DELETE FROM pages WHERE path=? OR substr(path,1,length(?)+1)=?||'#'", (path, path, path))


def _read_batches(base: Path, images):
    """Bound concurrent reads on slow volumes without loading the corpus into memory."""
    paths = _artifacts(base, images)

    def read(path):
        try:
            return path, path.read_bytes(), None
        except OSError as exc:
            return path, None, exc

    with ThreadPoolExecutor(max_workers=12) as pool:
        while batch := list(islice(paths, 64)):
            yield from pool.map(read, batch)


def update(root: Path, index: Path, *, rebuild: bool = False, processed_only: bool = False) -> dict:
    root, index = root.resolve(strict=True), index.resolve()
    if index == root or any(
        root / folder in index.parents
        for folder in ("documenti_processati", "risultati", "documenti_da_processare", "raw")
    ):
        raise ValueError("Index must be outside scanned corpus directories")
    index.parent.mkdir(parents=True, exist_ok=True)
    seen, errors, images = set(), [], []
    counts = dict(added=0, changed=0, unchanged=0, removed=0, empty=0)
    with closing(_connect(index)) as db, db:
        if rebuild:
            db.execute("DELETE FROM pages")
            db.execute("DELETE FROM originals")
            db.execute("DELETE FROM artifacts")
        folders = (
            ("documenti_processati",)
            if processed_only
            else tuple(
                name
                for name in ("documenti_processati", "risultati", "documenti_da_processare", "raw")
                if (root / name).is_dir()
            )
        )
        if not folders:
            raise ValueError("No corpus directories found")
        # A partial scan must never delete artifacts indexed from another root.
        if processed_only and db.execute("SELECT 1 FROM artifacts LIMIT 1").fetchone():
            raise ValueError("Use a new index for processed-only scans")
        previous_root = db.execute("SELECT value FROM settings WHERE key='root'").fetchone()
        if previous_root and previous_root[0] != str(root):
            raise ValueError("Index belongs to another corpus")
        db.execute("INSERT OR REPLACE INTO settings VALUES('root',?)", (str(root),))
        db.execute("INSERT OR REPLACE INTO settings VALUES('scope',?)", ("partial" if processed_only else "full",))
        old_hashes = dict(db.execute("SELECT path,sha FROM artifacts").fetchall())
        version = db.execute("SELECT value FROM settings WHERE key='pilot_extractor'").fetchone()
        if not version or version[0] != "3":
            for row in db.execute("SELECT path FROM artifacts WHERE kind='OcrTransformPilot'").fetchall():
                _delete_pages(db, row[0])
                db.execute("DELETE FROM artifacts WHERE path=?", (row[0],))
                old_hashes.pop(row[0], None)
            db.execute("INSERT OR REPLACE INTO settings VALUES('pilot_extractor','3')")
        text_version = db.execute("SELECT value FROM settings WHERE key='text_extractor'").fetchone()
        if not text_version or text_version[0] != "2":
            for row in db.execute("SELECT path FROM artifacts WHERE kind='ProcessedDocumentText'").fetchall():
                _delete_pages(db, row[0])
                db.execute("DELETE FROM artifacts WHERE path=?", (row[0],))
                old_hashes.pop(row[0], None)
            db.execute("INSERT OR REPLACE INTO settings VALUES('text_extractor','2')")
        for folder in folders:
            print(f"Inventario {folder} ...", file=sys.stderr, flush=True)
            base = root / folder
            if not base.is_dir():
                raise ValueError(f"Corpus directory missing: {base}")
            for path, raw, read_error in _read_batches(base, images):
                key = str(path)
                seen.add(key)
                try:
                    if read_error:
                        raise read_error
                    sha = digest(raw)
                    old = old_hashes.get(key)
                    if old == sha:
                        counts["unchanged"] += 1
                        continue
                    if counts["added"] and counts["added"] % 250 == 0:
                        print(f"Artefatti aggiunti: {counts['added']}", file=sys.stderr, flush=True)
                    if path.suffix.lower() == ".yaml":
                        payload = yaml.safe_load(raw)
                    else:
                        payload = json.loads(raw)
                    item = _page(payload, path) if isinstance(payload, dict) else None
                    original = _original(payload) if isinstance(payload, dict) else None
                    pilot_pages = _pilot_pages(payload, path) if isinstance(payload, dict) else []
                    _delete_pages(db, key)
                    db.execute("DELETE FROM originals WHERE path=?", (key,))
                    db.execute("DELETE FROM artifacts WHERE path=?", (key,))
                    if pilot_pages:
                        for variant_key, (doc, page_id, text, meta) in pilot_pages:
                            meta.update(artifact_sha256=sha, artifact_path=key, corpus_root=str(root))
                            db.execute(
                                "INSERT INTO pages VALUES(?,?,?,?,?)",
                                (key + "#" + variant_key, doc, page_id, text, json.dumps(meta)),
                            )
                        db.execute("INSERT INTO artifacts VALUES(?,?,?)", (key, sha, "OcrTransformPilot"))
                        counts["changed" if old else "added"] += 1
                    elif original:
                        doc, meta = original
                        db.execute("INSERT INTO originals VALUES(?,?,?)", (key, doc, json.dumps(meta)))
                        db.execute("INSERT INTO artifacts VALUES(?,?,?)", (key, sha, "OriginalMetadata"))
                        counts["changed" if old else "added"] += 1
                    elif item:
                        doc, page, text, meta = item
                        meta["artifact_sha256"] = sha
                        meta["corpus_root"] = str(root)
                        segments = _text_segments(page, text, meta)
                        for n, (page_id, part, segment_meta) in enumerate(segments):
                            segment_key = key if len(segments) == 1 else key + "#page:" + str(n)
                            db.execute("INSERT INTO pages VALUES(?,?,?,?,?)",
                                       (segment_key, doc, page_id, part, json.dumps(segment_meta)))
                        db.execute("INSERT INTO artifacts VALUES(?,?,?)", (key, sha, meta["kind"]))
                        counts["changed" if old else "added"] += 1
                    else:
                        counts["empty"] += 1
                        if isinstance(payload, dict) and payload.get("@type") in (
                            "ProcessedDocumentText",
                            "OcrPageEvidence",
                        ):
                            db.execute("INSERT INTO artifacts VALUES(?,?,?)", (key, sha, "EmptyOrNonOcr"))
                except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
                    # Remove stale searchable text when its replacement cannot be validated.
                    _delete_pages(db, key)
                    db.execute("DELETE FROM originals WHERE path=?", (key,))
                    db.execute("DELETE FROM artifacts WHERE path=?", (key,))
                    errors.append({"path": key, "error": str(exc)})
            print(f"Inventario {folder} completato", file=sys.stderr, flush=True)
        for row in db.execute("SELECT path FROM artifacts").fetchall():
            if row["path"] not in seen:
                _delete_pages(db, row["path"])
                db.execute("DELETE FROM originals WHERE path=?", (row["path"],))
                db.execute("DELETE FROM artifacts WHERE path=?", (row["path"],))
                counts["removed"] += 1
        old_images = dict(db.execute("SELECT path,name FROM image_paths").fetchall())
        new_images = {path: name for name, path in images}
        db.executemany(
            "DELETE FROM image_paths WHERE path=?", ((path,) for path in old_images.keys() - new_images.keys())
        )
        db.executemany(
            "INSERT OR REPLACE INTO image_paths VALUES(?,?)",
            ((name, path) for path, name in new_images.items() if old_images.get(path) != name),
        )
        totals = dict(
            db.execute(
                "SELECT count(*) AS artifacts, count(DISTINCT nullif(document_id,'')) AS documents FROM pages"
            ).fetchone()
        )
        kinds = dict(db.execute("SELECT kind,count(*) FROM artifacts GROUP BY kind").fetchall())
        if errors:
            db.execute("UPDATE settings SET value='incomplete' WHERE key='scope'")
        totals["original_metadata"] = db.execute("SELECT count(*) FROM originals").fetchone()[0]
        totals["originals_without_text"] = db.execute("""SELECT count(DISTINCT o.document_id) FROM originals o
            WHERE o.document_id<>'' AND NOT EXISTS (SELECT 1 FROM pages p WHERE p.document_id=o.document_id)""").fetchone()[0]
    return dict(
        operation="rebuild" if rebuild else "update",
        scope=list(folders),
        **counts,
        totals=totals,
        kinds=kinds,
        errors=errors,
    )


def locate(index: Path) -> dict:
    """Refresh original image locations by directory entries only."""
    if not index.is_file():
        raise ValueError("Existing derived index required")
    with closing(_connect(index)) as db, db:
        root = Path(db.execute("SELECT value FROM settings WHERE key='root'").fetchone()[0])
        images = []
        for folder in ("documenti_processati", "risultati", "documenti_da_processare", "raw"):
            base = root / folder
            if base.is_dir():
                for _ in _artifacts(base, images):
                    pass
        db.execute("DELETE FROM image_paths")
        db.executemany("INSERT OR REPLACE INTO image_paths VALUES(?,?)", images)
    return {"image_paths": len(images), "network_used": False}


def search(index: Path, queries: list[str], *, limit: int = 20, document: str | None = None) -> dict:
    if not index.is_file() or not 1 <= limit <= 100 or not 1 <= len(queries) <= 20:
        raise ValueError("Existing index, 1–20 queries and limit 1–100 required")
    hits = []
    pilot_cache = {}
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        for query in queries:
            tokens = re.findall(r"[^\W_]+", query, re.UNICODE)
            if not tokens:
                raise ValueError("Query needs at least one word")
            # Keep dates as ranking hints. They must not retrieve unrelated documents alone.
            stop = {
                "di",
                "del",
                "della",
                "delle",
                "dei",
                "d",
                "la",
                "il",
                "le",
                "e",
                "gennaio",
                "febbraio",
                "marzo",
                "aprile",
                "maggio",
                "giugno",
                "luglio",
                "agosto",
                "settembre",
                "ottobre",
                "novembre",
                "dicembre",
            }
            core = [t for t in tokens if not (t.isdigit() and len(t) == 4) and t.casefold() not in stop] or tokens
            hints = [
                t.casefold()
                for t in tokens
                if t not in core
                and (
                    t.isdigit()
                    or t.casefold()
                    in {
                        "gennaio",
                        "febbraio",
                        "marzo",
                        "aprile",
                        "maggio",
                        "giugno",
                        "luglio",
                        "agosto",
                        "settembre",
                        "ottobre",
                        "novembre",
                        "dicembre",
                    }
                )
            ]
            expression = " AND ".join('"' + token + '"' for token in core)
            rows = db.execute(
                """SELECT p.*, bm25(page_fts) AS score FROM page_fts
              JOIN pages p ON p.rowid=page_fts.rowid WHERE page_fts MATCH ?
              AND (? IS NULL OR p.document_id=?) ORDER BY score, p.path LIMIT ?""",
                (expression, document, document, limit),
            ).fetchall()
            for row in rows:
                meta = json.loads(row["metadata"])
                if meta["kind"] == "OcrPageEvidence" and "confidence" not in meta and meta.get("artifact_path"):
                    artifact = meta["artifact_path"]
                    if artifact not in pilot_cache:
                        raw = Path(artifact).read_bytes()
                        if digest(raw) != meta["artifact_sha256"]:
                            raise ValueError("Corpus changed; update index before searching")
                        pilot_cache[artifact] = dict(_pilot_pages(json.loads(raw), Path(artifact)))
                    key = row["path"][len(artifact) + 1:]
                    if key in pilot_cache[artifact]:
                        meta["confidence"] = pilot_cache[artifact][key][3].get("confidence")
                if meta["kind"] == "ProcessedDocumentText" and "page_ranges" not in meta:
                    raw = Path(row["path"]).read_bytes()
                    if digest(raw) != meta["artifact_sha256"]:
                        raise ValueError("Corpus changed; update index before searching")
                    fresh = _page(json.loads(raw), Path(row["path"]))
                    if fresh:
                        meta.update(fresh[3])
                meta = _bound_provenance(meta, row["document_id"], db)
                locator = {
                    "type": "artifact_character_range",
                    "start": 0,
                    "end": len(row["text"]),
                    "page_ranges": meta.get("page_ranges", []),
                }
                if "segment_start" in meta:
                    locator.update(type="artifact_page_range", page_id=row["page_id"],
                                   artifact_start=meta["segment_start"], artifact_end=meta["segment_end"])
                if meta["kind"] == "OcrPageEvidence":
                    locator.update(
                        type="ocr_page_region_text",
                        page_id=row["page_id"],
                        variant_id=meta.get("variant_id"),
                        target=meta.get("target"),
                        tile_id=meta.get("tile_id"),
                    )
                hits.append(
                    dict(
                        query=query,
                        path=row["path"],
                        document_id=row["document_id"],
                        page_id=row["page_id"],
                        score=row["score"],
                        rank_score=row["score"] - 0.1 * sum(h in row["text"].casefold() for h in hints),
                        text=row["text"],
                        matched_terms=core,
                        locator=locator,
                        metadata=meta,
                    )
                )
        coverage = dict(
            db.execute(
                "SELECT count(*) AS artifacts, count(DISTINCT nullif(document_id,'')) AS documents FROM pages"
            ).fetchone()
        )
        coverage["fingerprint"] = _fingerprint(db)
        scope = db.execute("SELECT value FROM settings WHERE key='scope'").fetchone()
        coverage["scope"] = scope[0] if scope else "unknown"
    hits.sort(key=lambda hit: (hit["rank_score"], hit["path"]))
    return dict(queries=queries, coverage=coverage, hits=hits, network_used=False, claim_eligible=False)


def _fingerprint(db) -> str:
    rows = db.execute("SELECT path,sha FROM artifacts ORDER BY path").fetchall()
    images = db.execute("SELECT name,path FROM image_paths ORDER BY path").fetchall()
    version = db.execute("SELECT value FROM settings WHERE key='pilot_extractor'").fetchone()
    text_version = db.execute("SELECT value FROM settings WHERE key='text_extractor'").fetchone()
    return digest(
        json.dumps(
            [[list(row) for row in rows], [list(row) for row in images], version[0] if version else None,
             text_version[0] if text_version else None],
            ensure_ascii=False,
        ).encode()
    )


def inventory(index: Path, limit: int = 20, offset: int = 0, document: str | None = None, contains: str = "") -> dict:
    if not index.is_file() or not 1 <= limit <= 1000 or offset < 0:
        raise ValueError("Existing index and valid pagination required")
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        settings = dict(db.execute("SELECT key,value FROM settings").fetchall())
        kinds = dict(db.execute("SELECT kind,count(*) FROM artifacts GROUP BY kind").fetchall())
        qualities = dict(
            db.execute("""SELECT coalesce(json_extract(metadata,'$.ocr_quality_gate_status'),
            json_extract(metadata,'$.review_status'),'unknown'),count(*) FROM pages GROUP BY 1""").fetchall()
        )
        originals = [
            dict(row)
            for row in db.execute(
                """SELECT o.path,o.document_id,o.metadata,
            (SELECT count(*) FROM pages p WHERE p.document_id=o.document_id AND o.document_id<>'') AS text_artifacts
            FROM originals o WHERE (? IS NULL OR o.document_id=?) ORDER BY o.path LIMIT ? OFFSET ?""",
                (document, document, limit, offset),
            )
        ]
        for item in originals:
            item["metadata"] = json.loads(item["metadata"])
        pages = [
            dict(row)
            for row in db.execute(
                "SELECT path,document_id,page_id,metadata FROM pages WHERE (? IS NULL OR document_id=?) ORDER BY path LIMIT ? OFFSET ?",
                (document, document, limit, offset),
            )
        ]
        for item in pages:
            item["metadata"] = json.loads(item["metadata"])
        return dict(
            settings=settings,
            kinds=kinds,
            matching_kinds=dict(
                db.execute(
                    "SELECT kind,count(*) FROM artifacts WHERE instr(lower(path),lower(?))>0 GROUP BY kind", (contains,)
                ).fetchall()
            ),
            matching_quality=dict(
                db.execute(
                    """SELECT coalesce(json_extract(metadata,'$.ocr_quality_gate_status'),
                json_extract(metadata,'$.review_status'),'unknown'),count(*) FROM pages
                WHERE instr(lower(path),lower(?))>0 GROUP BY 1""",
                    (contains,),
                ).fetchall()
            ),
            missing_text=[
                dict(row)
                for row in db.execute(
                    """SELECT o.document_id,o.path FROM originals o
                WHERE o.document_id<>'' AND instr(lower(o.path),lower(?))>0
                AND NOT EXISTS (SELECT 1 FROM pages p WHERE p.document_id=o.document_id)
                ORDER BY o.path LIMIT ? OFFSET ?""",
                    (contains, limit, offset),
                )
            ],
            quality_or_review=qualities,
            originals=originals,
            pages=pages,
            totals=dict(
                originals=db.execute("SELECT count(*) FROM originals").fetchone()[0],
                text_artifacts=db.execute("SELECT count(*) FROM pages").fetchone()[0],
            ),
            fingerprint=_fingerprint(db),
        )


def check_checkpoint(index: Path, campaign: str, database: Path | None = None) -> None:
    if not index.is_file():
        raise ValueError("Local corpus index missing")
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT digest,payload FROM discovery_checkpoints WHERE campaign=?", (campaign,)).fetchone()
        if not row or not isinstance(row[1], str) or digest(row[1].encode()) != row[0]:
            raise ValueError("Valid local discovery checkpoint required")
        result = json.loads(row[1])
        coverage = result.get("coverage") if isinstance(result, dict) else None
        if not isinstance(coverage, dict) or coverage.get("scope") != "full":
            raise ValueError("Full local corpus discovery required")
        if not coverage.get("artifacts"):
            raise ValueError("Empty local corpus requires a documented exception")
        if database and result.get("evidence_database") != str(database.resolve()):
            raise ValueError("Local discovery used a different Evidence Store")
        if coverage.get("fingerprint") != _fingerprint(db):
            raise ValueError("Local corpus changed; repeat discovery")


def recover_research(index: Path, campaign: str, database: Path) -> dict:
    """Recover verified, persisted campaign results without searching or writing."""
    index = index.expanduser().resolve()
    database = database.expanduser().resolve()
    if not campaign or not campaign.strip() or not index.is_file():
        raise ValueError("Existing index and campaign required")
    if not database.is_file() or database == index:
        raise ValueError("Existing distinct evidence database required")

    with closing(sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)) as db:
        tables = {row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN "
            "('discovery_checkpoints','discovery_checkpoint_versions')"
        )}
        if not tables:
            return {"status": "NOT_FOUND", "campaign_id": campaign, "checkpoint_count": 0,
                    "hit_count": 0, "hits": [], "network_used": False, "writes": False,
                    "claim_eligible": False}
        if tables != {"discovery_checkpoints", "discovery_checkpoint_versions"}:
            raise ValueError("Local discovery checkpoint schema is incomplete")
        current = db.execute(
            "SELECT digest,payload FROM discovery_checkpoints WHERE campaign=?", (campaign,)
        ).fetchone()
        version_rows = db.execute(
            "SELECT digest,payload FROM discovery_checkpoint_versions WHERE campaign=? ORDER BY rowid", (campaign,)
        ).fetchall()
        if current is None and not version_rows:
            return {"status": "NOT_FOUND", "campaign_id": campaign, "checkpoint_count": 0,
                    "hit_count": 0, "hits": [], "network_used": False, "writes": False,
                    "claim_eligible": False}

    # Keep the existing latest-checkpoint integrity contract, including the
    # separation between the scientific checkpoint and the index fingerprint.
    check_checkpoint(index, campaign, database)
    current_digest, current_payload = current
    versions = list(version_rows)
    if current_digest not in {row[0] for row in versions}:
        versions.append((current_digest, current_payload))

    with closing(sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)) as db:
        fingerprint = _fingerprint(db)
    latest_result = json.loads(current_payload)
    if not isinstance(latest_result, dict):
        raise ValueError("Persisted local discovery checkpoint result is invalid")
    merged: dict[str, dict] = {}
    checkpoint_digests = []
    for checkpoint_digest, encoded in versions:
        if not isinstance(encoded, str) or digest(encoded.encode("utf-8")) != checkpoint_digest:
            raise ValueError("Persisted local discovery checkpoint version digest mismatch")
        try:
            checkpoint = json.loads(encoded)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("Persisted local discovery checkpoint version is invalid") from exc
        if not isinstance(checkpoint, dict):
            raise ValueError("Persisted local discovery checkpoint version is invalid")
        coverage = checkpoint.get("coverage")
        if (checkpoint.get("campaign_id") != campaign
                or checkpoint.get("evidence_database") != str(database)
                or not isinstance(coverage, dict)
                or coverage.get("scope") != "full"
                or not coverage.get("artifacts")
                or coverage.get("fingerprint") != fingerprint):
            raise ValueError("Persisted local discovery checkpoint version binding mismatch")
        hits = checkpoint.get("hits")
        if not isinstance(hits, list):
            raise ValueError("Persisted local discovery checkpoint hits are invalid")
        checkpoint_digests.append(checkpoint_digest)
        for hit in hits:
            if not isinstance(hit, dict):
                raise ValueError("Persisted local discovery hit is invalid")
            identity = digest(json.dumps(
                [hit.get("document_id"), hit.get("path"), hit.get("page_id"),
                 hit.get("locator"), hit.get("text")],
                ensure_ascii=False, sort_keys=True,
            ).encode("utf-8"))
            provenance = {"kind": "local_corpus_checkpoint", "campaign_id": campaign,
                          "checkpoint_sha256": checkpoint_digest,
                          "query": hit.get("query"),
                          "evidence_database": checkpoint["evidence_database"],
                          "review_status": (hit.get("metadata", {}).get("review_status")
                                            if isinstance(hit.get("metadata"), dict) else None),
                          "evidence_memory": hit.get("evidence_memory")}
            if identity not in merged:
                merged[identity] = {**hit, "matched_queries": [], "checkpoint_provenance": []}
            target = merged[identity]
            query = hit.get("query")
            if isinstance(query, str) and query not in target["matched_queries"]:
                target["matched_queries"].append(query)
            if provenance not in target["checkpoint_provenance"]:
                target["checkpoint_provenance"].append(provenance)

    return {"status": "RECOVERED", "campaign_id": campaign,
            "checkpoint_count": len(checkpoint_digests), "checkpoint_digests": checkpoint_digests,
            "corpus_fingerprint": fingerprint, "evidence_database": str(database),
            "hit_count": len(merged), "hits": list(merged.values()), "network_used": False,
            "latest_result": latest_result, "writes": False, "claim_eligible": False}


def expand_queries(index: Path, queries: list[str]) -> list[str]:
    """Propose word splits supported by the local FTS vocabulary."""
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("CREATE VIRTUAL TABLE temp.vocab USING fts5vocab(main, page_fts, 'row')")
        expanded = list(queries)
        for query in queries:
            for token in re.findall(r"[^\W\d_]+", query.casefold()):
                if len(token) < 6 or db.execute("SELECT 1 FROM vocab WHERE term=?", (token,)).fetchone():
                    continue
                splits = []
                for pos in range(3, len(token) - 2):
                    left, right = token[:pos], token[pos:]
                    rows = db.execute("SELECT term,doc FROM vocab WHERE term IN (?,?)", (left, right)).fetchall()
                    if len(rows) == 2:
                        splits.append((min(r[1] for r in rows), left + " " + right))
                if splits:
                    replacement = max(splits)[1]
                    variant = re.sub(re.escape(token), replacement, query, flags=re.IGNORECASE)
                    if variant not in expanded and len(expanded) < 20:
                        expanded.append(variant)
    return expanded


def clone(index: Path, destination: Path) -> dict:
    """Copy a derived index to a new location without overwriting any database."""
    destination = destination.resolve()
    with closing(sqlite3.connect(index.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as source:
        if source.execute("PRAGMA application_id").fetchone()[0] != 0x4D4D5241:
            raise ValueError("Source is not a derived corpus index")
        root = Path(source.execute("SELECT value FROM settings WHERE key='root'").fetchone()[0])
        if destination == root or any(
            root / folder in destination.parents
            for folder in ("documenti_processati", "risultati", "documenti_da_processare", "raw")
        ):
            raise ValueError("Destination must be outside scanned directories")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb"):
            pass
        try:
            with closing(sqlite3.connect(destination)) as target:
                source.backup(target)
        except Exception:
            destination.unlink()
            raise
    return {"index": str(destination), "status": "copied"}


def research(index: Path, goal: str, variants: list[str], database: Path | None, campaign: str, *,
             limit: int | None = None) -> dict:
    """Compare local hits with existing evidence; checkpoint only in the derived index."""
    if limit is not None and (type(limit) is not int or not 1 <= limit <= 20):
        raise ValueError("Research result limit must be between 1 and 20")
    queries = expand_queries(index, [goal, *variants])
    result = search(index, queries, limit=limit) if limit is not None else search(index, queries)
    if limit is not None:
        result["hits"] = result["hits"][:limit]
    known = {}
    if database:
        if not database.is_file() or database.resolve() == index.resolve():
            raise ValueError("Existing distinct evidence database required")
        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            for hit in result["hits"]:
                doc = hit["document_id"]
                if doc not in known:
                    records = [dict(row) for row in db.execute(
                        "SELECT record_id, record_kind, review_status, payload_hash FROM evidence_records "
                        "WHERE source_document_id=? ORDER BY record_id", (doc,)
                    )] if doc else []
                    kinds = dict(
                        db.execute(
                            "SELECT record_kind,count(*) FROM evidence_records "
                            "WHERE source_document_id=? GROUP BY record_kind",
                            (doc,),
                        ).fetchall()
                    )
                    known[doc] = {
                        "registered": bool(
                            doc and db.execute("SELECT 1 FROM source_documents WHERE document_id=?", (doc,)).fetchone()
                        ),
                        "record_count": sum(kinds.values()) if doc else 0,
                        "record_kinds": kinds if doc else {},
                        "records": records,
                        "identity_bound": bool(doc),
                    }
                    memory = known[doc]
                    memory["status"] = (
                        "unbound" if not doc else "registered" if memory["registered"]
                        else "associated_only" if memory["record_count"] else "not_registered"
                    )
        for hit in result["hits"]:
            hit["evidence_memory"] = known[hit["document_id"]]
    else:
        for hit in result["hits"]:
            hit["evidence_memory"] = {"status": "not_checked"}
    result.update(goal=goal, campaign_id=campaign, evidence_database=str(database.resolve()) if database else None)
    if campaign:
        with closing(sqlite3.connect(index)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS discovery_checkpoints(campaign TEXT PRIMARY KEY, digest TEXT, payload TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS discovery_checkpoint_versions("
                "campaign TEXT, digest TEXT, payload TEXT, PRIMARY KEY(campaign,digest))"
            )
            db.execute(
                "INSERT OR IGNORE INTO discovery_checkpoint_versions "
                "SELECT campaign,digest,payload FROM discovery_checkpoints WHERE campaign=?", (campaign,)
            )
            payload = json.dumps(result, ensure_ascii=False, sort_keys=True)
            checksum = digest(payload.encode())
            db.execute("INSERT OR IGNORE INTO discovery_checkpoint_versions VALUES(?,?,?)", (campaign, checksum, payload))
            db.execute(
                "INSERT OR REPLACE INTO discovery_checkpoints VALUES(?,?,?)",
                (campaign, checksum, payload),
            )
    return result
