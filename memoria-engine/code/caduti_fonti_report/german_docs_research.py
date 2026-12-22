"""Bounded public hierarchy research for German Docs in Russia."""
from __future__ import annotations

import json
import re
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from .document_analysis.german_docs_downloader import _extract_page_ids, _NodeLinkParser
from .document_analysis.manual_registration import register_manual_document
from .http_utils import USER_AGENT, build_secure_opener, fetch_text_with_opener, secure_urlopen, transport_diagnostic

ROOT = "https://wwii.germandocsinrussia.org/ru/nodes/1-fond-500"
HOST = "wwii.germandocsinrussia.org"


class _PublicRedirectsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("redirect_not_bounded")


def _text(url: str, timeout: int) -> str:
    return fetch_text_with_opener(build_secure_opener(_PublicRedirectsOnly()), url, timeout)


def _node_url(base: str, url: str) -> str:
    value = urljoin(base, url)
    parsed = urlsplit(value)
    if parsed.scheme != "https" or parsed.netloc != HOST or not re.fullmatch(r"/ru/nodes/[A-Za-z0-9_-]+/?", parsed.path):
        return ""
    if parsed.query or parsed.fragment:
        return ""
    return value


def _links(base: str, content: str) -> list[dict[str, str]]:
    parser = _NodeLinkParser(base_url=base)
    parser.feed(content)
    result = []
    seen = set()
    for node in parser.nodes:
        url = _node_url(base, node["url"])
        if url and url not in seen:
            seen.add(url)
            result.append({"url": url, "label": node["label"]})
    return result


def _image(url: str, timeout: int) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with secure_urlopen(request, timeout=timeout, opener=build_secure_opener(_PublicRedirectsOnly())) as response:
        if urlsplit(response.geturl()).netloc != HOST:
            raise ValueError("unexpected_redirect")
        data = response.read(25_000_001)
    if len(data) > 25_000_000 or not data.startswith(b"\xff\xd8\xff"):
        raise ValueError("response_is_not_a_bounded_jpeg")
    return data


