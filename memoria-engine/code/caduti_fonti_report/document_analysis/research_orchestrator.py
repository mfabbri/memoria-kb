"""Deterministic, fail-closed orchestration over persistent Research State."""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from . import research_state
from .bibliographic_discovery import bounded_runner_cost
from .rcp_claim_proposals import check_claims, valid_claim_payload
from .rcp_reading import STOP_STATUSES, consult_url, consultation_plan, read_corpus_pages, valid_read_payload
from .rcp_source_search import search_source, search_url

RUNNER_SOURCES = {
    "campaign-run": ("open_library", "bibliographic_campaign", "run_campaign"),
    "google-books-search": ("google_books", "bibliographic_title_search", "run_title_search"),
    "archive-title-search": ("internet_archive", "bibliographic_title_search", "run_title_search"),
    "bnf-search": ("bnf_catalogue", "bibliographic_bnf", "run_bnf_search"),
}
_LOCAL_RUNNER = "local-deduplicate"
_LOCAL_DOCUMENT_RUNNER = "local-evidence-document"
_LOCAL_CORPUS_RUNNER = "local-corpus-research"
_DOCUMENT_ACQUIRE_RUNNER = "rcp-public-document-acquire"
_CORPUS_READ_RUNNER = "local-corpus-read"
_CONSULT_RUNNER = "rcp-public-consult"
_CLAIM_RUNNER = "local-claim-propose"
_SEARCH_RUNNER = "rcp-source-search"
_REQUEST_RUNNERS = (_CONSULT_RUNNER, _SEARCH_RUNNER)
# Searches and consultations return nothing a person can review: they never open a review wait.
_NO_REVIEW_WAIT_RUNNERS = frozenset({*RUNNER_SOURCES, _CONSULT_RUNNER, _SEARCH_RUNNER})


def opens_review_wait(outcome: dict) -> bool:
    """Whether an outcome leaves its track waiting for a person."""
    status, result = str(outcome.get("status", "")), outcome.get("result")
    if status == "AWAITING_REVIEW":
        return True
    return status == "SUCCEEDED" and (
        outcome.get("runner") == _CLAIM_RUNNER
        or outcome.get("network") is True and outcome.get("runner") not in _NO_REVIEW_WAIT_RUNNERS
        or isinstance(result, dict) and result.get("source_document_review_status") in {"unreviewed", "pending"})


def _safe_storage_error(prefix: str, exc: Exception) -> str:
    """Return a stable diagnostic class without persisting paths or exception text."""
    if isinstance(exc, PermissionError):
        return prefix + "_permission_denied"
    if isinstance(exc, FileNotFoundError):
        return prefix + "_unavailable"
    if isinstance(exc, sqlite3.Error):
        return prefix + "_database_error"
    return prefix + "_invalid"


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _registry(path: Path) -> dict[str, dict[str, Any]]:
    try:
        value = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError("Source registry unavailable or invalid") from exc
    rows = value.get("sources") if isinstance(value, dict) else None
    if not isinstance(rows, list):
        raise ValueError("Source registry sources list is required")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("Source registry contains an invalid entry")
        source_id = row["id"]
        if source_id in result:
            raise ValueError("Source registry contains duplicate IDs")
        result[source_id] = row
    return result


