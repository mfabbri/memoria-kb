"""One-request BnF SRU metadata search and offline, source-bound audit."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request
from xml.etree import ElementTree as ET

import yaml

from ..http_utils import build_secure_opener, secure_urlopen
from .bibliographic_campaign import NoRedirect
from .bibliographic_institutional_evidence import publication_source_packet
from .bibliographic_publication_audit import _words

ENDPOINT = "https://catalogue.bnf.fr/api/SRU"
SRU = "{http://www.loc.gov/zing/srw/}"
MARC = "{info:lc/xmlns/marcxchange-v2}"
MAX_BYTES = 2_000_000


def _digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _validate(config: dict) -> str:
    query = config.get("query")
    if (config.get("authorized") is not True or config.get("source_id") != "bnf_catalogue"
            or type(config.get("max_requests")) is not int or config["max_requests"] != 1
            or type(config.get("max_records")) is not int or not 1 <= config["max_records"] <= 10
            or type(config.get("timeout_seconds")) is not int or not 1 <= config["timeout_seconds"] <= 20
            or not isinstance(query, str) or not re.fullmatch(
                r'bib\.title all "[^"\x00-\x1f]{3,180}"(?: and bib\.anywhere all "[^"\x00-\x1f]{3,80}")?', query)):
        raise ValueError("Invalid bounded BnF configuration")
    registry = Path(__file__).resolve().parents[4] / "memoria-sources/registry/camalanca_fonti.yaml"
    sources = yaml.safe_load(registry.read_text(encoding="utf-8"))["sources"]
    source = next((row for row in sources if row["id"] == "bnf_catalogue"), {})
    capabilities = source.get("bibliographic_capabilities", {})
    if capabilities.get("endpoint") != ENDPOINT or capabilities.get("search") is not True:
        raise ValueError("BnF source is not registered for this endpoint")
    return ENDPOINT + "?" + urlencode({"version": "1.2", "operation": "searchRetrieve",
        "query": query, "startRecord": 1, "maximumRecords": config["max_records"],
        "recordSchema": "unimarcxchange"})


def _fetch(url: str, timeout: int) -> bytes:
    request = Request(url, headers={"User-Agent": "Memoria/0.1 bibliographic-discovery",
                                   "Accept": "application/xml, text/xml"})
    with secure_urlopen(request, timeout=timeout, opener=build_secure_opener(NoRedirect())) as response:
        if response.headers.get_content_type() not in {"application/xml", "text/xml"}:
            raise ValueError("Expected BnF XML metadata")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("BnF metadata exceeds byte limit")
    return raw


def _parse(raw: bytes, limit: int) -> dict:
    if len(raw) > MAX_BYTES or b"\x00" in raw or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("Unsafe or oversized SRU XML")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError("Malformed SRU XML") from exc
    if root.tag != SRU + "searchRetrieveResponse":
        raise ValueError("Unexpected SRU response root")
    diagnostics = root.find(SRU + "diagnostics")
    if diagnostics is not None:
        raise ValueError("SRU diagnostic: " + " ".join(diagnostics.itertext())[:300])
    count_text = root.findtext(SRU + "numberOfRecords", "")
    if not count_text.isdigit():
        raise ValueError("Missing SRU result count")
    total = int(count_text)
    records = root.findall(SRU + "records/" + SRU + "record")
    if len(records) != min(total, limit):
        raise ValueError("Incomplete bounded SRU response")
    rows = []
    for position, wrapper in enumerate(records, 1):
        if wrapper.findtext(SRU + "recordPosition", str(position)) != str(position):
            raise ValueError("Unexpected SRU record position")
        record = wrapper.find(SRU + "recordData/" + MARC + "record")
        if record is None:
            raise ValueError("Missing MarcXchange record")
        identifier = record.findtext(MARC + "controlfield[@tag='001']")
        if not identifier or not identifier.strip():
            raise ValueError("Missing BnF record identifier")
        fields = {}
        for field in record.findall(MARC + "datafield"):
            tag = field.get("tag", "")
            if tag in {"010", "200", "205", "210", "214", "215", "700", "701", "702", "710", "711", "712", "856"}:
                fields.setdefault(tag, []).append([
                    {"code": sub.get("code"), "value": sub.text or ""}
                    for sub in field.findall(MARC + "subfield")])
        titles = [sub["value"] for field in fields.get("200", []) for sub in field if sub["code"] == "a"]
        rows.append({"position": position, "source_record_id": identifier.strip(),
                     "titles": titles, "unimarc_fields": fields,
                     "record_xml_sha256": hashlib.sha256(ET.tostring(record)).hexdigest(),
                     "source_document_id": None, "provenance": "BnF SRU UNIMARC metadata",
                     "confidence": "unknown", "review_status": "unreviewed", "claim_eligible": False})
    return {"record_count": total, "records_read": len(rows), "records": rows}


def run_bnf_search(config: dict, run_dir: Path, *, fetch=_fetch) -> dict:
    url = _validate(config)
    run_dir.mkdir(parents=True, exist_ok=True)
    report_path = run_dir / "bnf-report.json"
    ledger_path = run_dir / "bnf-ledger.json"
    if report_path.exists():
        audit_bnf_run({"run_dir": str(run_dir)})
        saved = json.loads((run_dir / "bnf-config.json").read_bytes())
        if saved != config:
            raise ValueError("Existing BnF run configuration differs")
        return json.loads(report_path.read_bytes())
    ledger = {"type": "BnFAccessLedger", "source_id": "bnf_catalogue", "config_sha256": _digest(config),
              "attempts": [{"at": datetime.now(UTC).isoformat(), "url": url}],
              "max_requests": 1, "further_attempts_authorized": False}
    # Exclusive creation owns the attempt, including concurrent or interrupted starts.
    with ledger_path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(ledger, ensure_ascii=False, indent=2))
    (run_dir / "bnf-config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {"type": "BnFBibliographicSearchReport", "source_id": "bnf_catalogue",
              "config_sha256": _digest(config), "query": config["query"], "request_url": url,
              "requests": 1, "record_count": None, "records_read": 0, "records": [],
              "response_sha256": None, "source_document_id": None, "claim_eligible": False,
              "review_status": "unreviewed", "confidence": "unknown"}
    try:
        raw = fetch(url, config["timeout_seconds"])
        if not isinstance(raw, bytes):
            raise ValueError("Expected raw XML bytes")
        (run_dir / "bnf-response.xml").write_bytes(raw)
        report["response_sha256"] = hashlib.sha256(raw).hexdigest()
        report.update(_parse(raw, config["max_records"]), status="completed")
    except (OSError, ValueError) as exc:
        report.update(status="failed", error_type=type(exc).__name__, error=str(exc)[:500])
    temp = report_path.with_suffix(".tmp")
    temp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(report_path)
    return report


def audit_bnf_run(manifest: dict) -> dict:
    run_dir = Path(manifest["run_dir"])
    config = json.loads((run_dir / "bnf-config.json").read_bytes())
    url = _validate(config)
    ledger = json.loads((run_dir / "bnf-ledger.json").read_bytes())
    report = json.loads((run_dir / "bnf-report.json").read_bytes())
    digest = _digest(config)
    if (ledger.get("config_sha256") != digest or report.get("config_sha256") != digest
            or ledger.get("source_id") != "bnf_catalogue" or report.get("source_id") != "bnf_catalogue"
            or ledger.get("max_requests") != 1 or report.get("requests") != 1
            or ledger.get("further_attempts_authorized") is not False
            or len(ledger.get("attempts", [])) != 1 or ledger["attempts"][0].get("url") != url
            or report.get("request_url") != url or report.get("query") != config["query"]
            or report.get("claim_eligible") is not False or report.get("source_document_id") is not None
            or report.get("review_status") != "unreviewed" or report.get("status") not in {"completed", "failed"}):
        raise ValueError("BnF config/ledger/report mismatch")
    raw_path = run_dir / "bnf-response.xml"
    parsed = None
    if raw_path.exists():
        raw = raw_path.read_bytes()
        if report.get("response_sha256") != hashlib.sha256(raw).hexdigest():
            raise ValueError("BnF response hash mismatch")
        try:
            parsed = _parse(raw, config["max_records"])
        except ValueError:
            if report["status"] == "completed":
                raise
    elif report.get("response_sha256") is not None or report["status"] == "completed":
        raise ValueError("Missing BnF response")
    if report["status"] == "completed":
        if parsed is None or any(report.get(key) != value for key, value in parsed.items()):
            raise ValueError("BnF report differs from cached XML")
    elif (report.get("records") != [] or report.get("records_read") != 0
          or report.get("record_count") is not None or not report.get("error_type") or parsed is not None):
        raise ValueError("Invalid failed BnF report")
    result = {"type": "BnFSearchAudit", "source_id": "bnf_catalogue", "query": config["query"],
              "search_status": report["status"], "records": report["records"],
              "record_count": report["record_count"], "records_read": report["records_read"],
              "network_used": False, "source_document_id": None, "claim_eligible": False,
              "review_status": "unreviewed", "confidence": "unknown",
              "artifact_sha256": {name: hashlib.sha256((run_dir / name).read_bytes()).hexdigest()
                  for name in ("bnf-config.json", "bnf-ledger.json", "bnf-report.json")}}
    if raw_path.exists():
        result["artifact_sha256"]["bnf-response.xml"] = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    if "publication_manifest" in manifest:
        packet = publication_source_packet(manifest["publication_manifest"])
        targets = {"pdf_title": packet["pdf_title"], "institutional_title": packet["institutional_title"]}
        result["publication_packet_sha256"] = packet["packet_sha256"]
        result["target_titles"] = targets
        result["title_candidates"] = [row for row in report["records"]
            if any(_words(title) == _words(target) for title in row["titles"] for target in targets.values())]
        result["edition_identity_status"] = "unresolved"
        result["independent_extent_status"] = "unresolved"
        result["independent_credits_status"] = "unresolved"
    result["audit_sha256"] = _digest(result)
    return result