def research(*, inventory: str, terms: list[str], output: Path, max_pages: int = 1, collection_term: str = "",
             start_page: int = 1, catalog_only: bool = False, fetch=_text, image_fetch=_image, delay: float = 1.0) -> dict:
    if (inventory and not re.fullmatch(r"[0-9]{1,8}", inventory)) or not (inventory or collection_term.strip()) or not terms or any(not t.strip() for t in terms):
        raise ValueError("inventory or collection term and nonempty search terms required")
    if not 1 <= max_pages <= 3:
        raise ValueError("max_pages must be between 1 and 3")
    if not 1 <= start_page <= 10000:
        raise ValueError("start_page must be between 1 and 10000")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    report = {"source_id": "german_docs_in_russia_wwii", "accessed_at": datetime.now(UTC).isoformat(),
              "inventory": inventory, "collection_term": collection_term, "terms": terms, "max_pages": max_pages,
              "start_page": start_page, "catalog_only": catalog_only, "review_status": "unreviewed",
              "claim_eligible": False, "visited": [], "candidates": [], "documents": [], "status": "started"}

    def visit(url: str) -> str:
        if report["visited"] and delay:
            time.sleep(delay)
        report["visited"].append(url)
        return fetch(url, 20)

    try:
        root = visit(ROOT)
        pattern = re.compile(rf"(?:опись|opis)\s*[-– ]*{re.escape(inventory)}(?![0-9])" if inventory else r"(?:опись|opis)\s*[-– ]*\d+", re.I)
        inventories = [n for n in _links(ROOT, root) if pattern.search(n["label"] + " " + n["url"].replace("-", " "))
                       and (not collection_term or collection_term.casefold() in n["label"].casefold())]
        if not inventory and 1 <= len(inventories) <= 3:
            # Search a small explicit collection without choosing an inventory by position.
            files = []
            for item in inventories:
                content = visit(item["url"])
                for node in _links(item["url"], content):
                    if re.search(r"(?:дело|delo)", node["label"] + " " + node["url"], re.I):
                        files.append({**node, "inventory_url": item["url"]})
            report["inventory_candidates"] = inventories
            report["inventory_file_count"] = len(files)
            report["inventory_files"] = files[:200]
            candidates = [n for n in files if all(t.casefold() in n["label"].casefold() for t in terms)]
            report["candidates"] = candidates
            if catalog_only:
                report["status"] = "catalog_matches" if candidates else "no_matching_file"
            elif len(candidates) != 1:
                report["status"] = "no_matching_file" if not candidates else "file_ambiguous"
            else:
                node = candidates[0]
                parent = node["inventory_url"]
                match = re.search(r"(?:опись|opis)\s*[-– ]*(\d+)", parent.replace("-", " "), re.I)
                if not match:
                    raise ValueError("inventory_reference_missing")
                inventory = match.group(1)
                report["inventory"] = inventory
                _acquire(report, node, parent, inventory, visit, image_fetch, output, max_pages, delay, start_page)
        elif not inventory and len(inventories) > 3:
            report["status"] = "inventory_ambiguous"
            report["inventory_candidates"] = inventories[:200]
        elif len(inventories) != 1:
            report["status"] = "inventory_missing" if not inventories else "inventory_ambiguous"
            report["inventory_candidates"] = inventories
        else:
            parent = inventories[0]["url"]
            content = visit(parent)
            files = [n for n in _links(parent, content)
                     if re.search(r"(?:дело|delo)", n["label"] + " " + n["url"], re.I)]
            report["inventory_file_count"] = len(files)
            report["inventory_files"] = files[:200]
            candidates = [n for n in files if all(t.casefold() in n["label"].casefold() for t in terms)]
            report["candidates"] = candidates
            if catalog_only:
                report["status"] = "catalog_matches" if candidates else "no_matching_file"
            elif len(candidates) != 1:
                report["status"] = "no_matching_file" if not candidates else "file_ambiguous"
            else:
                node = candidates[0]
                _acquire(report, node, parent, inventory, visit, image_fetch, output, max_pages, delay, start_page)
    except Exception as exc:
        report["status"] = "error"
        report["error"] = transport_diagnostic(exc)
    (output / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def _acquire(report, node, parent, inventory, visit, image_fetch, output, max_pages, delay, start_page):
    pages = _extract_page_ids(visit(node["url"]))
    report["page_count_detected"] = len(pages)
    report["status"] = "page_out_of_range" if start_page > len(pages) else "acquired"
    for number, page_id in enumerate(pages[start_page - 1:start_page - 1 + max_pages], start_page):
        if delay:
            time.sleep(delay)
        url = f"https://{HOST}/pages/{page_id}/zooms/7"
        data = image_fetch(url, 20)
        if not data.startswith(b"\xff\xd8\xff"):
            raise ValueError("response_is_not_a_jpeg")
        path = output / f"page-{number:04d}-{page_id}.jpg"
        path.write_bytes(data)
        ref = f"Fond 500, Opis {inventory}, {node['label']}, page {number}, id {page_id}"
        registration = register_manual_document(file_path=path, source_id=report["source_id"],
            title=f"{node['label']} — page {number}", url=url, archival_reference=ref,
            review_status="unreviewed", sidecar_path=path.with_suffix(".jpg.document.yaml"),
            extra_metadata={"node_url": node["url"], "inventory_url": parent, "claim_eligible": False})
        report["documents"].append(registration["document"])


def run_cli(args) -> int:
    if not args.execute:
        print("Use --execute to authorize the bounded public request.")
        return 2
    output = Path(args.output).resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[3]):
        print("Research output must be outside the repository.")
        return 2
    try:
        from .document_analysis.bibliographic_discovery import authorize_cli_dispatch, finish_cli_dispatch
        authorize_cli_dispatch(args, "german-docs-research", {
            "inventory": args.inventory, "collection_term": args.collection_term, "terms": args.term,
            "max_pages": args.max_pages, "start_page": args.start_page, "catalog_only": args.catalog_only})
        report = research(inventory=args.inventory, collection_term=args.collection_term, terms=args.term,
                          output=Path(args.output), max_pages=args.max_pages, start_page=args.start_page,
                          catalog_only=args.catalog_only)
        finish_cli_dispatch(args, "failed" if report["status"] == "error" else "completed")
    except (ValueError, OSError) as exc:
        print(str(exc))
        return 2
    print(json.dumps({"status": report["status"], "documents": len(report["documents"]), "output": args.output}))
    return 0 if report["status"] in {"acquired", "catalog_matches"} else 2