class CapabilityResolver:
    """Resolve existing code, registry capability, mandate scope and runtime."""

    def __init__(self, source_registry: Path):
        self.source_registry_path = Path(source_registry).expanduser().resolve()
        self.sources = _registry(self.source_registry_path)

    @staticmethod
    def _runtime_available(runner: str) -> bool:
        if runner == _DOCUMENT_ACQUIRE_RUNNER:
            try:
                from . import rcp_document_acquisition
            except (ImportError, OSError):
                return False
            repository_root = Path(__file__).resolve().parents[4]
            module_path = Path(rcp_document_acquisition.__file__).resolve()
            return (Path(sys.executable).is_file() and module_path.is_relative_to(repository_root)
                    and callable(getattr(rcp_document_acquisition, "acquire_public_document", None)))
        if runner in _REQUEST_RUNNERS:
            return Path(sys.executable).is_file()
        item = RUNNER_SOURCES.get(runner)
        if not item:
            return False
        _, module_name, callable_name = item
        try:
            module = importlib.import_module("." + module_name, __package__)
        except (ImportError, OSError):
            return False
        repository_root = Path(__file__).resolve().parents[4]
        module_path = Path(getattr(module, "__file__", "")).resolve()
        return (Path(sys.executable).is_file() and module_path.is_relative_to(repository_root)
                and callable(getattr(module, callable_name, None)))

    def resolve(self, proposal: dict[str, Any], mandate_scope: dict[str, Any], *,
                runtime_verified: bool = False, campaign_config: dict[str, Any] | None = None,
                evidence_store: Path | None = None) -> dict[str, Any]:
        runner = proposal.get("runner")
        capability = proposal.get("capability")
        payload = proposal.get("payload")
        if not isinstance(payload, dict) or not isinstance(runner, str) or not isinstance(capability, str):
            return {"status": "BLOCKED", "blockers": ["invalid_action"]}
        allowed_runners = mandate_scope.get("allowed_runners", [])
        allowed_sources = mandate_scope.get("allowed_sources", [])
        if runner == _LOCAL_RUNNER:
            if capability != _LOCAL_RUNNER or not isinstance(payload.get("items"), list):
                return {"status": "BLOCKED", "blockers": ["invalid_local_action"]}
            if runner not in allowed_runners or payload.get("source_id"):
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            return {"status": "READY", "runner": runner, "source_id": None,
                    "network": False, "max_cost": 0, "blockers": []}

        if runner == _LOCAL_DOCUMENT_RUNNER:
            document_id = payload.get("source_document_id")
            if (capability != _LOCAL_DOCUMENT_RUNNER or set(payload) != {"source_document_id"}
                    or not isinstance(document_id, str) or not document_id.strip()
                    or document_id != document_id.strip() or len(document_id) > 512
                    or "://" in document_id or "/" in document_id or "\\" in document_id):
                return {"status": "BLOCKED", "blockers": ["invalid_local_document_action"]}
            if runner not in allowed_runners:
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            return {"status": "READY", "runner": runner, "source_id": None,
                    "network": False, "max_cost": 0, "blockers": []}

        if runner == _CORPUS_READ_RUNNER and (capability != runner or not valid_read_payload(payload)):
            return {"status": "BLOCKED", "blockers": ["invalid_local_corpus_read_payload"]}

        if runner == _CLAIM_RUNNER and (capability != runner or not valid_claim_payload(payload)):
            return {"status": "BLOCKED", "blockers": ["invalid_claim_payload"]}

        if runner in {_LOCAL_CORPUS_RUNNER, _CORPUS_READ_RUNNER, _CLAIM_RUNNER}:
            goal, variants = payload.get("goal"), payload.get("variants")
            limit, expected_fingerprint = payload.get("limit", 10), payload.get("index_fingerprint")
            if runner == _LOCAL_CORPUS_RUNNER and (capability != _LOCAL_CORPUS_RUNNER
                    or not {"goal", "variants"}.issubset(payload)
                    or not set(payload).issubset({"goal", "variants", "limit", "index_fingerprint"})
                    or not isinstance(goal, str) or not goal or goal != goal.strip() or len(goal) > 500
                    or "\x00" in goal or not isinstance(variants, list) or len(variants) > 4
                    or any(not isinstance(item, str) or not item or item != item.strip()
                           or len(item) > 500 or "\x00" in item for item in variants)
                    or len(set(variants)) != len(variants)
                    or type(limit) is not int or not 1 <= limit <= 20
                    or (expected_fingerprint is not None and
                        (not isinstance(expected_fingerprint, str) or len(expected_fingerprint) != 64
                         or any(char not in "0123456789abcdef" for char in expected_fingerprint)))):
                return {"status": "BLOCKED", "blockers": ["invalid_local_corpus_payload"]}
            if runner not in allowed_runners:
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            memory = mandate_scope.get("memory")
            campaign_memory = campaign_config.get("memory") if isinstance(campaign_config, dict) else None
            authorized_index = memory.get("local_corpus_index") if isinstance(memory, dict) else None
            authorized_database = memory.get("database") if isinstance(memory, dict) else None
            authorized_workspace = memory.get("workspace_root") if isinstance(memory, dict) else None
            configured_index = (campaign_memory.get("local_corpus_index")
                                if isinstance(campaign_memory, dict) else None)
            configured_database = campaign_memory.get("database") if isinstance(campaign_memory, dict) else None
            configured_workspace = campaign_memory.get("workspace_root") if isinstance(campaign_memory, dict) else None
            if (not isinstance(authorized_index, str) or not authorized_index.strip()
                    or authorized_index != authorized_index.strip()
                    or not isinstance(configured_index, str) or not configured_index.strip()
                    or configured_index != configured_index.strip()
                    or not isinstance(configured_database, str) or not configured_database.strip()
                    or configured_database != configured_database.strip()
                    or not isinstance(authorized_database, str) or not authorized_database.strip()
                    or authorized_database != authorized_database.strip()
                    or not isinstance(configured_workspace, str) or not configured_workspace.strip()
                    or configured_workspace != configured_workspace.strip()
                    or not isinstance(authorized_workspace, str) or not authorized_workspace.strip()
                    or authorized_workspace != authorized_workspace.strip()
                    or not Path(authorized_index).expanduser().is_absolute()
                    or not Path(configured_index).expanduser().is_absolute()
                    or not Path(configured_database).expanduser().is_absolute()
                    or not Path(authorized_database).expanduser().is_absolute()
                    or not Path(configured_workspace).expanduser().is_absolute()
                    or not Path(authorized_workspace).expanduser().is_absolute()):
                return {"status": "BLOCKED", "blockers": ["local_corpus_index_not_authorized"]}
            try:
                if Path(authorized_index).expanduser().resolve() != Path(configured_index).expanduser().resolve():
                    return {"status": "BLOCKED", "blockers": ["local_corpus_index_not_authorized"]}
                if Path(authorized_workspace).expanduser().resolve() != Path(configured_workspace).expanduser().resolve():
                    return {"status": "BLOCKED", "blockers": ["local_corpus_workspace_not_authorized"]}
                if Path(authorized_database).expanduser().resolve() != Path(configured_database).expanduser().resolve():
                    return {"status": "BLOCKED", "blockers": ["local_corpus_evidence_store_not_authorized"]}
                if evidence_store is None or not Path(evidence_store).is_file():
                    return {"status": "BLOCKED", "blockers": ["bound_evidence_store_unavailable"]}
                if Path(configured_database).expanduser().resolve() != Path(evidence_store).expanduser().resolve():
                    return {"status": "BLOCKED", "blockers": ["local_corpus_evidence_store_binding_mismatch"]}
                configured_index = Path(authorized_index).expanduser()
                if not configured_index.is_absolute():
                    return {"status": "BLOCKED", "blockers": ["local_corpus_index_path_invalid"]}
                index = configured_index.resolve(strict=True)
                repository_root = Path(__file__).resolve().parents[4]
                if not index.is_file() or index.is_relative_to(repository_root):
                    return {"status": "BLOCKED", "blockers": ["local_corpus_index_unavailable"]}
                from . import local_corpus
                module_path = Path(local_corpus.__file__).resolve()
                if (not module_path.is_relative_to(repository_root)
                        or not callable(getattr(local_corpus, "research", None))):
                    return {"status": "BLOCKED", "blockers": ["local_corpus_runtime_unavailable"]}
                inventory = local_corpus.inventory(index, limit=1, offset=0)
                corpus_root = Path(inventory.get("settings", {}).get("root", "")).expanduser().resolve(strict=True)
                authorized_corpus_root = Path(configured_workspace).expanduser().resolve(strict=True)
                scanned_dirs = ("documenti_processati", "risultati", "documenti_da_processare", "raw")
                if (corpus_root != authorized_corpus_root or corpus_root.is_relative_to(repository_root)
                        or any(index.is_relative_to((corpus_root / folder).resolve()) for folder in scanned_dirs)):
                    return {"status": "BLOCKED", "blockers": ["local_corpus_index_path_invalid"]}
                fingerprint = inventory.get("fingerprint")
                if (inventory.get("settings", {}).get("scope") != "full"
                        or inventory.get("totals", {}).get("text_artifacts", 0) < 1
                        or not isinstance(fingerprint, str) or len(fingerprint) != 64
                        or any(char not in "0123456789abcdef" for char in fingerprint)):
                    return {"status": "BLOCKED", "blockers": ["local_corpus_index_incomplete"]}
                if expected_fingerprint is not None and expected_fingerprint != fingerprint:
                    return {"status": "BLOCKED", "blockers": ["local_corpus_fingerprint_mismatch"]}
            except FileNotFoundError:
                return {"status": "BLOCKED", "blockers": ["local_corpus_index_unavailable"]}
            except Exception as exc:
                return {"status": "BLOCKED",
                        "blockers": [_safe_storage_error("local_corpus_index", exc)],
                        "error_type": type(exc).__name__}
            return {"status": "READY", "runner": runner, "source_id": None,
                    "network": False, "max_cost": 0, "index_reference": str(index),
                    "index_fingerprint": fingerprint, "corpus_root": str(corpus_root), "blockers": []}

        if runner == _CONSULT_RUNNER:
            terms = payload.get("pdf_terms", [])
            if (capability != runner or not {"source_id", "url"}.issubset(payload)
                    or not set(payload).issubset({"source_id", "url", "pdf_terms", "char_offset", "link_offset"})
                    or any(type(payload.get(key, 0)) is not int or payload.get(key, 0) < 0
                           for key in ("char_offset", "link_offset"))
                    or not isinstance(payload["source_id"], str) or not isinstance(payload["url"], str)
                    or not isinstance(terms, list)):
                return {"status": "BLOCKED", "blockers": ["invalid_consultation_payload"]}
            source_id = payload["source_id"]
            if (runner not in allowed_runners or source_id not in allowed_sources
                    or source_id not in mandate_scope.get("consultation_sources", [])):
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            source = self.sources.get(source_id)
            policy = source.get("public_consultation") if isinstance(source, dict) else None
            if not isinstance(policy, dict):
                return {"status": "BLOCKED", "blockers": ["consultation_policy_unavailable"]}
            try:
                consultation_plan(source_id, payload["url"], policy, "resolution", terms)
            except (ValueError, KeyError, TypeError):
                return {"status": "BLOCKED", "blockers": ["consultation_url_outside_source_policy"]}
            if not runtime_verified:
                return {"status": "BLOCKED", "blockers": ["runtime_not_verified"]}
            return {"status": "READY", "runner": runner, "source_id": source_id,
                    "network": True, "max_cost": 1, "resource_policy_verified": True, "blockers": []}

        if runner == _SEARCH_RUNNER:
            if (capability != runner or set(payload) != {"source_id", "fields"}
                    or not isinstance(payload["source_id"], str)):
                return {"status": "BLOCKED", "blockers": ["invalid_source_search_payload"]}
            source_id = payload["source_id"]
            if (runner not in allowed_runners or source_id not in allowed_sources
                    or source_id not in mandate_scope.get("search_sources", [])):
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            source = self.sources.get(source_id)
            try:
                search_url(source if isinstance(source, dict) else {}, payload["fields"])
            except (ValueError, KeyError, TypeError) as error:
                return {"status": "BLOCKED", "blockers": [str(error)]}
            if not runtime_verified:
                return {"status": "BLOCKED", "blockers": ["runtime_not_verified"]}
            return {"status": "READY", "runner": runner, "source_id": source_id,
                    "network": True, "max_cost": 1, "resource_policy_verified": True, "blockers": []}

        if runner == _DOCUMENT_ACQUIRE_RUNNER:
            if (capability != _DOCUMENT_ACQUIRE_RUNNER
                    or set(payload) != {"source_id", "url", "title"}
                    or not all(isinstance(payload.get(key), str) and payload[key] == payload[key].strip()
                               and payload[key] for key in ("source_id", "url", "title"))
                    or len(payload["title"]) > 500 or "\x00" in payload["title"]
                    or payload["url"].casefold().split("?", 1)[0].endswith(".pdf")):
                return {"status": "BLOCKED", "blockers": ["invalid_document_acquisition_payload"]}
            source_id = payload["source_id"]
            if (runner not in allowed_runners or source_id not in allowed_sources
                    or source_id not in mandate_scope.get("document_acquisition_sources", [])):
                return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
            source = self.sources.get(source_id)
            supports = source.get("supports", []) if isinstance(source, dict) else []
            if not isinstance(source, dict) or "document_registration" not in supports:
                return {"status": "BLOCKED", "blockers": ["document_registration_unavailable"]}
            try:
                registry_document = yaml.safe_load(self.source_registry_path.read_text(encoding="utf-8-sig"))
                enabled_sources = registry_document.get("enabled_sources", [])
            except (OSError, yaml.YAMLError, AttributeError):
                return {"status": "BLOCKED", "blockers": ["source_registry_unavailable"]}
            if not isinstance(enabled_sources, list) or source_id not in enabled_sources:
                return {"status": "BLOCKED", "blockers": ["source_not_enabled"]}
            consultation_policy = source.get("public_consultation")
            if not isinstance(consultation_policy, dict):
                return {"status": "BLOCKED", "blockers": ["document_consultation_policy_unavailable"]}
            memory = mandate_scope.get("memory")
            campaign_memory = campaign_config.get("memory") if isinstance(campaign_config, dict) else None
            authorized_database = memory.get("database") if isinstance(memory, dict) else None
            authorized_workspace = memory.get("workspace_root") if isinstance(memory, dict) else None
            authorized_index = memory.get("local_corpus_index") if isinstance(memory, dict) else None
            configured_values = [campaign_memory.get(key) for key in
                                 ("database", "workspace_root", "local_corpus_index")] \
                if isinstance(campaign_memory, dict) else []
            if (not all(isinstance(value, str) and value.strip() and value == value.strip()
                        and Path(value).expanduser().is_absolute()
                        for value in (authorized_database, authorized_workspace, authorized_index, *configured_values))
                    or len(configured_values) != 3 or evidence_store is None or not Path(evidence_store).is_file()):
                return {"status": "BLOCKED", "blockers": ["document_workspace_not_authorized"]}
            try:
                repository_root = Path(__file__).resolve().parents[4]
                bound_database, bound_workspace, bound_index = (Path(value).expanduser().resolve()
                    for value in (authorized_database, authorized_workspace, authorized_index))
                configured_paths = [Path(value).expanduser().resolve() for value in configured_values]
                if (configured_paths != [bound_database, bound_workspace, bound_index]
                        or bound_database != Path(evidence_store).expanduser().resolve()
                        or bound_workspace.is_relative_to(repository_root)
                        or bound_index.is_relative_to(repository_root)
                        or bound_database.is_relative_to(repository_root)
                        or bound_index == bound_database
                        or not bound_workspace.is_dir()):
                    return {"status": "BLOCKED", "blockers": ["document_workspace_not_authorized"]}
            except (OSError, ValueError, RuntimeError):
                return {"status": "BLOCKED", "blockers": ["document_workspace_not_authorized"]}
            if not runtime_verified:
                return {"status": "BLOCKED", "blockers": ["runtime_not_verified"]}
            try:
                from caduti_fonti_report.source_consultation import validate_plan
                validate_plan({"authorization": "persisted-rcp-consent", "max_requests": 1,
                               "allow_browser": False,
                               "items": [{"source_id": source_id, "url": payload["url"], "transport": "http"}]},
                              {source_id: consultation_policy})
            except (OSError, ValueError, KeyError, TypeError):
                return {"status": "BLOCKED", "blockers": ["document_url_outside_source_policy"]}
            return {"status": "READY", "runner": runner, "source_id": source_id,
                    "network": True, "max_cost": 1, "resource_policy_verified": True,
                    "blockers": []}

        native = RUNNER_SOURCES.get(runner)
        if native is None:
            return {"status": "BLOCKED", "blockers": ["unsupported_runner"]}
        expected_source, _, _ = native
        if capability != "search":
            return {"status": "BLOCKED", "blockers": ["unsupported_capability"]}
        source_id = payload.get("source_id")
        if source_id != expected_source:
            return {"status": "BLOCKED", "blockers": ["runner_source_mismatch"]}
        source = self.sources.get(source_id)
        if source is None:
            return {"status": "BLOCKED", "blockers": ["source_not_registered"]}
        caps = source.get("bibliographic_capabilities", {})
        if not isinstance(caps, dict) or caps.get("search") is not True:
            return {"status": "BLOCKED", "blockers": ["source_capability_unavailable"]}
        if runner not in allowed_runners or source_id not in allowed_sources:
            return {"status": "BLOCKED", "blockers": ["mandate_scope_denied"]}
        try:
            _validate_native_payload(runner, payload)
        except (ValueError, KeyError, TypeError):
            return {"status": "BLOCKED", "blockers": ["invalid_runner_payload"]}
        if source.get("query_mode") == "manual_only" and not _manual_query_authorized(
                source_id, payload, mandate_scope):
            return {"status": "BLOCKED", "blockers": ["manual_query_authorization_required"]}
        if not self._runtime_available(runner):
            return {"status": "BLOCKED", "blockers": ["runner_runtime_unavailable"]}
        if not runtime_verified:
            return {"status": "BLOCKED", "blockers": ["runtime_not_verified"]}
        try:
            cost = bounded_runner_cost(runner, payload)
        except (ValueError, KeyError, TypeError):
            return {"status": "BLOCKED", "blockers": ["cost_bound_unverified"]}
        if cost < 1:
            return {"status": "BLOCKED", "blockers": ["cost_bound_unverified"]}
        return {"status": "READY", "runner": runner, "source_id": source_id,
                "network": True, "max_cost": cost, "resource_policy_verified": True, "blockers": []}


def _validate_native_payload(runner: str, payload: dict[str, Any]) -> None:
    """Run the existing native runner's offline input validation before any reservation."""
    if runner == "campaign-run":
        from .bibliographic_campaign import validate_config
        validate_config(payload)
    elif runner in {"google-books-search", "archive-title-search"}:
        from .bibliographic_title_search import _validate
        _validate(payload)
    elif runner == "bnf-search":
        from .bibliographic_bnf import _validate
        _validate(payload)
    else:
        raise ValueError("No native payload validator")


def _manual_query_authorized(source_id: str, payload: dict[str, Any], scope: dict[str, Any]) -> bool:
    """Check legacy exact-query consent or a persisted host mandate's source scope."""
    if source_id == "bnf_catalogue":
        return (scope.get("authorization_id") is not None
                and scope.get("authorization_manifest_sha256") is not None
                and payload.get("query") == scope.get("authorized_query")
                and scope.get("max_requests") == 1)
    host_authorization = scope.get("host_query_authorization")
    if isinstance(host_authorization, dict):
        source_ids = host_authorization.get("source_ids")
        authorization_ref = host_authorization.get("authorization_ref")
        queries = payload.get("queries")
        if queries is None:
            titles = payload.get("titles")
            queries = titles if isinstance(titles, list) else [payload.get("query")]
        return (host_authorization.get("kind") == "structured_host_mandate"
                and isinstance(authorization_ref, str) and authorization_ref.startswith("sha256:")
                and len(authorization_ref) == 71
                and isinstance(source_ids, list) and source_id in source_ids
                and isinstance(queries, list) and bool(queries)
                and all(isinstance(item, str) and item and item == item.strip()
                        and len(item) <= 500 for item in queries))
    bindings = scope.get("manual_queries")
    if not isinstance(bindings, dict) or not isinstance(bindings.get(source_id), list):
        return False
    allowed = bindings[source_id]
    if any(not isinstance(item, str) or not item or item != item.strip() for item in allowed):
        return False
    queries = payload.get("queries")
    if queries is None:
        titles = payload.get("titles")
        queries = titles if isinstance(titles, list) else [payload.get("query")]
    return (isinstance(queries, list) and bool(queries)
            and all(isinstance(item, str) and item in allowed for item in queries))


def native_runner_executors(data_root: Path, *, fetch_by_runner: dict[str, Any] | None = None,
                            evidence_store: Path | None = None, campaign_id: str | None = None,
                            authorization_ref: str | None = None,
                            source_registry: Path | None = None,
                            index_path: Path | None = None) -> dict[str, Any]:
    """Bind only the existing bounded bibliographic runners to stable receipt paths."""
    root = Path(data_root).expanduser().resolve()
    fetch_by_runner = fetch_by_runner or {}

    def run_campaign(payload: dict[str, Any]) -> dict[str, Any]:
        from .bibliographic_campaign import run_campaign as native
        from .bibliographic_discovery import _digest as native_digest
        action_key = _digest(payload)[:24]
        target = root / "risultati" / "runs" / "rcp-open-library" / action_key
        options = {"fetch": fetch_by_runner["campaign-run"]} if "campaign-run" in fetch_by_runner else {}
        report = native(payload, target, **options)
        outcomes = report.get("outcomes", [])
        receipt_ok = (report.get("source_id") == payload.get("source_id")
                      and report.get("config_sha256") == native_digest(payload)
                      and type(report.get("metrics", {}).get("requests")) is int
                      and report["metrics"]["requests"] <= payload.get("max_requests", 0)
                      and (target / "report.json").is_file() and (target / "catalog.json").is_file())
        status = ("indeterminate" if not receipt_ok else
                  "failed" if any(item.get("status") != "completed" for item in outcomes)
                  else "no_result" if outcomes and all(not item.get("records") for item in outcomes)
                  else "completed")
        return {"status": status, "native_report": report, "receipt_directory": str(target),
                "artifact_sha256": {name: hashlib.sha256((target / name).read_bytes()).hexdigest()
                                    for name in ("report.json", "catalog.json") if (target / name).is_file()}}

    def run_title_search(payload: dict[str, Any]) -> dict[str, Any]:
        from .bibliographic_discovery import _digest as native_digest
        from .bibliographic_title_search import run_title_search as native
        action_key = _digest(payload)[:24]
        target = root / "risultati" / "runs" / "rcp-title-search" / action_key
        options = {"fetch": fetch_by_runner[payload["runner"]]} if payload.get("runner") in fetch_by_runner else {}
        # Native title search keys connector identity in its payload, so only the
        # explicitly selected source's existing transport is passed through.
        if not options and payload.get("source_id") in fetch_by_runner:
            options = {"fetch": fetch_by_runner[payload["source_id"]]}
        report = native(payload, target, **options)
        searches = report.get("search_outcomes", [])
        receipt_ok = (report.get("source_id") == payload.get("source_id")
                      and report.get("config_sha256") == native_digest(payload)
                      and type(report.get("metrics", {}).get("requests")) is int
                      and report["metrics"]["requests"] <= payload.get("max_requests", 0)
                      and (target / "title-search-report.json").is_file())
        status = ("indeterminate" if not receipt_ok else
                  "failed" if report.get("status") != "completed" else
                  "no_result" if searches and all(item.get("outcome_classification") == "no_results"
                                                   for item in searches) else "completed")
        return {"status": status, "native_report": report, "receipt_directory": str(target),
                "artifact_sha256": {"title-search-report.json": hashlib.sha256(
                    (target / "title-search-report.json").read_bytes()).hexdigest()}}

    executors = {"campaign-run": run_campaign, "google-books-search": run_title_search,
                 "archive-title-search": run_title_search}
    if evidence_store is not None and campaign_id and authorization_ref and source_registry is not None:
        def acquire_document(payload: dict[str, Any]) -> dict[str, Any]:
            from .rcp_document_acquisition import acquire_public_document

            return acquire_public_document(
                payload, data_root=root, evidence_store=Path(evidence_store),
                index=Path(index_path) if index_path is not None else root / "derived_indexes" / "ocr-search.sqlite",
                campaign_id=campaign_id,
                authorization_ref=authorization_ref, source_registry=Path(source_registry),
            )
        executors[_DOCUMENT_ACQUIRE_RUNNER] = acquire_document
    if campaign_id and authorization_ref and source_registry is not None:
        def consult(payload: dict[str, Any]) -> dict[str, Any]:
            policy = _registry(Path(source_registry))[payload["source_id"]]["public_consultation"]
            options = {"http": fetch_by_runner[_CONSULT_RUNNER]} if _CONSULT_RUNNER in fetch_by_runner else {}
            return consult_url(payload, policy=policy, data_root=root, campaign_id=campaign_id,
                               authorization_ref=authorization_ref, **options)
        executors[_CONSULT_RUNNER] = consult

        def search(payload: dict[str, Any]) -> dict[str, Any]:
            source = _registry(Path(source_registry))[payload["source_id"]]
            options = {"http": fetch_by_runner[_SEARCH_RUNNER]} if _SEARCH_RUNNER in fetch_by_runner else {}
            return search_source(payload, source=source, data_root=root, campaign_id=campaign_id,
                                 authorization_ref=authorization_ref, **options)
        executors[_SEARCH_RUNNER] = search
    return executors


def _at_offsets(result: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    """Carry the window the host asked for; the recorded text and links stay whole."""
    offsets = {key: payload[key] for key in ("char_offset", "link_offset") if key in payload}
    return {**{key: value for key, value in result.items() if key not in {"char_offset", "link_offset"}},
            **offsets}


def feedback_plan_candidates(plan: dict[str, Any], *, track_by_action: dict[str, str]) -> list[dict[str, Any]]:
    """Adapt existing feedback previews while retaining their mandatory review stop."""
    if not isinstance(plan, dict) or plan.get("@type") != "FeedbackSearchPlanSet":
        raise ValueError("FeedbackSearchPlanSet required")
    plan_id = str(plan.get("feedback_search_plan_id") or plan.get("actions_sha256") or "")
    if not plan_id or not isinstance(track_by_action, dict):
        raise ValueError("Feedback plan identity and track bindings required")
    raw_plans = plan.get("plans", [])
    if not isinstance(raw_plans, list):
        raise ValueError("Feedback plan entries must be a list")
    candidates = []
    for item in raw_plans:
        if not isinstance(item, dict):
            continue
        action_id = str(item.get("action_id") or "")
        track_id = track_by_action.get(action_id)
        if not track_id:
            continue
        for source_plan in item.get("source_plans", []):
            if not isinstance(source_plan, dict) or source_plan.get("status") != "planned":
                continue
            source_id = source_plan.get("source_id")
            attempts = source_plan.get("planned_attempts", [])
            for attempt in attempts if isinstance(attempts, list) else []:
                if not isinstance(attempt, dict):
                    continue
                mapped_runner = next((runner for runner, value in RUNNER_SOURCES.items()
                                      if value[0] == source_id), "unsupported")
                query = attempt.get("query_text") or " ".join(
                    str(value) for _, value in sorted((attempt.get("query_fields") or {}).items()))
                candidates.append({
                    "track_id": track_id,
                    "capability": "search",
                    "runner": mapped_runner,
                    "payload": {"source_id": source_id, "query": query, "max_requests": 1,
                                "feedback_search_plan_id": plan_id,
                                "planned_attempt_id": attempt.get("attempt_id")},
                    "reason": "existing feedback search plan; human review required",
                    "review_status": "pending",
                    "priority": attempt.get("priority", 0),
                })
    return candidates


def _local_deduplicate(items: list[Any]) -> list[Any]:
    unique = []
    seen = set()
    for item in items:
        digest = _digest(item)
        if digest not in seen:
            seen.add(digest)
            unique.append(item)
    return unique


def _local_document_context(evidence_store: Path | None, payload: dict[str, Any]) -> dict[str, Any]:
    """Retrieve an exact registered document and retain only compact provenance metadata."""
    if evidence_store is None or not Path(evidence_store).is_file():
        return {"status": "BLOCKED", "blockers": ["bound_evidence_store_unavailable"],
                "claim_promotion": False, "execution_allowed": False}
    # research_integration imports this module for its shared digest helper; defer the import
    # until dispatch to keep the module graph acyclic.
    from .research_integration import retrieve_document_context

    try:
        retrieved = retrieve_document_context(Path(evidence_store), payload["source_document_id"])
    except (OSError, ValueError, sqlite3.Error) as exc:
        return {"status": "BLOCKED", "blockers": ["local_document_retrieval_failed"],
                "error_type": type(exc).__name__, "claim_promotion": False, "execution_allowed": False}
    if retrieved.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": retrieved.get("blockers", ["source_document_unavailable"]),
                "source_document_id": payload["source_document_id"],
                "claim_promotion": False, "execution_allowed": False}
    document = retrieved.get("source_document", {})
    document_payload = document.get("payload", {})
    metadata = document_payload.get("metadata", {}) if isinstance(document_payload, dict) else {}
    records = retrieved.get("linked_records", [])
    return {
        "status": "READY",
        "source_document_id": retrieved["source_document_id"],
        "content_hash": document.get("content_hash"),
        "source_document_review_status": metadata.get("review_status", "unavailable"),
        "linked_evidence_refs": [
            {key: record.get(key) for key in ("record_id", "record_kind", "subject_id", "review_status", "payload_hash")}
            for record in records
        ],
        "linked_record_count": retrieved.get("linked_record_count", 0),
        "claim_promotion": False,
        "canonical_write_allowed": False,
    }


def _local_corpus_recovered_result(index: Path, evidence_store: Path, campaign_id: str,
                                   checkpoint_campaign_id: str, expected_fingerprint: str) -> dict[str, Any]:
    from . import local_corpus

    try:
        recovered = local_corpus.recover_research(index, checkpoint_campaign_id, evidence_store)
    except Exception as exc:
        detail = str(exc).casefold()
        code = ("local_corpus_fingerprint_mismatch" if "fingerprint" in detail or "changed" in detail
                else "local_corpus_checkpoint_invalid")
        return {"status": "BLOCKED", "blockers": [code], "error_type": type(exc).__name__,
                "network_used": False, "claim_eligible": False}
    if recovered.get("status") != "RECOVERED":
        return {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_unavailable"],
                "network_used": False, "claim_eligible": False}
    if recovered.get("corpus_fingerprint") != expected_fingerprint:
        return {"status": "BLOCKED", "blockers": ["local_corpus_fingerprint_mismatch"],
                "network_used": False, "claim_eligible": False}
    checkpoint_digests = recovered.get("checkpoint_digests", [])
    if not checkpoint_digests:
        return {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_unavailable"],
                "network_used": False, "claim_eligible": False}
    hits = []
    for hit in recovered.get("hits", [])[:20]:
        item = dict(hit)
        for provenance in item.get("checkpoint_provenance", []):
            if isinstance(provenance, dict):
                provenance["local_corpus_checkpoint_id"] = provenance.get("campaign_id")
                provenance["campaign_id"] = campaign_id
        text = item.get("text")
        if isinstance(text, str) and len(text) > 4000:
            item["text"] = text[:4000]
            item["text_truncated"] = True
        hits.append(item)
    return {"status": "RECOVERED", "campaign_id": campaign_id,
            "local_corpus_checkpoint_id": checkpoint_campaign_id,
            "index_reference": str(Path(index).resolve()),
            "index_fingerprint": expected_fingerprint,
            "local_corpus_checkpoint_sha256": checkpoint_digests[-1],
            "checkpoint_count": recovered.get("checkpoint_count", 0),
            "evidence_database": str(Path(evidence_store).resolve()),
            "hit_count": recovered.get("hit_count", len(hits)), "hits": hits,
            "network_used": False, "writes": False, "claim_eligible": False}


def _persisted_local_corpus_checkpoint_digest(ledger: Path, campaign_id: str, action_id: str) -> str | None:
    """Return the immutable corpus digest bound to an RCP action checkpoint, if present."""
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(
            "SELECT version,predecessor_sha256,digest,payload_json FROM rcp_checkpoints "
            "WHERE campaign_id=? ORDER BY version", (campaign_id,),
        ).fetchall()
    predecessor = None
    found = []
    for expected_version, row in enumerate(rows, start=1):
        version, prior, digest, encoded = row
        if version != expected_version or prior != predecessor:
            raise ValueError("RCP checkpoint chain is incoherent")
        try:
            payload = json.loads(encoded)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("RCP checkpoint payload is invalid") from exc
        if not isinstance(payload, dict) or _digest(payload) != digest:
            raise ValueError("RCP checkpoint digest mismatch")
        if payload.get("action_id") == action_id:
            result = payload.get("result")
            if isinstance(result, dict):
                value = result.get("local_corpus_checkpoint_sha256")
                if isinstance(value, str):
                    found.append(value)
        predecessor = digest
    if len(set(found)) > 1:
        raise ValueError("RCP action is bound to conflicting corpus checkpoints")
    return found[0] if found else None


def _persisted_local_corpus_action_result(ledger: Path, campaign_id: str, action_id: str) -> dict[str, Any] | None:
    """Return the immutable RCP result for a completed local corpus action."""
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(
            "SELECT version,predecessor_sha256,digest,payload_json FROM rcp_checkpoints "
            "WHERE campaign_id=? ORDER BY version", (campaign_id,),
        ).fetchall()
    predecessor = None
    found = []
    for expected_version, row in enumerate(rows, start=1):
        version, prior, digest, encoded = row
        if version != expected_version or prior != predecessor:
            raise ValueError("RCP checkpoint chain is incoherent")
        try:
            payload = json.loads(encoded)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("RCP checkpoint payload is invalid") from exc
        if not isinstance(payload, dict) or _digest(payload) != digest:
            raise ValueError("RCP checkpoint digest mismatch")
        if payload.get("action_id") == action_id and isinstance(payload.get("result"), dict):
            found.append(payload["result"])
        for outcome in payload.get("outcomes", []):
            if (isinstance(outcome, dict) and outcome.get("action_id") == action_id
                    and isinstance(outcome.get("result"), dict)):
                found.append(outcome["result"])
        predecessor = digest
    unique = {json.dumps(item, ensure_ascii=False, sort_keys=True) for item in found}
    if len(unique) > 1:
        raise ValueError("RCP action is bound to conflicting persisted results")
    return found[0] if found else None


def _persisted_document_acquisition_result(ledger: Path, campaign_id: str, *,
                                           action_id: str | None = None,
                                           source_id: str | None = None,
                                           url: str | None = None) -> dict[str, Any] | None:
    """Find the immutable RCP checkpoint result bound to a document receipt."""
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(
            "SELECT version,predecessor_sha256,digest,payload_json FROM rcp_checkpoints "
            "WHERE campaign_id=? ORDER BY version", (campaign_id,),
        ).fetchall()
    predecessor = None
    found = []
    for expected_version, row in enumerate(rows, start=1):
        version, prior, digest, encoded = row
        if version != expected_version or prior != predecessor:
            raise ValueError("RCP checkpoint chain is incoherent")
        try:
            checkpoint = json.loads(encoded)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("RCP checkpoint payload is invalid") from exc
        if not isinstance(checkpoint, dict) or _digest(checkpoint) != digest:
            raise ValueError("RCP checkpoint digest mismatch")
        candidates = []
        if isinstance(checkpoint.get("result"), dict):
            candidates.append((checkpoint.get("action_id"), checkpoint["result"]))
        candidates += [(item.get("action_id"), item.get("result")) for item in checkpoint.get("outcomes", [])
                       if isinstance(item, dict) and isinstance(item.get("result"), dict)]
        for result_action_id, result in candidates:
            if (isinstance(result, dict)
                    and (action_id is None or result_action_id == action_id)
                    and (source_id is None or result.get("source_id") == source_id)
                    and (url is None or result.get("url") == url)
                    and isinstance(result.get("receipt_sha256"), str)):
                found.append(result)
        predecessor = digest
    unique = {json.dumps(item, ensure_ascii=False, sort_keys=True) for item in found}
    if len(unique) > 1:
        # A document can be indexed again, but the immutable acquisition receipt may not
        # silently change within a campaign.
        digests = {item.get("receipt_sha256") for item in found}
        if len(digests) > 1:
            raise ValueError("RCP action is bound to conflicting document receipts")
    return found[-1] if found else None


def _existing_action_state(ledger: Path, proposal: dict[str, Any]) -> str | None:
    payload = proposal.get("payload")
    if not isinstance(payload, dict):
        return None
    dedup_key = _digest([proposal.get("capability"), proposal.get("runner"), payload])
    action_id = "action:" + _digest([proposal.get("track_id"), dedup_key])[:32]
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT state FROM rcp_actions WHERE action_id=?", (action_id,)).fetchone()
    return row[0] if row else None


def _recover_document_acquisition(proposal: dict[str, Any], campaign_config: dict[str, Any],
                                  campaign_id: str) -> dict[str, Any] | None:
    from .rcp_document_acquisition import document_identity, recover_public_document

    memory = campaign_config.get("memory", {}) if isinstance(campaign_config, dict) else {}
    root = Path(memory["workspace_root"]).expanduser().resolve(strict=True)
    document_id = document_identity(proposal["payload"]["source_id"], proposal["payload"]["url"])
    receipt = root / "risultati" / "rcp-document-acquisitions" / (document_id + ".receipt.json")
    if not receipt.is_file():
        return None
    return recover_public_document(
        proposal["payload"], data_root=root, evidence_store=Path(memory["database"]),
        index=Path(memory["local_corpus_index"]), campaign_id=campaign_id,
    )


def _local_corpus_research(index: Path, evidence_store: Path | None, campaign_id: str,
                           checkpoint_campaign_id: str, payload: dict[str, Any],
                           expected_fingerprint: str,
                           expected_checkpoint_sha256: str | None = None) -> dict[str, Any]:
    """Use the established local corpus research function and verify its checkpoint binding."""
    from . import local_corpus

    if evidence_store is None or not Path(evidence_store).is_file():
        return {"status": "BLOCKED", "blockers": ["bound_evidence_store_unavailable"],
                "network_used": False, "claim_eligible": False}
    index = Path(index).expanduser().resolve()
    evidence = Path(evidence_store).expanduser().resolve()
    if index == evidence:
        return {"status": "BLOCKED", "blockers": ["local_corpus_index_evidence_store_collision"],
                "network_used": False, "claim_eligible": False}
    try:
        with closing(sqlite3.connect(evidence.as_uri() + "?mode=ro", uri=True)) as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('source_documents','evidence_records')"
            )}
        if tables != {"source_documents", "evidence_records"}:
            return {"status": "BLOCKED", "blockers": ["evidence_store_schema_required"],
                    "network_used": False, "claim_eligible": False}
        inventory = local_corpus.inventory(index, limit=1, offset=0)
        if (inventory.get("settings", {}).get("scope") != "full"
                or inventory.get("totals", {}).get("text_artifacts", 0) < 1
                or inventory.get("fingerprint") != expected_fingerprint):
            return {"status": "BLOCKED", "blockers": ["local_corpus_fingerprint_mismatch"],
                    "network_used": False, "claim_eligible": False}
        previous = local_corpus.recover_research(index, checkpoint_campaign_id, evidence)
        if previous.get("status") not in {"NOT_FOUND", "RECOVERED"}:
            return {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_invalid"],
                    "network_used": False, "claim_eligible": False}
        if (previous.get("status") == "RECOVERED"
                and previous.get("corpus_fingerprint") != expected_fingerprint):
            return {"status": "BLOCKED", "blockers": ["local_corpus_fingerprint_mismatch"],
                    "network_used": False, "claim_eligible": False}
    except Exception as exc:
        detail = str(exc).casefold()
        code = ("local_corpus_fingerprint_mismatch" if "fingerprint" in detail or "changed" in detail
                else _safe_storage_error("local_corpus_index", exc))
        return {"status": "BLOCKED", "blockers": [code],
                "error_type": type(exc).__name__, "network_used": False, "claim_eligible": False}

    try:
        previous = local_corpus.recover_research(index, checkpoint_campaign_id, evidence)
        if previous.get("status") == "RECOVERED":
            recovered = _local_corpus_recovered_result(
                index, evidence, campaign_id, checkpoint_campaign_id, expected_fingerprint,
            )
            if recovered.get("status") != "RECOVERED":
                return recovered
            if (expected_checkpoint_sha256 is not None
                    and recovered.get("local_corpus_checkpoint_sha256") != expected_checkpoint_sha256):
                return {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_digest_mismatch"],
                        "network_used": False, "claim_eligible": False}
            result = previous.get("latest_result")
            coverage = result.get("coverage") if isinstance(result, dict) else None
            if (not isinstance(result, dict) or result.get("campaign_id") != checkpoint_campaign_id
                    or result.get("evidence_database") != str(evidence)
                    or not isinstance(coverage, dict) or coverage.get("fingerprint") != expected_fingerprint
                    or not isinstance(result.get("hits"), list)):
                return {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_invalid"],
                        "network_used": False, "claim_eligible": False}
            fingerprint = expected_fingerprint
        elif previous.get("status") != "NOT_FOUND":
            return {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_invalid"],
                    "network_used": False, "claim_eligible": False}
        else:
            if expected_checkpoint_sha256 is not None:
                return {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_unavailable"],
                        "network_used": False, "claim_eligible": False}
            result = local_corpus.research(
                index, payload["goal"], payload["variants"], evidence, checkpoint_campaign_id,
                limit=payload.get("limit", 10),
            )
            fingerprint = result.get("coverage", {}).get("fingerprint")
            if fingerprint != expected_fingerprint:
                return {"status": "BLOCKED", "blockers": ["local_corpus_fingerprint_mismatch"],
                        "network_used": False, "claim_eligible": False}
            recovered = _local_corpus_recovered_result(
                index, evidence, campaign_id, checkpoint_campaign_id, expected_fingerprint,
            )
            if recovered.get("status") != "RECOVERED":
                return recovered
    except Exception as exc:
        return {"status": "FAILED", "blockers": [_safe_storage_error("local_corpus_research", exc)],
                "error_type": type(exc).__name__, "network_used": False, "claim_eligible": False}

    hits = []
    for hit in result.get("hits", [])[:payload.get("limit", 10)]:
        item = dict(hit)
        text = item.get("text")
        if isinstance(text, str) and len(text) > 4000:
            item["text"] = text[:4000]
            item["text_truncated"] = True
        item["checkpoint_provenance"] = [{
            "kind": "local_corpus_checkpoint", "campaign_id": campaign_id,
            "local_corpus_checkpoint_id": checkpoint_campaign_id,
            "checkpoint_sha256": recovered["local_corpus_checkpoint_sha256"],
            "query": item.get("query"), "evidence_database": str(evidence),
            "review_status": (item.get("metadata", {}).get("review_status")
                              if isinstance(item.get("metadata"), dict) else None),
            "evidence_memory": item.get("evidence_memory"),
        }]
        hits.append(item)
    return {"status": "COMPLETED" if hits else "NO_RESULT", "campaign_id": campaign_id,
            "local_corpus_checkpoint_id": checkpoint_campaign_id,
            "goal": result.get("goal"), "queries": result.get("queries", []),
            "index_reference": str(index), "index_fingerprint": fingerprint,
            "local_corpus_checkpoint_sha256": recovered["local_corpus_checkpoint_sha256"],
            "checkpoint_count": recovered["checkpoint_count"],
            "evidence_database": str(evidence), "hit_count": len(hits), "hits": hits,
            "network_used": False, "writes": True, "claim_eligible": False,
            "canonical_write_allowed": False}


def _attempted_consultations(ledger: Path, campaign_id: str) -> list[dict[str, Any]]:
    """Consultations and searches already reserved in this campaign, with the result kept in the checkpoints."""
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        actions = db.execute(
            "SELECT a.action_id,a.payload_json FROM rcp_actions a JOIN rcp_tracks t ON t.track_id=a.track_id "
            "WHERE t.campaign_id=? AND a.runner IN (?,?) AND a.state NOT IN ('PROPOSED','VALIDATED','READY')",
            (campaign_id, *_REQUEST_RUNNERS)).fetchall()
        checkpoints = db.execute("SELECT payload_json FROM rcp_checkpoints WHERE campaign_id=? ORDER BY version",
                                 (campaign_id,)).fetchall()
    results = {}
    for (encoded,) in checkpoints:
        value = json.loads(encoded)
        if value.get("increment_kind") == "network_attempt" and isinstance(value.get("result"), dict):
            results[value.get("action_id")] = value["result"]
    return [{**json.loads(payload), "action_id": action_id,
             "result": results.get(action_id, {"status": "indeterminate"})}
            for action_id, payload in actions]


def dispatch_ready_action(ledger: Path, campaign_id: str, proposal: dict[str, Any], *,
                          source_registry: Path, authorization_ref: str,
                          runtime_verified: bool, checkpoint_increment: bool = False,
                          executor, campaign_config: dict[str, Any] | None = None,
                          evidence_store: Path | None = None) -> dict[str, Any]:
    """Dispatch one action only after persisted consent and the explicit runtime gates."""
    if proposal.get("review_status", "not_required") in {"pending", "unreviewed"}:
        return {"status": "BLOCKED", "blockers": ["review_pending"], "dispatch_allowed": False}
    if not callable(executor):
        return {"status": "BLOCKED", "blockers": ["runner_unavailable"], "dispatch_allowed": False}
    if not runtime_verified:
        return {"status": "BLOCKED", "blockers": ["runtime_not_verified"], "dispatch_allowed": False}
    if not isinstance(authorization_ref, str) or not authorization_ref.strip():
        return {"status": "BLOCKED", "blockers": ["persisted_authorization_required"], "dispatch_allowed": False}
    state = research_state.resume_campaign(ledger, campaign_id)
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        mandate = db.execute("SELECT payload_json,status FROM rcp_mandates WHERE mandate_id=?",
                             (state["mandate_id"],)).fetchone()
    if not mandate or mandate[1] != "active" or json.loads(mandate[0]).get("consent_ref") != authorization_ref:
        return {"status": "BLOCKED", "blockers": ["authorization_binding_mismatch"], "dispatch_allowed": False}
    scope = json.loads(mandate[0]).get("scope", {})
    resolver = CapabilityResolver(source_registry)
    resolution = resolver.resolve(proposal, scope, runtime_verified=True,
                                  campaign_config=campaign_config, evidence_store=evidence_store)
    if resolution["status"] != "READY" or not resolution["network"]:
        return {"status": "BLOCKED", "blockers": resolution.get("blockers", ["network_runner_required"]),
                "dispatch_allowed": False}
    if resolution.get("resource_policy_verified") is not True:
        return {"status": "BLOCKED", "blockers": ["resource_policy_not_verified"], "dispatch_allowed": False}
    action = research_state.create_action(
        ledger, track_id=proposal["track_id"], capability=proposal["capability"], runner=proposal["runner"],
        payload=proposal["payload"], reason=proposal.get("reason", "authorized dispatch"),
    )
    prior_state = action.get("state", "PROPOSED")
    if prior_state not in {"PROPOSED", "VALIDATED", "READY"}:
        return {"status": "BLOCKED", "blockers": ["action_not_dispatchable"],
                "action_state": prior_state, "dispatch_allowed": False}
    research_state.mark_action_ready(
        ledger, action["action_id"], expected_payload_sha256=action["payload_sha256"],
        validated_scope={"capability": True, "source": True, "policy": True},
    )
    attempt_id = str(proposal.get("attempt_id") or ("attempt:" + _digest([campaign_id, action["action_id"]])[:32]))
    reservation = research_state.reserve_action(
        ledger, mandate_id=state["mandate_id"], campaign_id=campaign_id,
        action_id=action["action_id"], attempt_id=attempt_id,
    )
    if reservation["status"] != "reserved" or not reservation["execution_allowed"]:
        return {"status": reservation["status"].upper(), "reservation": reservation,
                "dispatch_allowed": False, "replayed": reservation["status"].startswith("already_")}
    try:
        result = executor(proposal["payload"])
        if not isinstance(result, dict):
            outcome = "INDETERMINATE"
        else:
            outcome = {"completed": "SUCCEEDED", "succeeded": "SUCCEEDED", "no_result": "NO_RESULT",
                       "failed": "FAILED", "denied": "DENIED", "indeterminate": "INDETERMINATE"}.get(
                           str(result.get("status", "")).casefold(), "INDETERMINATE")
    except Exception as exc:
        prefix = ("document_acquisition_storage" if proposal.get("runner") == _DOCUMENT_ACQUIRE_RUNNER
                  else "runner_execution")
        result = {"error_type": type(exc).__name__,
                  "error_code": _safe_storage_error(prefix, exc)}
        outcome = "INDETERMINATE"
    finished = research_state.finish_attempt(ledger, reservation["reservation_id"], outcome=outcome)
    result_payload = {"status": finished["status"].upper(), "action_id": action["action_id"],
            "reservation_id": reservation["reservation_id"], "max_cost_charged": reservation["cost_charged"],
            "result": result, "claim_promotion": False, "dispatch_allowed": True}
    if checkpoint_increment:
        if result_payload["status"] == "SUCCEEDED" and proposal["runner"] not in _NO_REVIEW_WAIT_RUNNERS:
            research_state.set_track_status(ledger, proposal["track_id"], status="awaiting_review")
        state_after = research_state.resume_campaign(ledger, campaign_id)
        budget = research_state.audit(ledger, state["mandate_id"])["mandates"][0]
        version = state_after["checkpoint"]["version"] if state_after.get("checkpoint") else 0
        research_state.append_checkpoint(
            ledger, campaign_id,
            {"increment_kind": "network_attempt", "action_id": action["action_id"],
             "reservation_id": reservation["reservation_id"], "attempt_status": result_payload["status"],
             "result": result, "budget_used": budget["budget_used"],
             "budget_remaining": budget["budget_remaining"], "claim_promotion": False},
            expected_version=version,
        )
    return result_payload


def run_campaign_cycle(ledger: Path, campaign_id: str, proposals: list[dict[str, Any]], *,
                       source_registry: Path, runtime_verified: bool = False,
                       apply: bool = False, evidence_store: Path | None = None,
                       authorization_ref: str | None = None,
                       runner_executors: dict[str, Any] | None = None,
                       proposal_validation: dict[str, Any] | None = None,
                       stop_condition: dict[str, Any] | None = None,
                       suspension_condition: dict[str, str] | None = None,
                       expected_checkpoint_version: int | None = None) -> dict[str, Any]:
    """Validate and run one persisted multi-track increment, isolating action failures."""
    if not isinstance(proposals, list) or any(not isinstance(item, dict) for item in proposals):
        raise ValueError("Action proposals must be objects")
    if expected_checkpoint_version is not None and (
            type(expected_checkpoint_version) is not int or expected_checkpoint_version < 0):
        raise ValueError("Expected checkpoint version is invalid")
    state = research_state.resume_campaign(ledger, campaign_id)
    audit = research_state.audit(ledger, state["mandate_id"])
    audit_status = audit.get("status")
    if audit_status not in {"GO", "READY_OFFLINE"} or not audit.get("mandates"):
        return {"status": "BLOCKED", "blockers": [{"code": "mandate_audit_failed"}],
                "outcomes": [], "dispatch_allowed": False}
    mandate = audit["mandates"][0]
    expected_mandate_status = "paused" if audit_status == "READY_OFFLINE" else "active"
    if mandate.get("status") != expected_mandate_status:
        return {"status": "BLOCKED", "blockers": [{"code": "mandate_status_mismatch"}],
                "outcomes": [], "dispatch_allowed": False}
    remaining = mandate["budget_remaining"]
    prior_checkpoint = state.get("checkpoint")
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT workspace_id,payload_json FROM rcp_mandates WHERE mandate_id=?",
                         (state["mandate_id"],)).fetchone()
        campaign_tracks = {item[0] for item in db.execute(
            "SELECT track_id FROM rcp_tracks WHERE campaign_id=?", (campaign_id,))}
        config_row = db.execute("SELECT payload FROM campaign_mandates WHERE campaign_id=?", (campaign_id,)).fetchone()
    if row is None:
        raise ValueError("Mandate state disappeared")
    workspace_id = row[0]
    mandate_scope = json.loads(row[1]).get("scope", {})
    corpus_checkpoint_prefix = [workspace_id, state["mandate_id"], campaign_id]
    try:
        campaign_config = json.loads(config_row[0]) if config_row and isinstance(config_row[0], str) else {}
    except (TypeError, ValueError, json.JSONDecodeError):
        campaign_config = {}
    resolver = CapabilityResolver(source_registry)
    local_corpus_resolutions = {}
    document_acquisition_resolutions = {}
    for item in proposals:
        if item.get("runner") == _LOCAL_CORPUS_RUNNER:
            key = _digest({name: item.get(name) for name in ("track_id", "capability", "runner", "payload")})
            local_corpus_resolutions[key] = resolver.resolve(
                item, mandate_scope, runtime_verified=runtime_verified, campaign_config=campaign_config,
                evidence_store=evidence_store,
            )
        elif item.get("runner") == _DOCUMENT_ACQUIRE_RUNNER:
            key = _digest({name: item.get(name) for name in ("track_id", "capability", "runner", "payload")})
            document_acquisition_resolutions[key] = resolver.resolve(
                item, mandate_scope, runtime_verified=runtime_verified, campaign_config=campaign_config,
                evidence_store=evidence_store,
            )
    if proposal_validation is not None:
        validation_actions = proposal_validation.get("actions", []) \
            if isinstance(proposal_validation, dict) else []
        validated_by_key = {item.get("dedup_key"): item for item in validation_actions
                            if isinstance(item, dict) and isinstance(item.get("dedup_key"), str)} \
            if isinstance(validation_actions, list) else {}
        for item in proposals:
            if item.get("runner") not in {_LOCAL_CORPUS_RUNNER, _DOCUMENT_ACQUIRE_RUNNER}:
                continue
            action_key = _digest({name: item.get(name) for name in
                                  ("track_id", "capability", "runner", "payload")})
            validated_action = validated_by_key.get(action_key)
            resolution = (local_corpus_resolutions.get(action_key)
                          or document_acquisition_resolutions.get(action_key))
            if (validated_action is None
                    or proposal_validation.get("status") != "VALIDATED_FOR_REVIEW"
                    or validated_action.get("status") != resolution.get("status")
                    or (validated_action.get("status") == "READY"
                        and ((item.get("runner") == _LOCAL_CORPUS_RUNNER
                              and (validated_action.get("index_reference") != resolution.get("index_reference")
                                   or validated_action.get("index_fingerprint") != resolution.get("index_fingerprint")))
                             or (item.get("runner") == _DOCUMENT_ACQUIRE_RUNNER
                                 and validated_action.get("max_cost") != resolution.get("max_cost"))))):
                return {"status": "BLOCKED", "campaign_id": campaign_id,
                        "blockers": [{"code": "proposal_validation_execution_mismatch",
                                      "track_id": item.get("track_id"),
                                      "details": validated_action.get("blockers", [])
                                      if isinstance(validated_action, dict) else ["validated_action_missing"]}],
                        "outcomes": [{"track_id": item.get("track_id"), "runner": item.get("runner"),
                                      "status": "BLOCKED",
                                      "blockers": ["proposal_validation_execution_mismatch"]}],
                        "dispatch_allowed": False}
    registry_sha = hashlib.sha256(Path(source_registry).read_bytes()).hexdigest()
    cycle_identity = {"campaign_id": campaign_id, "proposals": proposals,
                      "runtime_verified": runtime_verified, "registry_sha256": registry_sha,
                      "mandate_revision": mandate["revision"],
                      "stop_condition": stop_condition, "apply": apply}
    if suspension_condition is not None:
        cycle_identity["suspension_condition"] = suspension_condition
    if expected_checkpoint_version is not None:
        cycle_identity["expected_checkpoint_version"] = expected_checkpoint_version
    if local_corpus_resolutions:
        cycle_identity["local_corpus_resolutions"] = {
            key: {"status": value.get("status"), "blockers": value.get("blockers"),
                  "index_fingerprint": value.get("index_fingerprint")}
            for key, value in sorted(local_corpus_resolutions.items())
        }
    if document_acquisition_resolutions:
        cycle_identity["document_acquisition_resolutions"] = {
            key: {"status": value.get("status"), "blockers": value.get("blockers"),
                  "index_reference": value.get("index_reference")}
            for key, value in sorted(document_acquisition_resolutions.items())
        }
    cycle_id = _digest(cycle_identity)
    if prior_checkpoint and prior_checkpoint["payload"].get("cycle_id") == cycle_id:
        corpus_bindings_still_match = True
        previous_outcomes = prior_checkpoint["payload"].get("outcomes", [])
        for item in proposals:
            if item.get("runner") == _DOCUMENT_ACQUIRE_RUNNER:
                key = _digest({name: item.get(name) for name in ("track_id", "capability", "runner", "payload")})
                resolution = document_acquisition_resolutions[key]
                if resolution.get("status") != "READY":
                    corpus_bindings_still_match = False
                    break
                try:
                    recovered = _recover_document_acquisition(item, campaign_config, campaign_id)
                    action_key = key
                    previous = next((entry for entry in previous_outcomes
                                     if isinstance(entry, dict) and entry.get("proposal_digest") == action_key), None)
                    action_id = previous.get("action_id") if isinstance(previous, dict) else None
                    persisted_result = (_persisted_document_acquisition_result(
                        ledger, campaign_id, action_id=action_id, source_id=item["payload"]["source_id"],
                        url=item["payload"]["url"],
                    ) if action_id else None)
                    if (recovered is None or not isinstance(previous, dict)
                            or not isinstance(previous.get("result"), dict)
                            or persisted_result is None
                            or recovered.get("receipt_sha256") != previous["result"].get("receipt_sha256")
                            or recovered.get("receipt_sha256") != persisted_result.get("receipt_sha256")):
                        corpus_bindings_still_match = False
                        break
                except Exception:
                    corpus_bindings_still_match = False
                    break
                continue
            if item.get("runner") != _LOCAL_CORPUS_RUNNER:
                continue
            key = _digest({name: item.get(name) for name in ("track_id", "capability", "runner", "payload")})
            previous_resolution = local_corpus_resolutions[key]
            current_resolution = resolver.resolve(
                item, mandate_scope, runtime_verified=runtime_verified, campaign_config=campaign_config,
                evidence_store=evidence_store,
            )
            if (previous_resolution.get("status") != "READY"
                    or current_resolution.get("status") != "READY"
                    or previous_resolution.get("index_fingerprint") != current_resolution.get("index_fingerprint")):
                corpus_bindings_still_match = False
                break
            action_key = _digest({name: item.get(name) for name in ("track_id", "capability", "runner", "payload")})
            previous = next((entry for entry in previous_outcomes
                             if isinstance(entry, dict) and entry.get("proposal_digest") == action_key), None)
            if previous is None:
                corpus_bindings_still_match = False
                break
            previous_result = previous.get("result")
            if previous.get("action_state", previous.get("status")) in {"SUCCEEDED", "NO_RESULT"} or \
                    previous.get("status") in {"SUCCEEDED", "NO_RESULT", "ALREADY_TERMINAL"}:
                checkpoint_id = "rcp:" + _digest([*corpus_checkpoint_prefix, action_key])[:32]
                recovered = _local_corpus_recovered_result(
                    Path(current_resolution["index_reference"]), Path(evidence_store), campaign_id,
                    checkpoint_id, current_resolution["index_fingerprint"],
                )
                try:
                    bound_digest = (_persisted_local_corpus_checkpoint_digest(
                        ledger, campaign_id, previous.get("action_id"),
                    ) if previous.get("action_id") else None)
                except Exception:
                    bound_digest = None
                if (recovered.get("status") != "RECOVERED" or not isinstance(previous_result, dict)
                        or bound_digest is None or recovered.get("local_corpus_checkpoint_sha256") != bound_digest
                        or recovered.get("local_corpus_checkpoint_sha256") !=
                        previous_result.get("local_corpus_checkpoint_sha256")):
                    corpus_bindings_still_match = False
                    break
        if corpus_bindings_still_match:
            return {**prior_checkpoint["payload"], "status": "REPLAYED", "idempotent": True,
                    "dispatch_allowed": False}
    def rank(item: dict[str, Any]) -> tuple[int, float, str, str]:
        value = item.get("priority", 0)
        priority_value = value if type(value) is int else 0
        gain = item.get("expected_gain", 0.0)
        gain_value = gain if type(gain) in {int, float} and math.isfinite(gain) and 0 <= gain <= 1 else 0.0
        return (-priority_value, -float(gain_value), str(item.get("track_id", "")), _digest(item))

    unique_proposals = {}
    for item in sorted(proposals, key=rank):
        action_key = _digest({name: item.get(name) for name in ("track_id", "capability", "runner", "payload")})
        unique_proposals.setdefault(action_key, item)
    ordered = list(unique_proposals.values())
    outcomes: list[dict[str, Any]] = []
    blockers: list[dict[str, Any]] = []
    planned_cost = 0
    for proposal in ordered:
        track_id = proposal.get("track_id")
        if not isinstance(track_id, str) or not track_id.strip():
            blockers.append({"code": "invalid_track", "action_id": proposal.get("action_id")})
            continue
        if track_id not in campaign_tracks:
            blockers.append({"code": "track_not_in_campaign", "track_id": track_id})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BLOCKED",
                             "blockers": ["track_not_in_campaign"]})
            continue
        review = proposal.get("review_status", "not_required")
        if review in {"pending", "unreviewed"}:
            blockers.append({"code": "review_pending", "track_id": track_id})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "AWAITING_REVIEW"})
            continue
        action_key = _digest({name: proposal.get(name) for name in ("track_id", "capability", "runner", "payload")})
        action_corpus_checkpoint_id = "rcp:" + _digest([*corpus_checkpoint_prefix, action_key])[:32]
        resolution = local_corpus_resolutions.get(action_key)
        if resolution is None:
            resolution = resolver.resolve(proposal, mandate_scope, runtime_verified=runtime_verified,
                                          campaign_config=campaign_config, evidence_store=evidence_store)
        validation_actions = (proposal_validation.get("actions", [])
                              if isinstance(proposal_validation, dict) else [])
        validated_action = next((item for item in validation_actions
                                 if isinstance(item, dict) and item.get("dedup_key") == action_key), None) \
            if isinstance(validation_actions, list) else None
        validation_mismatch = (validated_action is not None
                               and validated_action.get("status") != resolution.get("status"))
        if (proposal["runner"] == _LOCAL_CORPUS_RUNNER and validated_action is not None
                and validated_action.get("status") == "READY"
                and (validated_action.get("index_reference") != resolution.get("index_reference")
                     or validated_action.get("index_fingerprint") != resolution.get("index_fingerprint"))):
            validation_mismatch = True
        if proposal["runner"] in {_LOCAL_CORPUS_RUNNER, _DOCUMENT_ACQUIRE_RUNNER} and validation_mismatch:
            validation_blockers = validated_action.get("blockers", [])
            resolution_blockers = resolution.get("blockers", [])
            blockers.append({"code": "proposal_validation_execution_mismatch", "track_id": track_id,
                             "details": list(dict.fromkeys([*validation_blockers, *resolution_blockers]))})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BLOCKED",
                             "blockers": ["proposal_validation_execution_mismatch", *validation_blockers,
                                          *resolution_blockers]})
            continue
        if resolution["status"] != "READY":
            blockers.extend({"code": code, "track_id": track_id} for code in resolution["blockers"])
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BLOCKED",
                             "blockers": resolution["blockers"]})
            continue
        if proposal["runner"] == _DOCUMENT_ACQUIRE_RUNNER:
            try:
                recovered_document = _recover_document_acquisition(proposal, campaign_config, campaign_id)
                if recovered_document is not None:
                    persisted_document = _persisted_document_acquisition_result(
                        ledger, campaign_id, source_id=proposal["payload"]["source_id"],
                        url=proposal["payload"]["url"],
                    )
                    if (persisted_document is None
                            or persisted_document.get("receipt_sha256") != recovered_document.get("receipt_sha256")):
                        raise ValueError("Document receipt is not bound to a matching RCP checkpoint")
                    outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                                     "proposal_digest": action_key, "status": "ALREADY_ACQUIRED",
                                     "result": recovered_document, "network": False,
                                     "max_cost": 0, "budget_charged": 0})
                    continue
            except Exception as exc:
                error_code = _safe_storage_error("document_acquisition_receipt", exc)
                blockers.append({"code": "document_acquisition_resume_blocked", "track_id": track_id,
                                 "details": [error_code], "error_type": type(exc).__name__})
                outcomes.append({"track_id": track_id, "runner": proposal["runner"], "status": "BLOCKED",
                                 "blockers": [error_code]})
                continue
        if proposal["runner"] in _REQUEST_RUNNERS:
            # An attempted URL is never sent or charged again: give the host what is on record.
            attempted = _attempted_consultations(ledger, campaign_id)
            payload = proposal["payload"]
            request = "url" if proposal["runner"] == _CONSULT_RUNNER else "fields"
            previous = next((item for item in attempted if item.get(request) == payload.get(request)
                             and (request == "url" or item["source_id"] == payload["source_id"])), None)
            if previous is not None:
                outcomes.append({"track_id": track_id, "runner": proposal["runner"], "proposal_digest": action_key,
                                 "action_id": previous["action_id"], "status": "ALREADY_CONSULTED",
                                 "result": _at_offsets(previous["result"], payload),
                                 "network": False, "max_cost": 0,
                                 "budget_charged": 0})
                continue
            if any(item["source_id"] == payload["source_id"]
                   and (item["result"].get("diagnostic") or {}).get("http_status") in STOP_STATUSES
                   for item in attempted):
                blockers.append({"code": "consultation_source_stopped", "track_id": track_id})
                outcomes.append({"track_id": track_id, "runner": proposal["runner"], "status": "BLOCKED",
                                 "blockers": ["consultation_source_stopped"]})
                continue
        if audit_status == "READY_OFFLINE" and resolution["network"]:
            blockers.append({"code": "offline_mandate_blocks_external_action", "track_id": track_id})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BLOCKED",
                             "blockers": ["offline_mandate_blocks_external_action"]})
            continue
        existing_action_state = (_existing_action_state(ledger, proposal)
                                 if proposal["runner"] == _DOCUMENT_ACQUIRE_RUNNER else None)
        terminal_document_action = existing_action_state in {"SUCCEEDED", "NO_RESULT", "FAILED", "SKIPPED"}
        if (resolution["network"] and planned_cost + resolution["max_cost"] > remaining
                and not terminal_document_action):
            blockers.append({"code": "budget_exhausted", "track_id": track_id,
                             "max_cost": resolution["max_cost"], "budget_remaining": remaining - planned_cost})
            outcomes.append({"track_id": track_id, "runner": proposal.get("runner"), "status": "BUDGET_EXHAUSTED",
                             "network_blocked": True})
            continue
        local_document_result = None
        if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER:
            local_document_result = _local_document_context(evidence_store, proposal["payload"])
            if local_document_result["status"] != "READY":
                blockers.append({"code": "local_document_unavailable", "track_id": track_id})
                outcomes.append({"track_id": track_id, "status": "BLOCKED",
                                 "blockers": local_document_result.get("blockers", ["source_document_unavailable"])})
                continue
        if proposal["runner"] == _LOCAL_CORPUS_RUNNER and (
                evidence_store is None or not Path(evidence_store).is_file()):
            blockers.append({"code": "bound_evidence_store_unavailable", "track_id": track_id})
            outcomes.append({"track_id": track_id, "runner": proposal["runner"], "status": "BLOCKED",
                             "blockers": ["bound_evidence_store_unavailable"]})
            continue
        read_result = None
        if proposal["runner"] == _CORPUS_READ_RUNNER:
            try:
                read_result = read_corpus_pages(Path(resolution["index_reference"]), proposal["payload"],
                                                resolution["index_fingerprint"])
            except (OSError, ValueError, sqlite3.Error) as exc:
                blockers.append({"code": "local_corpus_read_failed", "track_id": track_id,
                                 "error_type": type(exc).__name__})
                outcomes.append({"track_id": track_id, "runner": proposal["runner"], "status": "BLOCKED",
                                 "blockers": ["local_corpus_read_failed"]})
                continue
        if proposal["runner"] == _CLAIM_RUNNER:
            try:
                read_result = check_claims(
                    Path(resolution["index_reference"]), Path(evidence_store),
                    Path(campaign_config["memory"]["workspace_root"]), proposal["payload"],
                    access_date=datetime.now(UTC).date().isoformat())
            except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
                read_result = {"status": "BLOCKED", "blockers": ["claim_check_failed: " + type(exc).__name__]}
            # A refused proposal creates no action: the host can correct it and send it again.
            if read_result["status"] != "COMPLETED":
                blockers.append({"code": "claim_proposal_refused", "track_id": track_id,
                                 "details": read_result["blockers"]})
                outcomes.append({"track_id": track_id, "runner": proposal["runner"], "status": "BLOCKED",
                                 "blockers": read_result["blockers"]})
                continue
        if not apply:
            if resolution["network"]:
                planned_cost += resolution["max_cost"]
            result = (_local_deduplicate(proposal["payload"]["items"])
                      if proposal["runner"] == _LOCAL_RUNNER else local_document_result
                      if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER else
                      {"status": "PREVIEW_ONLY", "index_reference": resolution["index_reference"],
                       "index_fingerprint": resolution["index_fingerprint"]}
                      if proposal["runner"] == _LOCAL_CORPUS_RUNNER else read_result)
            outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                             "status": "PREVIEW", "network": resolution["network"],
                             "max_cost": resolution["max_cost"],
                             "items": result if proposal["runner"] == _LOCAL_RUNNER else None,
                             "result": result if proposal["runner"] in {
                                 _LOCAL_DOCUMENT_RUNNER, _LOCAL_CORPUS_RUNNER, _CORPUS_READ_RUNNER, _CLAIM_RUNNER} else None,
                             "execution_allowed": False})
            continue
        try:
            created = research_state.create_action(
                ledger, track_id=track_id, capability=proposal["capability"], runner=proposal["runner"],
                payload=proposal["payload"], reason=proposal.get("reason", "deterministic orchestration"),
            )
        except (ValueError, KeyError, TypeError) as exc:
            blockers.append({"code": "invalid_action_payload", "track_id": track_id,
                             "error_type": type(exc).__name__})
            outcomes.append({"track_id": track_id, "status": "BLOCKED",
                             "blockers": ["invalid_action_payload"]})
            continue
        if created.get("state") in {"SUCCEEDED", "NO_RESULT", "FAILED", "SKIPPED"}:
            terminal_result = None
            if proposal["runner"] == _LOCAL_CORPUS_RUNNER and created.get("state") in {"SUCCEEDED", "NO_RESULT"}:
                try:
                    terminal_result = _local_corpus_recovered_result(
                        Path(resolution["index_reference"]), Path(evidence_store), campaign_id,
                        action_corpus_checkpoint_id, resolution["index_fingerprint"],
                    )
                    bound_digest = _persisted_local_corpus_checkpoint_digest(
                        ledger, campaign_id, created["action_id"],
                    )
                    persisted_result = _persisted_local_corpus_action_result(
                        ledger, campaign_id, created["action_id"],
                    )
                    if (terminal_result.get("status") == "RECOVERED"
                            and (bound_digest is None or
                                 terminal_result.get("local_corpus_checkpoint_sha256") != bound_digest)):
                        terminal_result = {"status": "BLOCKED",
                                           "blockers": ["local_corpus_checkpoint_digest_mismatch"],
                                           "claim_eligible": False}
                    elif (terminal_result.get("status") == "RECOVERED" and persisted_result is not None
                          and persisted_result.get("local_corpus_checkpoint_sha256") == bound_digest):
                        terminal_result = persisted_result
                    elif terminal_result.get("status") == "RECOVERED" and persisted_result is not None:
                        terminal_result = {"status": "BLOCKED",
                                           "blockers": ["local_corpus_checkpoint_digest_mismatch"],
                                           "claim_eligible": False}
                except Exception as exc:
                    terminal_result = {"status": "BLOCKED", "blockers": ["local_corpus_checkpoint_invalid"],
                                       "error_type": type(exc).__name__, "claim_eligible": False}
            elif proposal["runner"] == _DOCUMENT_ACQUIRE_RUNNER and created.get("state") == "SUCCEEDED":
                try:
                    from .rcp_document_acquisition import recover_public_document

                    memory = campaign_config.get("memory", {}) if isinstance(campaign_config, dict) else {}
                    terminal_result = recover_public_document(
                        proposal["payload"], data_root=memory["workspace_root"],
                        evidence_store=memory["database"], index=memory["local_corpus_index"],
                        campaign_id=campaign_id,
                    )
                    persisted_result = _persisted_document_acquisition_result(
                        ledger, campaign_id, action_id=created["action_id"],
                        source_id=proposal["payload"]["source_id"], url=proposal["payload"]["url"],
                    )
                    if (persisted_result is None
                            or persisted_result.get("receipt_sha256") != terminal_result.get("receipt_sha256")):
                        terminal_result = {"status": "BLOCKED",
                                           "blockers": ["document_acquisition_checkpoint_digest_mismatch"],
                                           "claim_eligible": False}
                except Exception as exc:
                    terminal_result = {"status": "BLOCKED",
                                       "blockers": [_safe_storage_error("document_acquisition_receipt", exc)],
                                       "error_type": type(exc).__name__, "claim_eligible": False}
            elif proposal["runner"] == _CORPUS_READ_RUNNER:
                terminal_result = read_result
            outcome = {"track_id": track_id, "runner": proposal["runner"],
                       "action_id": created["action_id"],
                       "proposal_digest": action_key,
                       "status": "ALREADY_TERMINAL", "action_state": created["state"]}
            if terminal_result is not None:
                outcome["result"] = terminal_result
                if terminal_result.get("status") == "BLOCKED":
                    blocker_code = ("local_corpus_resume_blocked" if proposal["runner"] == _LOCAL_CORPUS_RUNNER
                                    else "document_acquisition_resume_blocked")
                    blockers.append({"code": blocker_code, "track_id": track_id,
                                     "details": terminal_result.get("blockers", [])})
                    outcome["status"] = "BLOCKED"
                    outcome["blockers"] = terminal_result.get("blockers", [])
            outcomes.append(outcome)
            continue
        research_state.mark_action_ready(
            ledger, created["action_id"], expected_payload_sha256=created["payload_sha256"],
            validated_scope={"capability": True, "source": True, "policy": True},
        )
        if resolution["network"]:
            planned_cost += resolution["max_cost"]
            executor = (runner_executors or {}).get(proposal["runner"])
            if not executor or not authorization_ref:
                outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                                 "action_id": created["action_id"],
                                 "status": "READY", "max_cost": resolution["max_cost"],
                                 "dispatch_allowed": False})
                continue
            dispatched = dispatch_ready_action(
                ledger, campaign_id, proposal, source_registry=source_registry,
                authorization_ref=authorization_ref, runtime_verified=runtime_verified,
                checkpoint_increment=True,
                executor=executor,
                campaign_config=campaign_config, evidence_store=evidence_store,
            )
            outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                             "proposal_digest": action_key,
                             "action_id": dispatched.get("action_id", created["action_id"]),
                             **dispatched, "network": True, "max_cost": resolution["max_cost"]})
            if not dispatched.get("dispatch_allowed"):
                blockers.append({"code": "dispatch_blocked", "track_id": track_id,
                                 "details": dispatched.get("blockers", [])})
            continue
        corpus_result = None
        reused_rcp_corpus_result = False
        if proposal["runner"] == _LOCAL_CORPUS_RUNNER:
            try:
                bound_digest = _persisted_local_corpus_checkpoint_digest(ledger, campaign_id, created["action_id"])
                persisted_result = _persisted_local_corpus_action_result(
                    ledger, campaign_id, created["action_id"],
                )
            except Exception:
                blockers.append({"code": "rcp_action_checkpoint_invalid", "track_id": track_id})
                outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                                 "action_id": created["action_id"], "status": "BLOCKED",
                                 "blockers": ["rcp_action_checkpoint_invalid"],
                                 "network": False, "max_cost": 0, "budget_charged": 0})
                continue
            if persisted_result is not None:
                if persisted_result.get("status") == "FAILED" and not persisted_result.get(
                        "local_corpus_checkpoint_sha256"):
                    corpus_result = persisted_result
                    reused_rcp_corpus_result = True
                else:
                    recovered = _local_corpus_recovered_result(
                        Path(resolution["index_reference"]), Path(evidence_store), campaign_id,
                        action_corpus_checkpoint_id, resolution["index_fingerprint"],
                    )
                    if recovered.get("status") != "RECOVERED":
                        corpus_result = {"status": "BLOCKED",
                                         "blockers": recovered.get("blockers", ["local_corpus_checkpoint_invalid"]),
                                         "network_used": False, "claim_eligible": False}
                    elif (bound_digest is None
                            or recovered.get("local_corpus_checkpoint_sha256") != bound_digest
                            or persisted_result.get("local_corpus_checkpoint_sha256") != bound_digest
                            or persisted_result.get("status") not in {"COMPLETED", "NO_RESULT"}):
                        corpus_result = {"status": "BLOCKED",
                                         "blockers": ["local_corpus_checkpoint_digest_mismatch"],
                                         "network_used": False, "claim_eligible": False}
                    else:
                        corpus_result = persisted_result
                        reused_rcp_corpus_result = True
            else:
                corpus_result = _local_corpus_research(
                    Path(resolution["index_reference"]), evidence_store, campaign_id,
                    action_corpus_checkpoint_id, proposal["payload"], resolution["index_fingerprint"], bound_digest,
                )
            if corpus_result.get("status") == "BLOCKED":
                blockers.append({"code": "local_corpus_action_blocked", "track_id": track_id,
                                 "details": corpus_result.get("blockers", [])})
                outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                                 "action_id": created["action_id"], "status": "BLOCKED",
                                 "blockers": corpus_result.get("blockers", []), "result": corpus_result,
                                 "network": False, "max_cost": 0, "budget_charged": 0})
                continue
            if corpus_result.get("status") == "FAILED":
                blockers.append({"code": "local_corpus_research_failed", "track_id": track_id,
                                 "details": corpus_result.get("blockers", [])})
        result = (_local_deduplicate(proposal["payload"]["items"])
                  if proposal["runner"] == _LOCAL_RUNNER else local_document_result
                  if proposal["runner"] == _LOCAL_DOCUMENT_RUNNER else read_result
                  if proposal["runner"] in {_CORPUS_READ_RUNNER, _CLAIM_RUNNER} else corpus_result)
        local_outcome = ("NO_RESULT" if isinstance(result, dict)
                         and result.get("status") == "NO_RESULT" else
                         "FAILED" if isinstance(corpus_result, dict)
                         and corpus_result.get("status") == "FAILED" else "SUCCEEDED")
        if apply and not reused_rcp_corpus_result:
            if proposal["runner"] == _CLAIM_RUNNER or (
                    proposal["runner"] == _LOCAL_DOCUMENT_RUNNER and
                    local_document_result.get("source_document_review_status") in {"unreviewed", "pending"}):
                research_state.set_track_status(ledger, track_id, status="awaiting_review")
            state_after = research_state.resume_campaign(ledger, campaign_id)
            current_budget = research_state.audit(ledger, state["mandate_id"])["mandates"][0]
            version = state_after["checkpoint"]["version"] if state_after.get("checkpoint") else 0
            research_state.append_checkpoint(
                ledger, campaign_id,
                {"increment_kind": "offline_action", "action_id": created["action_id"],
                 "attempt_status": local_outcome, "result": result,
                 "budget_used": current_budget["budget_used"],
                 "budget_remaining": current_budget["budget_remaining"],
                 "claim_promotion": False, "canonical_write_allowed": False},
                expected_version=version,
            )
        finished = research_state.finish_local_action(ledger, created["action_id"], outcome=local_outcome)
        outcomes.append({"track_id": track_id, "runner": proposal["runner"],
                         "proposal_digest": action_key,
                         "action_id": created["action_id"],
                         "status": finished["status"],
                         "items": result if proposal["runner"] == _LOCAL_RUNNER else None,
                         "result": result if proposal["runner"] in {
                             _LOCAL_DOCUMENT_RUNNER, _LOCAL_CORPUS_RUNNER, _CORPUS_READ_RUNNER, _CLAIM_RUNNER} else None,
                         "budget_charged": 0})

    if (outcomes and not blockers and all(
            ((item.get("runner") == _LOCAL_CORPUS_RUNNER and item.get("status") == "ALREADY_TERMINAL")
             or (item.get("runner") == _DOCUMENT_ACQUIRE_RUNNER and item.get("status") == "ALREADY_ACQUIRED"))
            for item in outcomes)):
        return {"cycle_id": cycle_id, "campaign_id": campaign_id, "mandate_id": state["mandate_id"],
                "outcomes": outcomes, "blockers": [], "proposal_validation": proposal_validation,
                "budget_remaining": remaining, "planned_network_cost": 0,
                "stop_condition": stop_condition,
                "stop_reason": stop_condition["reason"] if stop_condition else None,
                "status": "REPLAYED", "next_action": "completed actions recovered without execution",
                "dispatch_allowed": False, "idempotent": True}

    status_by_track: dict[str, list[str]] = {}
    review_tracks = set()
    for outcome in outcomes:
        track_id = outcome.get("track_id")
        if isinstance(track_id, str) and track_id in campaign_tracks:
            status_by_track.setdefault(track_id, []).append(str(outcome.get("status", "BLOCKED")))
            if opens_review_wait(outcome):
                review_tracks.add(track_id)
    if apply:
        with closing(sqlite3.connect(Path(ledger).resolve().as_uri() + "?mode=ro", uri=True)) as db:
            # A review wait or a closed track is never undone by the outcome of a cycle.
            held_tracks = {row[0] for row in db.execute(
                "SELECT track_id FROM rcp_tracks WHERE campaign_id=? "
                "AND status IN ('awaiting_review','resolved','exhausted','blocked')", (campaign_id,))}
        for track_id, statuses in status_by_track.items():
            if statuses and all(status in {"ALREADY_TERMINAL", "ALREADY_CONSULTED"} for status in statuses):
                continue
            if "AWAITING_REVIEW" in statuses or track_id in review_tracks:
                research_state.set_track_status(ledger, track_id, status="awaiting_review")
            elif track_id in held_tracks:
                continue
            elif "BUDGET_EXHAUSTED" in statuses:
                research_state.set_track_status(ledger, track_id, status="ready")
            else:
                # Successful actions never close a track: only a persisted host stop assessment does.
                research_state.set_track_status(ledger, track_id, status="open")

    awaiting_review = sorted(track_id for track_id, statuses in status_by_track.items()
                              if "AWAITING_REVIEW" in statuses or track_id in review_tracks)
    if stop_condition:
        next_action = "campaign stopped by persisted scientific assessment: " + stop_condition["reason"]
    elif suspension_condition:
        next_action = "campaign suspended at checkpoint: " + suspension_condition["reason"]
    elif awaiting_review:
        next_action = "human review remains pending on " + ", ".join(awaiting_review) + "; continue other eligible tracks"
    elif mandate["budget_remaining"] - planned_cost <= 0:
        next_action = "continue eligible offline work; external budget is exhausted"
    elif blockers:
        next_action = "persisted blockers are isolated; resume other eligible tracks"
    else:
        next_action = "resume with the next deduplicated scientific proposals"
    payload = {"cycle_id": cycle_id, "campaign_id": campaign_id, "mandate_id": state["mandate_id"],
               "outcomes": outcomes, "blockers": blockers,
               "proposal_validation": proposal_validation,
               "budget_remaining": remaining, "planned_network_cost": planned_cost,
               "stop_condition": stop_condition,
               "suspension_condition": suspension_condition,
               "stop_reason": stop_condition["reason"] if stop_condition else None,
               "status": "STOPPED" if stop_condition else "SUSPENDED" if suspension_condition else "COMPLETED",
               "next_action": next_action,
               "dispatch_allowed": False}
    if apply:
        updated_audit = research_state.audit(ledger, state["mandate_id"])
        if updated_audit.get("mandates"):
            payload["budget_remaining"] = updated_audit["mandates"][0]["budget_remaining"]
            payload["budget_used"] = updated_audit["mandates"][0]["budget_used"]
        latest = research_state.resume_campaign(ledger, campaign_id).get("checkpoint")
        checkpoint_version = (expected_checkpoint_version if expected_checkpoint_version is not None
                              else latest["version"] if latest else 0)
        try:
            research_state.append_checkpoint(ledger, campaign_id, payload,
                                             expected_version=checkpoint_version)
        except ValueError as exc:
            if expected_checkpoint_version is not None and "stale" in str(exc).casefold():
                return {"status": "STALE", "blockers": ["checkpoint_version_changed"],
                        "persisted": False, "dispatch_allowed": False}
            raise
        # Applied after the checkpoint, so a stale stop leaves every track untouched.
        for assessment in (stop_condition or {}).get("track_assessments") or []:
            research_state.set_track_status(ledger, assessment["track_id"], status=assessment["disposition"])
    else:
        payload["persisted"] = False
    status = "STOPPED" if stop_condition else "SUSPENDED" if suspension_condition else "PARTIAL" if blockers else "READY"
    return {**payload, "status": status, "idempotent": False}
