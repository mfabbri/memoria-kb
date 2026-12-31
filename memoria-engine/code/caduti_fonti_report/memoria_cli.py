from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Sequence

import yaml
from caduti_fonti_report.document_analysis.bibliographic_preview import preview_file
from caduti_fonti_report.document_analysis.bibliographic_acquisition import (
    acquire_epub, acquire_pdf, acquire_text, acquisition_draft, citation_packet, pdf_coverage, read_pdf_pages,
    retrieve_matches, retrieve_text, search_corpus,
)
from caduti_fonti_report.document_analysis.bibliographic_router import route_research
from caduti_fonti_report.document_analysis.bibliographic_pilot import evaluate_pilot
from caduti_fonti_report.document_analysis.bibliographic_edition_campaign import run_edition_campaign
from caduti_fonti_report.document_analysis.bibliographic_cross_catalog import run_cross_catalog
from caduti_fonti_report.document_analysis.bibliographic_archive_campaign import run_archive_campaign
from caduti_fonti_report.document_analysis.bibliographic_publication_audit import (
    audit_publication, publication_dossier, read_publication_pages,
)
from caduti_fonti_report.document_analysis.bibliographic_institutional_evidence import (
    institutional_evidence, publication_source_packet,
)
from caduti_fonti_report.document_analysis.bibliographic_review_decision import (
    acquire_bibliographic_decision, run_bibliographic_review_wizard,
)
from caduti_fonti_report.document_analysis.bibliographic_review_handoff import review_handoff, review_preflight
from caduti_fonti_report.document_analysis.bibliographic_independent_catalog import independent_catalog_audit
from caduti_fonti_report.document_analysis.bibliographic_independent_edition import inspect_independent_edition_record
from caduti_fonti_report.document_analysis.bibliographic_bnf import audit_bnf_run, run_bnf_search
from caduti_fonti_report.document_analysis.bibliographic_z3950 import run_z3950_search
from caduti_fonti_report.document_analysis.bibliographic_z3950_inspect import inspect_z3950_records
from caduti_fonti_report.document_analysis.bibliographic_z3950_compare import compare_z3950_istoreco, compare_z3950_runs
from caduti_fonti_report.document_analysis.bibliographic_z3950_coverage import audit_z3950_coverage
from caduti_fonti_report.document_analysis.bibliographic_edition_resolution import assess_edition_asset, resolve_editions
from caduti_fonti_report.document_analysis.bibliographic_campaign import check_asset_url, run_campaign
from caduti_fonti_report.document_analysis.bibliographic_discovery import (
    assess_asset, campaign_checkpoint, campaign_plan, campaign_status, catalog_query, catalog_snapshot, federate, open_library_capabilities,
    open_library_search, rank_editions, reserve_campaign_request,
)

from caduti_fonti_report.memoria_cli_diagnostic_formatters import (
    print_count_block as _print_count_block,
    print_inventory_markdown as _print_inventory_markdown,
    print_inventory_text as _print_inventory_text,
    print_profiles_status_markdown as _print_profiles_status_markdown,
    print_profiles_status_text as _print_profiles_status_text,
    print_required_dirs_markdown as _print_required_dirs_markdown,
    print_sources_offline_discovery as _print_sources_offline_discovery_formatter,
    print_status_line as _print_status_line,
)
from caduti_fonti_report.memoria_cli_sources_group import register_sources_group
from caduti_fonti_report.document_analysis.mvp_demo_descriptor import build_mvp_demo_aligned_ledger, build_mvp_demo_descriptor
from caduti_fonti_report.document_analysis.mvp_final_gate import build_mvp_final_gate_report
from caduti_fonti_report.document_analysis.mvp_historical_review_targets import build_mvp_historical_review_targets
from caduti_fonti_report.document_analysis.mvp_review_decisions import build_mvp_review_decisions_summary
from caduti_fonti_report.document_analysis.verified_facts_preview import build_verified_facts_preview
from caduti_fonti_report.document_analysis.manual_registration_batch import (
    preview_manual_documents_batch,
    register_manual_documents_batch,
)
from caduti_fonti_report.legacy_profile_seed_migration import migrate_legacy_profile_seeds
from caduti_fonti_report.document_analysis.ocr_batch import _collect_candidates, run_document_ocr_batch
from caduti_fonti_report.document_analysis.ocr_tesseract_batch import run_tesseract_evidence_batch
from caduti_fonti_report.document_analysis.ocr_markdown import export_ocr_pages_markdown
from caduti_fonti_report.document_analysis.structured_markdown import export_structured_pages_markdown
from caduti_fonti_report.document_analysis.glossary_revision import build_glossary_diff, build_glossary_preview
from caduti_fonti_report.document_analysis.ocr_lexicon_candidates import build_document_lexicon_review
from caduti_fonti_report.document_analysis.ocr_candidate_assessment import build_ocr_candidate_assessment
from caduti_fonti_report.document_analysis.ocr_risk_features import build_ocr_risk_features
from caduti_fonti_report.document_analysis.ocr_risk_score import build_ocr_risk_score
from caduti_fonti_report.document_analysis.ocr_provisional_threshold import (
    build_provisional_threshold_dataset,
    calibrate_provisional_ocr_threshold,
    evaluate_provisional_ocr_threshold,
)
from caduti_fonti_report.document_analysis.ocr_material_error_draft import build_ocr_material_error_draft
from caduti_fonti_report.document_analysis.ocr_visual_review_ledger import audit_ocr_visual_review_ledger
from caduti_fonti_report.document_analysis.ocr_visual_correction import apply_ocr_visual_corrections
from caduti_fonti_report.document_analysis.ocr_page_layout import audit_ocr_page_layout
from caduti_fonti_report.document_analysis.ocr_alert_dispositions import audit_ocr_alert_dispositions
from caduti_fonti_report.document_analysis.ocr_review_orchestrator import run_ocr_review
from caduti_fonti_report.document_analysis.ocr_review_scaffold import scaffold_ocr_review
from caduti_fonti_report.document_analysis.ocr_threshold_audit import audit_ocr_auto_validation_threshold
from caduti_fonti_report.document_analysis.ocr_threshold_calibration import calibrate_ocr_threshold
from caduti_fonti_report.document_analysis.ocr_cohort_preregistration import (
    require_external_path, validate_ocr_cohort_preregistration,
)
from caduti_fonti_report.document_analysis.ocr_evidence_comparison import compare_ocr_page_evidence
from caduti_fonti_report.document_analysis.ocr_transform_pilot import (
    local_paddle_checkpoint_identity,
    create_local_paddle_ocr_v5_runner,
    run_ocr_transform_pilot,
)
from caduti_fonti_report.document_analysis.ocr_transform_structure import export_ocr_transform_structure
from caduti_fonti_report.document_analysis.ocr_review_package import build_ocr_review_package
from caduti_fonti_report.document_analysis.ocr_tesseract_from_t36 import export_tesseract_from_t36
from caduti_fonti_report.document_analysis.ocr_review_batch import run_ocr_review_batch
from caduti_fonti_report.document_analysis.ocr_review_finalizer import finalize_ocr_review_package
from caduti_fonti_report.document_analysis.ocr_hunspell_catalog import export_hunspell_lexicon
from caduti_fonti_report.document_analysis.preview_payloads import write_json
from caduti_fonti_report.document_analysis.event_preview_pipeline import run_historical_event_preview
from caduti_fonti_report.document_analysis.place_preview_pipeline import run_place_preview
from caduti_fonti_report.document_analysis.candidate_entity_relationships import build_candidate_entity_relationships
from caduti_fonti_report.document_analysis.entity_preview_review import (
    build_entity_preview_review_receipt,
    build_entity_preview_review_receipt_from_decisions,
    build_entity_preview_review_template,
    run_entity_preview_review_wizard,
)
from caduti_fonti_report.document_analysis.online_source_registration import (
    register_acquired_online_source_document, register_acquired_online_source_family,
    register_online_source_document,
)
from caduti_fonti_report.document_analysis.feedback_loop_evaluation import build_feedback_loop_evaluation
from caduti_fonti_report.workspace_storage import LocalWorkspaceStorage, PCloudStorageError, WorkspaceStorage
from caduti_fonti_report.workspace_resolver import (
    DataRootResolution,
    DataRootResolutionError,
    WorkspaceResolutionError,
    build_workspace_storage,
    build_pcloud_authorize_url,
    exchange_pcloud_oauth_code,
    resolve_data_root,
    resolve_workspace,
)


REQUIRED_DATA_ROOT_DIRS = (
    "risultati",
    "documenti_da_processare",
    "documenti_processati",
    "docs",
    "logs",
    "ricerche",
    "archivi",
    "secure",
    "database",
)

SIBLING_REPOSITORIES = (
    "memoria-bootstrap",
    "memoria-engine",
    "memoria-knowledge",
    "memoria-rules",
    "memoria-sources",
    "memoria-workspace",
)

INVENTORY_SECTIONS = (
    "risultati",
    "documenti_processati",
    "documenti_da_processare",
)

MAX_INVENTORY_NAMES = 20


def evaluate_ocr_vlm_crop_cohort(*args, **kwargs):
    """Load Pillow-dependent VLM evaluation only when that command is invoked."""
    from caduti_fonti_report.document_analysis.ocr_vlm_crop_evaluation import (
        evaluate_ocr_vlm_crop_cohort as evaluate,
    )

    return evaluate(*args, **kwargs)
DEFAULT_PROFILES_INDEX = Path("ricerche") / "person_profiles" / "purocielo.index.jsonld"
DEFAULT_SOURCES_REGISTRY = Path("ricerche") / "camalanca_fonti.yaml"
DEFAULT_MVP_DEMO_DESCRIPTOR = Path("database") / "memoria_mvp_demo.active.json"


@dataclass(frozen=True)
class SectionInventory:
    name: str
    path: Path
    exists: bool
    top_level_files: int
    top_level_dirs: int
    names: tuple[str, ...]


@dataclass(frozen=True)
class ProfilesStatus:
    data_root: Path
    index_path: Path
    index_exists: bool
    index_count: int
    loaded_profiles: int
    missing_profile_files: tuple[str, ...]
    profile_statuses: tuple[tuple[str, int], ...]
    review_statuses: tuple[tuple[str, int], ...]
    publication_statuses: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class ReviewRunCandidate:
    run_id: str
    run_dir: Path
    score: int
    profile_count: int
    review_queue_count: int
    decision_count: int
    historical_decision_count: int
    session_item_count: int
    reason: str
    review_session_path: Path
    review_queue_path: Path
    review_decisions_path: Path
    ledger_path: Path


@dataclass(frozen=True)
class ReviewDecisionsStatus:
    data_root: Path
    source: str
    run_id: str
    decisions_path: Path | None
    decisions_available: bool
    decision_count: int
    historical_decision_count: int
    selected_actions: tuple[tuple[str, int], ...]
    decision_statuses: tuple[tuple[str, int], ...]
    subject_kinds: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class ConsolidateRunCandidate:
    run_id: str
    run_dir: Path
    score: int
    ledger_available: bool
    review_queue_available: bool
    review_session_available: bool
    decision_summary_available: bool
    profile_count: int
    decision_count: int
    reason: str
    ledger_path: Path
    review_queue_path: Path
    review_session_path: Path
    review_decisions_path: Path


@dataclass(frozen=True)
class SourcesOnlineDiscovery:
    data_root: Path
    registry_path: Path
    registry_exists: bool
    enabled_source_count: int
    source_definition_count: int
    candidate_source_ids: tuple[str, ...]
    profiles_index_path: Path
    profiles_index_exists: bool
    profile_count: int


@dataclass(frozen=True)
class MvpDemoStatus:
    data_root: Path
    descriptor_status: MvpDemoDescriptorStatus
    profiles_status: ProfilesStatus
    review_candidates: tuple[ReviewRunCandidate, ...]
    review_session_available: bool
    review_decisions_status: ReviewDecisionsStatus
    consolidate_candidates: tuple[ConsolidateRunCandidate, ...]
    consolidate_session_available: bool
    sources_online: SourcesOnlineDiscovery
    offline_intake: SectionInventory
    offline_processed: SectionInventory


@dataclass(frozen=True)
class MvpDemoDescriptorStatus:
    data_root: Path
    descriptor_path: Path
    exists: bool
    valid_json: bool
    contract_version: str
    status: str
    preview_only: bool | None
    publication_status: str
    run_id: str
    run_dir: Path | None
    run_dir_exists: bool
    primary_profile_ids: tuple[str, ...]
    contrast_profile_ids: tuple[str, ...]
    source_document_ids: tuple[str, ...]
    source_families: tuple[str, ...]
    artifact_paths: tuple[tuple[str, str, bool], ...]
    safety_flags: tuple[tuple[str, bool], ...]


def inspect_required_dirs(data_root: Path, storage: WorkspaceStorage | None = None) -> list[tuple[str, bool]]:
    workspace = storage or LocalWorkspaceStorage(data_root)
    return [(name, workspace.stat(name).is_dir) for name in REQUIRED_DATA_ROOT_DIRS]


def inspect_sibling_repositories(project_root: Path, storage: WorkspaceStorage | None = None) -> list[tuple[str, bool]]:
    workspace = storage or LocalWorkspaceStorage(project_root)
    return [(name, workspace.stat(name).is_dir) for name in SIBLING_REPOSITORIES]


def inspect_inventory_section(data_root: Path, section: str) -> SectionInventory:
    section_path = data_root / section
    if not section_path.is_dir():
        return SectionInventory(
            name=section,
            path=section_path,
            exists=False,
            top_level_files=0,
            top_level_dirs=0,
            names=(),
        )

    entries = sorted(section_path.iterdir(), key=lambda item: item.name.lower())
    file_count = sum(1 for entry in entries if entry.is_file())
    dir_count = sum(1 for entry in entries if entry.is_dir())
    preview_names = tuple(entry.name + ("/" if entry.is_dir() else "") for entry in entries[:MAX_INVENTORY_NAMES])
    return SectionInventory(
        name=section,
        path=section_path,
        exists=True,
        top_level_files=file_count,
        top_level_dirs=dir_count,
        names=preview_names,
    )


def inspect_profiles_status(data_root: Path, profiles_index: Path | None = None) -> ProfilesStatus:
    index_path = profiles_index or data_root / DEFAULT_PROFILES_INDEX
    if not index_path.is_file():
        return ProfilesStatus(
            data_root=data_root,
            index_path=index_path,
            index_exists=False,
            index_count=0,
            loaded_profiles=0,
            missing_profile_files=(),
            profile_statuses=(),
            review_statuses=(),
            publication_statuses=(),
        )

    payload = json.loads(index_path.read_text(encoding="utf-8"))
    profile_entries = [item for item in payload.get("profiles", []) if isinstance(item, dict)]
    profile_statuses: Counter[str] = Counter()
    review_statuses: Counter[str] = Counter()
    publication_statuses: Counter[str] = Counter()
    missing_profile_files: list[str] = []
    loaded_profiles = 0

    for entry in profile_entries:
        file_name = str(entry.get("file", "")).strip()
        if not file_name:
            missing_profile_files.append("<missing file field>")
            continue
        profile_path = index_path.parent / file_name
        if not profile_path.is_file():
            missing_profile_files.append(file_name)
            continue

        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        metadata = profile.get("metadata", {}) if isinstance(profile.get("metadata"), dict) else {}
        profile_statuses[_status_value(metadata.get("profile_status"))] += 1
        review_statuses[_status_value(profile.get("review_status") or metadata.get("review_status"))] += 1
        publication_statuses[_status_value(profile.get("publication_status") or metadata.get("publication_status"))] += 1
        loaded_profiles += 1

    return ProfilesStatus(
        data_root=data_root,
        index_path=index_path,
        index_exists=True,
        index_count=len(profile_entries),
        loaded_profiles=loaded_profiles,
        missing_profile_files=tuple(missing_profile_files),
        profile_statuses=_sorted_counts(profile_statuses),
        review_statuses=_sorted_counts(review_statuses),
        publication_statuses=_sorted_counts(publication_statuses),
    )


def inspect_review_run_candidates(data_root: Path) -> tuple[ReviewRunCandidate, ...]:
    runs_root = data_root / "risultati" / "runs"
    if not runs_root.is_dir():
        return ()
    candidates = [
        candidate
        for run_dir in sorted((item for item in runs_root.iterdir() if item.is_dir()), key=lambda item: item.name.lower())
        if (candidate := _inspect_review_run_candidate(run_dir)) is not None
    ]
    return tuple(sorted(candidates, key=lambda item: (-item.score, item.run_id)))


def inspect_review_decisions_status(data_root: Path) -> ReviewDecisionsStatus:
    source = "nessuna run"
    run_id = ""
    decisions_path: Path | None = None
    session = _load_json_object(_active_review_session_path(data_root))
    if session is not None:
        source = "sessione attiva"
        run_id = str(session.get("selected_run_id", "")).strip()
        decisions_path = _review_decisions_path_from_session(data_root, session)
    else:
        candidates = inspect_review_run_candidates(data_root)
        if candidates:
            recommended = candidates[0]
            source = "run consigliata"
            run_id = recommended.run_id
            decisions_path = recommended.review_decisions_path

    decisions = _load_json_object(decisions_path) if decisions_path is not None else None
    decision_items = _decision_items(decisions)
    selected_actions: Counter[str] = Counter()
    decision_statuses: Counter[str] = Counter()
    subject_kinds: Counter[str] = Counter()
    for decision in decision_items:
        selected_actions[_status_value(decision.get("selected_action"))] += 1
        decision_statuses[_status_value(decision.get("decision_status"))] += 1
        subject_kinds[_status_value(decision.get("subject_kind"))] += 1

    return ReviewDecisionsStatus(
        data_root=data_root,
        source=source,
        run_id=run_id,
        decisions_path=decisions_path,
        decisions_available=decisions is not None,
        decision_count=len(decision_items),
        historical_decision_count=sum(1 for decision in decision_items if _is_substantive_decision(decision)),
        selected_actions=_sorted_counts(selected_actions),
        decision_statuses=_sorted_counts(decision_statuses),
        subject_kinds=_sorted_counts(subject_kinds),
    )


def inspect_consolidate_run_candidates(data_root: Path) -> tuple[ConsolidateRunCandidate, ...]:
    runs_root = data_root / "risultati" / "runs"
    if not runs_root.is_dir():
        return ()
    candidates = [
        candidate
        for run_dir in sorted((item for item in runs_root.iterdir() if item.is_dir()), key=lambda item: item.name.lower())
        if (candidate := _inspect_consolidate_run_candidate(run_dir)) is not None
    ]
    return tuple(sorted(candidates, key=lambda item: (-item.score, item.run_id)))


def inspect_sources_online(data_root: Path, *, limit: int) -> SourcesOnlineDiscovery:
    registry_path = _sources_registry_path(data_root)
    registry = _load_yaml_object(registry_path)
    enabled_sources = _string_list(registry.get("enabled_sources") if registry else None)
    sources = registry.get("sources") if registry else None
    source_ids = _source_ids(sources)
    candidate_source_ids = enabled_sources or source_ids
    profiles_index_path = data_root / DEFAULT_PROFILES_INDEX
    profile_count = _profile_index_count(profiles_index_path)
    return SourcesOnlineDiscovery(
        data_root=data_root,
        registry_path=registry_path,
        registry_exists=registry is not None,
        enabled_source_count=len(enabled_sources),
        source_definition_count=len(source_ids),
        candidate_source_ids=tuple(candidate_source_ids[:limit]),
        profiles_index_path=profiles_index_path,
        profiles_index_exists=profiles_index_path.is_file(),
        profile_count=profile_count,
    )


def inspect_mvp_demo_status(data_root: Path) -> MvpDemoStatus:
    return MvpDemoStatus(
        data_root=data_root,
        descriptor_status=inspect_mvp_demo_descriptor(data_root),
        profiles_status=inspect_profiles_status(data_root),
        review_candidates=inspect_review_run_candidates(data_root),
        review_session_available=_active_review_session_path(data_root).is_file(),
        review_decisions_status=inspect_review_decisions_status(data_root),
        consolidate_candidates=inspect_consolidate_run_candidates(data_root),
        consolidate_session_available=_active_consolidate_session_path(data_root).is_file(),
        sources_online=inspect_sources_online(data_root, limit=3),
        offline_intake=inspect_inventory_section(data_root, "documenti_da_processare"),
        offline_processed=inspect_inventory_section(data_root, "documenti_processati"),
    )


def inspect_mvp_demo_descriptor(data_root: Path, descriptor_path: Path | None = None) -> MvpDemoDescriptorStatus:
    path = descriptor_path or data_root / DEFAULT_MVP_DEMO_DESCRIPTOR
    payload = _load_json_object(path)
    run_dir = _descriptor_run_dir(data_root, payload)
    artifacts = _descriptor_artifacts(payload)
    return MvpDemoDescriptorStatus(
        data_root=data_root,
        descriptor_path=path,
        exists=path.is_file(),
        valid_json=payload is not None,
        contract_version=str(payload.get("contract_version", "")).strip() if payload else "",
        status=str(payload.get("status", "")).strip() if payload else "",
        preview_only=_bool_or_none(payload.get("preview_only")) if payload else None,
        publication_status=str(payload.get("publication_status", "")).strip() if payload else "",
        run_id=str(payload.get("run_id", "")).strip() if payload else "",
        run_dir=run_dir,
        run_dir_exists=run_dir.is_dir() if run_dir is not None else False,
        primary_profile_ids=tuple(_string_list(payload.get("primary_profile_ids") if payload else None)),
        contrast_profile_ids=tuple(_string_list(payload.get("contrast_profile_ids") if payload else None)),
        source_document_ids=tuple(_string_list(payload.get("source_document_ids") if payload else None)),
        source_families=tuple(_string_list(payload.get("source_families") if payload else None)),
        artifact_paths=artifacts,
        safety_flags=_descriptor_safety_flags(payload),
    )


def _inspect_review_run_candidate(run_dir: Path) -> ReviewRunCandidate | None:
    review_dir = run_dir / "historian_review"
    session_path = review_dir / "review_session.json"
    queue_path = review_dir / "review_queue.json"
    decisions_path = review_dir / "review_decisions_summary.json"
    ledger_path = run_dir / "mvp_consolidated_review_ledger.json"

    if not any(path.is_file() for path in (session_path, queue_path, decisions_path, ledger_path)):
        return None

    session = _load_json_object(session_path)
    queue = _load_json_object(queue_path)
    decisions = _load_json_object(decisions_path)
    ledger = _load_json_object(ledger_path)

    queue_count = _list_count(queue, ("items", "review_items"))
    decision_items = _decision_items(decisions)
    decision_count = len(decision_items)
    historical_decision_count = sum(1 for decision in decision_items if _is_substantive_decision(decision))
    profile_count = _list_count(ledger, ("profiles", "profile_records", "records"))
    session_item_count = _list_count(session, ("items", "worklist", "focus_items"))

    score = 0
    if session is not None:
        score += 30
    if queue is not None:
        score += 20
    if decisions is not None:
        score += 20
    if ledger is not None:
        score += 15
    score += min(queue_count, 20)
    score += min(historical_decision_count, 10) * 2
    score += min(profile_count, 10)
    score += min(session_item_count, 10)

    reasons = []
    if session is not None:
        reasons.append("review_session")
    if queue is not None:
        reasons.append("review_queue")
    if decisions is not None:
        reasons.append("decisioni")
    if ledger is not None:
        reasons.append("ledger")

    return ReviewRunCandidate(
        run_id=run_dir.name,
        run_dir=run_dir,
        score=score,
        profile_count=profile_count,
        review_queue_count=queue_count,
        decision_count=decision_count,
        historical_decision_count=historical_decision_count,
        session_item_count=session_item_count,
        reason=" + ".join(reasons) if reasons else "artefatti review parziali",
        review_session_path=session_path,
        review_queue_path=queue_path,
        review_decisions_path=decisions_path,
        ledger_path=ledger_path,
    )


def _inspect_consolidate_run_candidate(run_dir: Path) -> ConsolidateRunCandidate | None:
    review_dir = run_dir / "historian_review"
    ledger_path = run_dir / "mvp_consolidated_review_ledger.json"
    queue_path = review_dir / "review_queue.json"
    session_path = review_dir / "review_session.json"
    decisions_path = review_dir / "review_decisions_summary.json"

    if not any(path.is_file() for path in (ledger_path, queue_path, session_path, decisions_path)):
        return None

    ledger = _load_json_object(ledger_path)
    decisions = _load_json_object(decisions_path)
    profile_count = _list_count(ledger, ("profiles", "profile_records", "records"))
    decision_count = len(_decision_items(decisions))

    score = 0
    if ledger is not None:
        score += 40 + min(profile_count, 20)
    if decisions is not None:
        score += 20 + min(decision_count, 20)
    if session_path.is_file():
        score += 15
    if queue_path.is_file():
        score += 10

    reasons = []
    if ledger is not None:
        reasons.append("ledger_json_available")
    if decisions is not None:
        reasons.append("decisioni")
    if session_path.is_file():
        reasons.append("review_session")
    if queue_path.is_file():
        reasons.append("review_queue")

    return ConsolidateRunCandidate(
        run_id=run_dir.name,
        run_dir=run_dir,
        score=score,
        ledger_available=ledger is not None,
        review_queue_available=queue_path.is_file(),
        review_session_available=session_path.is_file(),
        decision_summary_available=decisions is not None,
        profile_count=profile_count,
        decision_count=decision_count,
        reason=" + ".join(reasons) if reasons else "artefatti consolidate parziali",
        ledger_path=ledger_path,
        review_queue_path=queue_path,
        review_session_path=session_path,
        review_decisions_path=decisions_path,
    )


def _project_root(start_dir: Path) -> Path:
    start_dir = start_dir.resolve()
    return start_dir.parent if start_dir.name == "memoria-engine" else start_dir


def _inventory_sections(section: str) -> tuple[str, ...]:
    if section == "all":
        return INVENTORY_SECTIONS
    return (section,)


def _command_data_root(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_data_root(explicit_data_root=args.data_root)
    except DataRootResolutionError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2

    exists = resolution.path.is_dir()
    print(str(resolution.path))
    print(f"source: {resolution.source}")
    print(f"exists: {str(exists).lower()}")
    if not exists:
        print(f"ERROR Data root non trovato: {resolution.path}", file=sys.stderr)
        return 1
    return 0


def _command_inventory(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_data_root(explicit_data_root=args.data_root)
    except DataRootResolutionError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2

    if not resolution.path.is_dir():
        print(f"Data root: {resolution.path}")
        print(f"Source: {resolution.source}")
        print(f"ERROR Data root non trovato: {resolution.path}", file=sys.stderr)
        return 1

    if args.section:
        inventories = [inspect_inventory_section(resolution.path, section) for section in _inventory_sections(args.section)]
        if args.output == "markdown":
            _print_inventory_markdown(resolution, inventories)
        else:
            _print_inventory_text(resolution, inventories)
        return 0 if all(inventory.exists for inventory in inventories) else 1

    print(f"Data root: {resolution.path}")
    print(f"Source: {resolution.source}")
    checks = inspect_required_dirs(resolution.path)
    if args.output == "markdown":
        _print_required_dirs_markdown(resolution, checks)
        return 0 if all(ok for _, ok in checks) else 1

    for name, ok in checks:
        _print_status_line(name, ok)
    return 0 if all(ok for _, ok in checks) else 1


def _command_doctor(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_data_root(explicit_data_root=args.data_root)
    except DataRootResolutionError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2

    print("Me.Mo.Ri.A doctor")
    print(f"Data root: {resolution.path}")
    print(f"Data root source: {resolution.source}")
    data_root_storage = LocalWorkspaceStorage(resolution.path)
    data_root_ok = data_root_storage.stat(".").is_dir
    _print_status_line("data-root", data_root_ok)

    print("")
    print("Data root folders:")
    dir_checks = (
        inspect_required_dirs(resolution.path, data_root_storage)
        if data_root_ok
        else [(name, False) for name in REQUIRED_DATA_ROOT_DIRS]
    )
    for name, ok in dir_checks:
        _print_status_line(name, ok)

    project_root = _project_root(Path.cwd())
    print("")
    print(f"Sibling repositories: {project_root}")
    sibling_checks = inspect_sibling_repositories(project_root, LocalWorkspaceStorage(project_root))
    for name, ok in sibling_checks:
        _print_status_line(name, ok)

    return 0 if data_root_ok and all(ok for _, ok in dir_checks) and all(ok for _, ok in sibling_checks) else 1


def _command_workspace_status(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_workspace(explicit_data_root=args.data_root)
    except (DataRootResolutionError, WorkspaceResolutionError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2

    print("Me.Mo.Ri.A workspace")
    print(f"provider: {resolution.provider}")
    print(f"source: {resolution.source}")
    if resolution.provider == "local":
        print(f"local_root: {resolution.local_root}")
    if resolution.pcloud is not None:
        print(f"pcloud_app_name: {resolution.pcloud.app_name}")
        print(f"pcloud_api_host: {resolution.pcloud.api_host}")
        print(f"pcloud_root: {resolution.pcloud.root}")
        print(f"pcloud_folderid: {resolution.pcloud.folder_id or '<not configured>'}")
        print(f"pcloud_client_id_ref: {resolution.pcloud.client_id_ref}")
        print(f"pcloud_client_id_configured: {str(resolution.pcloud.client_id_configured).lower()}")
        print(f"pcloud_client_secret_ref: {resolution.pcloud.client_secret_ref}")
        print(f"pcloud_client_secret_configured: {str(resolution.pcloud.client_secret_configured).lower()}")
        print(f"pcloud_access_token_ref: {resolution.pcloud.access_token_ref}")
        print(f"pcloud_access_token_configured: {str(resolution.pcloud.token_configured).lower()}")
        print(f"pcloud_mode: {resolution.pcloud.mode}")

    if args.list.strip():
        try:
            storage = build_workspace_storage(resolution)
            entries = storage.list_dir(args.list)
        except (NotImplementedError, ValueError, PCloudStorageError, WorkspaceResolutionError) as exc:
            print(f"ERROR {exc}", file=sys.stderr)
            return 2
        print("")
        print(f"list: {args.list}")
        if entries:
            for entry in entries[: args.limit]:
                marker = "dir" if entry.is_dir else "file"
                size = "" if entry.size is None else f" size={entry.size}"
                print(f"- {marker} {entry.path}{size}")
        else:
            print("- none")

    return 0


def _command_workspace_pcloud_auth_url(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_workspace(explicit_data_root=args.data_root)
        if resolution.pcloud is None:
            print("ERROR Il provider workspace selezionato non e' pcloud.", file=sys.stderr)
            return 2
        url = build_pcloud_authorize_url(
            resolution.pcloud,
            redirect_uri=args.redirect_uri,
            state=args.state,
            force_reapprove=args.force_reapprove,
        )
    except (DataRootResolutionError, WorkspaceResolutionError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
    print(url)
    print("Dopo l'approvazione, scambia il code con oauth2_token e salva solo l'access token nel .env locale.")
    return 0


def _command_workspace_pcloud_exchange_code(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_workspace(explicit_data_root=args.data_root)
        if resolution.pcloud is None:
            print("ERROR Il provider workspace selezionato non e' pcloud.", file=sys.stderr)
            return 2
        token = exchange_pcloud_oauth_code(
            resolution.pcloud,
            code=args.code,
            api_host=args.api_host,
        )
        if args.save_env:
            env_path = _nearest_env_path(Path.cwd())
            _upsert_env_value(env_path, resolution.pcloud.access_token_ref, token.access_token)
            _upsert_env_value(env_path, "MEMORIA_PCLOUD_API_HOST", token.api_host)
            print(f"Access token pCloud salvato in: {env_path}")
        else:
            print("Access token pCloud ottenuto.")
            print(f"Salvalo nel .env come {resolution.pcloud.access_token_ref}=<token> oppure rilancia con --save-env.")
        print(f"token_type: {token.token_type}")
        if token.uid:
            print(f"uid: {token.uid}")
        print(f"api_host: {token.api_host}")
    except (DataRootResolutionError, WorkspaceResolutionError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
    return 0


def _nearest_env_path(start_dir: Path) -> Path:
    current = start_dir.resolve()
    if current.is_file():
        current = current.parent
    for directory in [current, *current.parents]:
        env_path = directory / ".env"
        if env_path.exists():
            return env_path
    return current / ".env"


def _upsert_env_value(env_path: Path, key: str, value: str) -> None:
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    prefix = f"{key}="
    replacement = f"{key}={value}"
    updated = False
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(prefix) or stripped.startswith(f"export {prefix}"):
            new_lines.append(replacement)
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(replacement)
    env_path.write_text("\n".join(new_lines).rstrip() + "\n", encoding="utf-8")


def _command_profiles_status(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_data_root(explicit_data_root=args.data_root)
    except DataRootResolutionError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2

    if not resolution.path.is_dir():
        print(f"Data root: {resolution.path}")
        print(f"Source: {resolution.source}")
        print(f"ERROR Data root non trovato: {resolution.path}", file=sys.stderr)
        return 1

    explicit_index = Path(args.profiles_index).expanduser().resolve() if args.profiles_index.strip() else None
    status = inspect_profiles_status(resolution.path, explicit_index)
    if args.output == "markdown":
        _print_profiles_status_markdown(resolution, status)
    else:
        _print_profiles_status_text(resolution, status)

    if not status.index_exists:
        print(f"ERROR Indice profili non trovato: {status.index_path}", file=sys.stderr)
        return 1
    if status.missing_profile_files:
        return 1
    return 0


def _command_profiles_seed_migration(args: argparse.Namespace) -> int:
    try:
        resolution = resolve_data_root(explicit_data_root=args.data_root)
    except DataRootResolutionError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
    if not resolution.path.is_dir():
        print(f"ERROR Data root non trovato: {resolution.path}", file=sys.stderr)
        return 1
    index_path = (
        Path(args.profiles_index).expanduser().resolve()
        if args.profiles_index.strip()
        else resolution.path / DEFAULT_PROFILES_INDEX
    )
    output_dir = Path(args.output_dir).expanduser().resolve()
    try:
        audit = migrate_legacy_profile_seeds(
            profiles_index=index_path,
            output_dir=output_dir,
            expected_legacy_count=args.expected_legacy_count,
            apply=args.apply,
        )
    except (OSError, ValueError) as exc:
        print(f"ERROR Migrazione seed profili non eseguita: {exc}", file=sys.stderr)
        return 1
    print(f"Migrazione seed profili: {audit['status']}")
    print(f"Profili legacy previsti/trovati ora: {audit['expected_legacy_count']}/{audit['legacy_profile_count']}")
    if audit["status"] == "already_applied":
        print(f"Migrazione gia' applicata a {audit.get('previously_migrated_count', 0)} profili.")
    else:
        print(f"Profili migrati: {audit['migrated_count']}")
    audit_name = (
        "profile-seed-migration.audit.json"
        if args.apply or audit["status"] == "already_applied"
        else "profile-seed-migration.preview.json"
    )
    print(f"Audit: {output_dir / audit_name}")
    if args.apply:
        print(f"Backup: {output_dir / 'backups'}")
    else:
        print("Nessun profilo canonico modificato; usare --apply solo dopo aver verificato l'audit.")
    return 0


def _command_review_discover(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    _print_review_discovery(resolution, limit=args.limit)
    return 0


def _command_review_status(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    session_path = _active_review_session_path(resolution.path)
    session = _load_json_object(session_path)
    if session is None:
        _print_review_discovery(resolution, limit=args.limit)
        return 0

    print("Me.Mo.Ria review status")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print(f"Run attiva: {session.get('selected_run_id', '')}")
    worklist = _list_items(session.get("worklist"))
    total_count = _int_value(session.get("worklist_item_count"), len(worklist))
    decided_count = sum(1 for item in worklist if _is_decided_work_item(item))
    pending_count = max(total_count - decided_count, 0)
    print(f"Worklist item: {total_count}")
    print(f"Decisioni sessione: {decided_count}/{total_count}")
    print(f"Pendenti: {pending_count}")
    last_item_id = str(session.get("last_decision_item_id", "")).strip()
    if last_item_id:
        print(
            "Ultima decisione: "
            f"[{session.get('last_decision_item_number', '')}] {last_item_id} -> {session.get('last_selected_action', '')}"
        )
    print(f"Sessione: {session_path}")
    print(f"Review session JSON: {session.get('review_session_json', '')}")
    dashboard = _review_dashboard_paths(session)
    if dashboard is None:
        print("Dashboard: non verificabile dalla sessione attiva")
    elif dashboard["json"].is_file() or dashboard["markdown"].is_file():
        print("Dashboard: disponibile")
        print(f"  JSON: {dashboard['json']}")
        print(f"  Markdown: {dashboard['markdown']}")
    else:
        print("Dashboard: non generata")
    print("")
    print("Prossimo comando:")
    print(f'  memoria review work --data-root "{resolution.path}"')
    return 0


def _review_focus_worklist(session_payload: dict[str, object]) -> list[dict[str, object]]:
    review_focus = session_payload.get("review_focus")
    if not isinstance(review_focus, dict):
        return []
    worklist: list[dict[str, object]] = []
    display_number = 1
    for profile in _list_items(review_focus.get("profiles")):
        profile_id = str(profile.get("profile_id", ""))
        profile_label = str(profile.get("canonical_name", ""))
        for item in _list_items(profile.get("items")):
            worklist.append(
                {
                    "display_number": display_number,
                    "item_id": str(item.get("item_id", "")),
                    "source_item_id": str(item.get("source_item_id", "")),
                    "profile_id": profile_id,
                    "profile_label": profile_label,
                    "subject_kind": str(item.get("subject_kind", "")),
                    "item_type": str(item.get("item_type", "")),
                    "question": str(item.get("question", "")),
                    "source_document_id": str(item.get("source_document_id", "")),
                    "raw_file": str(item.get("raw_file", "")),
                    "metadata_file": str(item.get("metadata_file", "")),
                    "allowed_decisions": list(item.get("allowed_decisions", []))
                    if isinstance(item.get("allowed_decisions"), list)
                    else [],
                    "selected_action": str(item.get("selected_action", "pending")),
                    "decision_status": str(item.get("decision_status", "pending")),
                }
            )
            display_number += 1
    return worklist


def _command_review_start(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    if not args.preview:
        print("ERROR Per creare una sessione specificare --preview.", file=sys.stderr)
        return 1

    session_path = _active_review_session_path(resolution.path)
    existing = _load_json_object(session_path)
    if existing is not None:
        print("Me.Mo.Ria review start")
        print(f"Workspace: {resolution.path}")
        print("Modalita: preview-only")
        print(f"Run attiva: {existing.get('selected_run_id', '')}")
        print(f"Sessione già attiva: {session_path}")
        print("Nota: sessione già presente; nessuna riscrittura eseguita.")
        return 0

    candidates = inspect_review_run_candidates(resolution.path)
    requested_run_id = str(args.run_id).strip()
    candidate = next((item for item in candidates if item.run_id == requested_run_id), None) if requested_run_id else (candidates[0] if candidates else None)
    if candidate is None:
        if requested_run_id:
            print(f"ERROR Run review non trovata: {requested_run_id}", file=sys.stderr)
            return 1
        print("Nessuna run review trovata in risultati/runs.")
        print("Modalita: preview-only")
        return 0

    review_payload = _load_json_object(candidate.review_session_path)
    if review_payload is None:
        print(f"ERROR Review session non valida: {candidate.review_session_path}", file=sys.stderr)
        return 1
    worklist = _review_focus_worklist(review_payload)
    created_at = datetime.now(UTC).isoformat()
    session = {
        "@type": "MemoriaReviewSession",
        "created_at": created_at,
        "updated_at": created_at,
        "preview_only": True,
        "review_status": "unreviewed",
        "publication_status": "not_publishable_without_human_review",
        "selected_run_id": candidate.run_id,
        "selected_run_dir": str(candidate.run_dir),
        "discovery_score": candidate.score,
        "discovery_reason": candidate.reason,
        "review_session_json": str(candidate.review_session_path),
        "review_queue_json": str(candidate.review_queue_path),
        "review_decisions_summary_json": str(candidate.review_decisions_path),
        "consolidated_ledger_json": str(candidate.ledger_path),
        "worklist_item_count": len(worklist),
        "worklist": worklist,
        "note": "Sessione operativa preview-only: non registra decisioni, non crea verified_facts e non modifica profili JSON-LD.",
    }
    write_json(session_path, session)
    print("Me.Mo.Ria review start")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only")
    print(f"Run selezionata: {candidate.run_id}")
    print(f"Worklist item: {len(worklist)}")
    print(f"Sessione: {session_path}")
    print("")
    print(f'Prossimo comando: memoria review work --data-root "{resolution.path}"')
    print("Nota: sessione preview-only; non registra decisioni e non crea verified_facts.")
    return 0


def _command_review_work(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    session_path = _active_review_session_path(resolution.path)
    session = _load_json_object(session_path)
    if session is None:
        print("Nessuna sessione review attiva.")
        print("Avviare prima con PowerShell:")
        print(f'  .\\scripts\\memoria.ps1 review start --auto -WorkspaceRoot "{resolution.path}"')
        return 0

    print("Me.Mo.Ria review work")
    print(f"Run attiva: {session.get('selected_run_id', '')}")
    print("Modalita: preview-only/read-only")
    print("")
    worklist = _list_items(session.get("worklist"))
    if not worklist:
        print("La sessione attiva non contiene item numerabili.")
        print(f"Aprire: {session.get('review_session_json', '')}")
        return 0
    for item in worklist[: args.limit]:
        display_number = item.get("display_number", "")
        print(
            f"[{display_number}] {item.get('profile_label', '')} | "
            f"{item.get('subject_kind', '')} | {item.get('decision_status', '')}"
        )
        print(f"    Item: {item.get('item_id', '')}")
        print(f"    Documento: {item.get('source_document_id', '')}")
        raw_file = str(item.get("raw_file", "")).strip()
        metadata_file = str(item.get("metadata_file", "")).strip()
        if raw_file:
            print(f"    File sorgente: {raw_file}")
        if metadata_file:
            print(f"    Metadata: {metadata_file}")
        print(f"    Domanda: {item.get('question', '')}")
        print(f"    Comando decisionale PowerShell: .\\scripts\\memoria.ps1 review accept {display_number}")
        print(f"    Alternative: review reject {display_number} | review uncertain {display_number}")
    print("")
    print("Nota: comando Python read-only; non applica decisioni.")
    return 0


def _command_review_targets(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1

    session = _load_json_object(_active_review_session_path(resolution.path))
    if session is not None:
        run_id = str(session.get("selected_run_id", "")).strip()
        queue_path = Path(str(session.get("review_queue_json", "")).strip())
        session_path = Path(str(session.get("review_session_json", "")).strip())
    else:
        candidates = inspect_review_run_candidates(resolution.path)
        if not candidates:
            if args.format == "json":
                print(
                    json.dumps(
                        {
                            "@type": "MvpHistoricalReviewTargets",
                            "source_mode": "none",
                            "review_status": "no_review_run",
                            "publication_status": "not_publishable_without_human_review",
                            "preview_only": True,
                            "target_count": 0,
                            "counts_by_item_type": {},
                            "counts_by_profile": {},
                            "targets": [],
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                return 0
            print("Nessuna run review trovata in risultati/runs.")
            print("Modalita: preview-only/read-only")
            return 0
        candidate = candidates[0]
        run_id = candidate.run_id
        queue_path = candidate.review_queue_path
        session_path = candidate.review_session_path

    if not queue_path.is_file():
        print(f"ERROR Coda review non trovata: {queue_path}", file=sys.stderr)
        return 1
    payload = build_mvp_historical_review_targets(
        review_queue_json=queue_path,
        review_session_json=session_path if session_path.is_file() else None,
        limit=args.limit,
    )
    profile_ids = {profile_id.strip() for profile_id in args.profile_id if profile_id.strip()}
    if profile_ids:
        payload["targets"] = [
            target for target in payload["targets"] if str(target.get("profile_id", "")).strip() in profile_ids
        ]
        payload["target_count"] = len(payload["targets"])
        payload["counts_by_profile"] = dict(Counter(str(target.get("profile_id", "")) for target in payload["targets"]))
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print("Me.Mo.Ria review targets")
    print(f"Workspace: {resolution.path}")
    print(f"Run: {run_id or 'non selezionata'}")
    print("Modalita: preview-only/read-only")
    if profile_ids:
        print(f"Filtro profilo: {', '.join(sorted(profile_ids))}")
    print(f"Target storici: {payload['target_count']}")
    print("")
    for target in payload["targets"]:
        print(
            f"- {target.get('canonical_name', '')} | {target.get('item_type', '')} | "
            f"{target.get('review_status', '')}"
        )
        print(f"  Profilo: {target.get('profile_id', '')}")
        print(f"  Documento: {target.get('source_document_id', '')}")
        print(f"  Domanda: {target.get('historian_question', '')}")
        print(f"  Provenance: {', '.join(target.get('provenance', []))}")
    print("")
    print("Nota: comando Python read-only; non crea decisioni e non modifica profili o store.")
    return 0


def _command_review_claims_reconcile(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.candidate_claim_reconciliation import prepare_claim_reconciliation

    try:
        report = prepare_claim_reconciliation(
            request_json=Path(args.input), database=Path(args.source_documents_db), output_dir=Path(args.output_dir))
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR review claims-reconcile: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"reconciliation_path": str(Path(args.output_dir).resolve() / "claim-reconciliation.json"),
                      "claim_count": report["claim_count"], "group_count": report["group_count"],
                      "review_status": "unreviewed", "canonical_write_allowed": False}, ensure_ascii=False, indent=2))
    return 0


def _command_review_citation_prepare(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.bibliographic_citation_claims import prepare_citation_claim

    try:
        report = prepare_citation_claim(
            request_json=Path(args.input), source_documents_db=Path(args.source_documents_db),
            output_dir=Path(args.output_dir),
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR review citation-prepare: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_review_claims_build(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.candidate_evidence_claims import build_source_report_candidate_claims

    try:
        report = build_source_report_candidate_claims(
            report_json=Path(args.report_json), profile_id=args.profile_id, output_dir=Path(args.output_dir),
            source_document_ids=args.source_document_id,
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR review claims-build: {exc}", file=sys.stderr)
        return 1
    print(f"Manifest: {Path(args.output_dir).resolve() / 'candidate_evidence_claims_manifest.json'}")
    print(f"Profilo: {report['profile_id']}; claim candidati unreviewed: {report['claim_count']}")
    print("Preview-only: collegamenti documentali dal report; esistenza nel catalogo non verificata.")
    return 0


def _command_review_claims_preview(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
        build_candidate_evidence_claim_review,
    )

    try:
        report = build_candidate_evidence_claim_review(
            claims_json=Path(args.claims_json), source_documents_db=Path(args.source_documents_db),
            output_dir=Path(args.output_dir),
            quote_verification_path=Path(args.quote_verification) if args.quote_verification else None,
            claim_ids=args.claim_id,
            comparison_claim_id=args.comparison_claim_id,
            transcription_receipt=Path(args.transcription_receipt) if args.transcription_receipt else None,
            transcription_document_id=args.transcription_document_id,
            citation_claim_id=args.citation_claim_id,
            citation_selection=Path(args.citation_selection) if args.citation_selection else None,
            reconciliation_json=Path(args.reconciliation) if args.reconciliation else None,
        )
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        print(f"ERROR review claims-preview: {exc}", file=sys.stderr)
        return 1
    print("Me.Mo.Ria review claims-preview")
    print(f"Manifest: {Path(args.output_dir).resolve() / 'candidate_claim_review_manifest.json'}")
    print(f"Claim candidati: {report['counts']['claims']}")
    print(f"Input SHA-256: {report['claims_input']['sha256']}")
    if report.get("quote_verification"):
        print(f"Quote verification SHA-256: {report['quote_verification']['sha256']}")
        print(f"Quote diagnostics: {report['quote_status_counts']}")
    print("Review-only: nessuna decisione, promozione claim o modifica canonica.")
    print("SourceDocument: presenza verificata nel catalogo SQLite esplicito; contenuti non validati.")
    return 0


def _command_review_claims_prepare(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.online_capture_review_handoff import (
        build_online_capture_review_handoff,
    )

    try:
        handoff = build_online_capture_review_handoff(
            source_report=Path(args.report_json), profile_id=args.profile_id,
            document_id=args.source_document_id,
            source_documents_db=Path(args.source_documents_db), output_dir=Path(args.output_dir),
            quote_check=args.quote_check, comparison_claim_id=args.comparison_claim_id,
            transcription_receipt=Path(args.transcription_receipt) if args.transcription_receipt else None,
            transcription_document_id=args.transcription_document_id,
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"ERROR review claims-prepare: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "review_handoff": str(Path(args.output_dir).resolve() / "review-handoff.json"),
        "review_manifest": handoff["review_manifest"]["path"],
        "claim_count": handoff["claim_count"],
        "quote_status_counts": handoff.get("quote_status_counts"),
        "comparison_claim_id": handoff.get("comparison_claim_id"),
        "review_status": "unreviewed",
    }, ensure_ascii=False, indent=2))
    return 0


def _command_review_memory_inventory(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.research_memory_inventory import build_research_memory_inventory
    try:
        report = build_research_memory_inventory(receipt_paths=[Path(x) for x in args.receipt], output_dir=Path(args.output_dir))
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR review memory-inventory: {exc}", file=sys.stderr)
        return 1
    print(f"Research memory inventory: {Path(args.output_dir).resolve() / 'research-memory-inventory.json'}")
    print(f"Receipts: {report['receipt_count']}; decisions: {report['decision_count']}; profiles: {len(report['profile_ids'])}")
    print("Read-only: source receipts and artifacts were not modified.")
    return 0


def _command_review_memory_view(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.research_memory_view import build_research_memory_view
    try:
        report = build_research_memory_view(inventory_path=Path(args.inventory_json),
            output_dir=Path(args.output_dir), feedback_outcome_paths=[Path(x) for x in args.feedback_outcome],
            lineage_paths=[Path(x) for x in args.lineage], quote_verification_paths=[Path(x) for x in args.quote_verification])
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR review memory-view: {exc}", file=sys.stderr)
        return 1
    print(f"Research memory view: {Path(args.output_dir).resolve() / 'research-memory-view.json'}")
    print(f"Profiles: {len(report['profile_ids'])}; sessions: {report['session_count']}; decisions: {len(report['claim_decisions'])}; conflicts: {len(report['conflicts'])}")
    print(f"Feedback: {report['feedback_state']}; canonical writes disabled.")
    print(f"Lineage links: {len(report['source_document_lineage'])}; quote checks: {len(report['evidence_quote_checks'])}.")
    return 0


def _command_review_evidence_verify(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.claim_evidence_quote_verification import verify_claim_evidence_quotes
    try:
        report = verify_claim_evidence_quotes(claims_json=Path(args.claims_json),
            processed_text_paths=[Path(x) for x in args.processed_text], output_dir=Path(args.output_dir))
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR review evidence-verify: {exc}", file=sys.stderr)
        return 1
    print(f"Quote verification: {Path(args.output_dir).resolve() / 'quote-verification.json'}")
    print(f"Claims: {report['claim_count']}; statuses: {report['status_counts']}; input claims and receipts unchanged.")
    return 0


def _command_review_source_lineage_preview(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.source_document_lineage import build_source_document_lineage_preview
    try:
        report = build_source_document_lineage_preview(links_json=Path(args.links_json),
            catalog_db=Path(args.source_documents_db), output_dir=Path(args.output_dir))
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"ERROR review source-lineage-preview: {exc}", file=sys.stderr)
        return 1
    print(f"SourceDocument lineage: {Path(args.output_dir).resolve() / 'source-document-lineage.json'}")
    print(f"Links: {len(report['links'])}; unreviewed; catalog unchanged.")
    return 0


def _command_review_claims_wizard(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.candidate_evidence_claim_review import (
        _protect_catalog_output,
        run_candidate_evidence_claim_review_wizard,
    )

    manifest_path = Path(args.manifest or args.handoff)
    output_path = Path(args.output)
    try:
        if not sys.stdin.isatty():
            raise ValueError("Claim review wizard requires an interactive terminal.")
        if output_path.exists():
            raise ValueError("Review receipt output must be new.")
        receipt = run_candidate_evidence_claim_review_wizard(
            manifest_json=manifest_path, handoff_json=Path(args.handoff) if args.handoff else None)
        if receipt is None:
            print("Review annullata o non confermata; nessuna receipt scritta.")
            return 0
        protected = [manifest_path, Path(receipt["preview_manifest"]["path"]), Path(receipt["claims_input"]["path"])] + [
            Path(ref["path"]) for ref in receipt["preview_artifacts"].values()
        ]
        catalog_path = Path(receipt["source_documents_catalog"]["path"])
        protected.extend([catalog_path, Path(str(catalog_path) + "-wal"), Path(str(catalog_path) + "-shm")])
        _protect_catalog_output(output_path.parent.resolve(), receipt["source_documents_catalog"])
        _write_new_review_artifact(output_path, receipt, protected)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, EOFError, KeyboardInterrupt) as exc:
        print(f"ERROR review claims-wizard interrotto o non valido: {exc}", file=sys.stderr)
        return 1
    print(f"Review receipt: {output_path}")
    print("Decisioni candidate registrate; nessuna promozione, risoluzione identita o modifica canonica.")
    return 0


def _command_review_claims_updates_preview(args: argparse.Namespace) -> int:
    from caduti_fonti_report.candidate_profile_updates import build_reviewed_claim_profile_updates_preview

    try:
        report = build_reviewed_claim_profile_updates_preview(
            receipt_json=Path(args.receipt), profile_jsonld=Path(args.profile_jsonld), output_dir=Path(args.output_dir),
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR review claims-updates-preview: {exc}", file=sys.stderr)
        return 1
    print(f"Manifest: {Path(args.output_dir).resolve() / 'candidate_profile_updates_manifest.json'}")
    print(f"Profilo: {report['profile_id']}; aggiornamenti candidati pending: {report['candidate_update_count']}")
    print("Preview-only: nessuna patch, modifica profilo o promozione a verified facts.")
    return 0


def _command_review_decide(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    if not args.preview:
        print("ERROR Per registrare una decisione specificare --preview.", file=sys.stderr)
        return 1

    session_path = _active_review_session_path(resolution.path)
    session = _load_json_object(session_path)
    if session is None:
        print("ERROR Nessuna sessione review attiva.", file=sys.stderr)
        return 1

    requested_item = str(args.item).strip()
    worklist = _list_items(session.get("worklist"))
    work_item = next(
        (
            item
            for item in worklist
            if str(item.get("item_id", "")).strip() == requested_item
            or str(item.get("display_number", "")).strip() == requested_item
        ),
        None,
    )
    if work_item is None:
        print(f"ERROR Item review non trovato nella sessione attiva: {requested_item}", file=sys.stderr)
        return 1
    if _is_decided_work_item(work_item):
        print(f"ERROR Item review già deciso: {requested_item}", file=sys.stderr)
        return 1

    action = str(args.action).strip()
    allowed_actions = [value.strip() for value in _string_list(work_item.get("allowed_decisions")) if value.strip()]
    if not allowed_actions:
        print("ERROR Item senza allowed_decisions: impossibile registrare una decisione sicura.", file=sys.stderr)
        return 1
    if action not in allowed_actions:
        print(
            f"ERROR Azione non ammessa: {action}. Azioni ammesse: {', '.join(allowed_actions)}",
            file=sys.stderr,
        )
        return 1

    reviewed_at = datetime.now(UTC).isoformat()
    item_id = str(work_item.get("item_id", "")).strip()
    decisions_path = _review_decisions_compiled_path_from_session(resolution.path, session)
    queue_path = _review_queue_path_from_session(resolution.path, session)
    summary_path = _review_decisions_path_from_session(resolution.path, session)
    if not queue_path.is_file():
        print(f"ERROR Review queue non trovata: {queue_path}", file=sys.stderr)
        return 1
    if summary_path is None:
        print("ERROR Percorso summary decisioni non determinabile.", file=sys.stderr)
        return 1
    payload = _load_json_object(decisions_path) or {"@type": "MvpReviewDecisions", "decisions": []}
    decisions = _list_items(payload.get("decisions"))
    decision = next((item for item in decisions if str(item.get("item_id", "")).strip() == item_id), None)
    if decision is None:
        decision = {"@type": "ReviewDecision", "item_id": item_id}
        decisions.append(decision)
    decision.update(
        {
            "selected_action": action,
            "reviewer": "memoria-cli",
            "reviewed_at": reviewed_at,
            "notes": "Decisione preview-only tramite memoria review decide.",
        }
    )
    payload["decisions"] = decisions
    write_json(decisions_path, payload)
    build_mvp_review_decisions_summary(
        review_queue_json=queue_path,
        decisions_json=decisions_path,
        output_json=summary_path,
    )

    display_number = str(work_item.get("display_number", "")).strip()
    work_item["selected_action"] = action
    work_item["decision_status"] = "accepted"
    session["updated_at"] = reviewed_at
    session["last_decision_item_number"] = _int_value(display_number, 0)
    session["last_decision_item_id"] = item_id
    session["last_selected_action"] = action
    write_json(session_path, session)

    print("Me.Mo.Ria review decide")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only")
    print(f"Run attiva: {session.get('selected_run_id', '')}")
    print(f"Item: [{display_number}] {item_id}")
    print(f"Azione selezionata: {action}")
    print(f"Decisioni compilate: {decisions_path}")
    print(f"Sessione aggiornata: {session_path}")
    print("")
    print("Nota: non crea verified_facts e non modifica profili JSON-LD o evidence store.")
    return 0


def _command_review_decisions(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    status = inspect_review_decisions_status(resolution.path)
    print("Me.Mo.Ria review decisions")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print(f"Origine: {status.source}")
    print(f"Run: {status.run_id or 'non selezionata'}")
    print(f"Decision summary: {status.decisions_path if status.decisions_path is not None else 'non disponibile'}")
    print(f"Presente: {str(status.decisions_available).lower()}")
    print(f"Decisioni totali: {status.decision_count}")
    print(f"Decisioni storiche sostanziali: {status.historical_decision_count}")
    _print_count_block("selected_action", status.selected_actions)
    _print_count_block("decision_status", status.decision_statuses)
    _print_count_block("subject_kind", status.subject_kinds)
    print("")
    print("Nota: comando Python read-only; non registra decisioni e non modifica profili o store.")
    return 0


def _command_review_verified_facts(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    if not args.preview:
        print("ERROR Per generare verified facts specificare --preview.", file=sys.stderr)
        return 1

    session_path = _active_review_session_path(resolution.path)
    session = _load_json_object(session_path)
    candidate = None
    if session is not None:
        run_id = str(session.get("selected_run_id", "")).strip()
        review_session_json = str(session.get("review_session_json", "")).strip()
        review_dir = Path(review_session_json).parent if review_session_json else (
            resolution.path / "risultati" / "runs" / run_id / "historian_review"
        )
    else:
        candidates = inspect_review_run_candidates(resolution.path)
        candidate = candidates[0] if candidates else None
        if candidate is None:
            print("Nessuna run review trovata in risultati/runs.")
            print("Modalita: preview-only")
            return 0
        run_id = candidate.run_id
        review_dir = candidate.run_dir / "historian_review"

    evidence_db = resolution.path / "database" / "evidence.sqlite"
    output_json = Path(args.output_json).expanduser().resolve() if args.output_json.strip() else review_dir / "verified_facts.preview.json"
    output_md = Path(args.output_md).expanduser().resolve() if args.output_md.strip() else review_dir / "verified_facts.preview.md"
    profile_ids = [value.strip() for value in args.profile_id if value.strip()]
    try:
        preview = build_verified_facts_preview(
            evidence_db=evidence_db,
            evidence_source_run_id=[run_id],
            profile_id=profile_ids,
            output_json=output_json,
            output_md=output_md,
            limit=args.limit,
        )
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1

    print("Me.Mo.Ria review verified-facts")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only")
    print(f"Run: {run_id}")
    print(f"Evidence DB: {evidence_db}")
    print(f"Output JSON preview: {output_json}")
    print(f"Output Markdown preview: {output_md}")
    print(f"Fatti preview: {preview['fact_count']}")
    print(f"Decisioni escluse: {preview['excluded_decision_count']}")
    print("")
    print("Nota: non crea verified_facts canonici, non applica ProfilePatch e non modifica profili JSON-LD o evidence store.")
    return 0


def _command_mvp_status(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    status = inspect_mvp_demo_status(resolution.path)
    print("Me.Mo.Ria MVP demo status")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print("Golden run:")
    print(f"  Descriptor presente: {str(status.descriptor_status.exists).lower()}")
    print(f"  Descriptor JSON valido: {str(status.descriptor_status.valid_json).lower()}")
    print(f"  Status: {status.descriptor_status.status or 'missing'}")
    print(f"  Run canonica: {status.descriptor_status.run_id or 'missing'}")
    print(f"  Run dir presente: {str(status.descriptor_status.run_dir_exists).lower()}")
    print(f"  Artefatti dichiarati: {len(status.descriptor_status.artifact_paths)}")
    print(f"  Artefatti presenti: {sum(1 for _, _, exists in status.descriptor_status.artifact_paths if exists)}")
    preview_only = status.descriptor_status.preview_only
    print(f"  Preview-only: {_format_optional_bool(preview_only)}")
    publication_ready = dict(status.descriptor_status.safety_flags).get("publication_ready")
    if publication_ready is not None:
        print(f"  Publication ready: {str(publication_ready).lower()}")
    print(f"  Publication status: {status.descriptor_status.publication_status or 'missing'}")
    print("Profili:")
    print(f"  Indice presente: {str(status.profiles_status.index_exists).lower()}")
    print(f"  Profili caricati: {status.profiles_status.loaded_profiles}/{status.profiles_status.index_count}")
    print(f"  File profilo mancanti: {len(status.profiles_status.missing_profile_files)}")
    print("Review:")
    print(f"  Run candidate: {len(status.review_candidates)}")
    print(f"  Sessione attiva: {str(status.review_session_available).lower()}")
    print(f"  Decisioni: {status.review_decisions_status.decision_count}")
    print(f"  Decisioni storiche sostanziali: {status.review_decisions_status.historical_decision_count}")
    print("Consolidamento:")
    print(f"  Run candidate: {len(status.consolidate_candidates)}")
    print(f"  Sessione attiva: {str(status.consolidate_session_available).lower()}")
    active_consolidate_profiles = _active_consolidate_profile_count(resolution.path)
    if active_consolidate_profiles is not None:
        print(f"  Profili ledger attivo: {active_consolidate_profiles}")
    elif status.consolidate_candidates:
        print(f"  Profili ledger consigliato: {status.consolidate_candidates[0].profile_count}")
    else:
        print("  Profili ledger consigliato: 0")
    print("Fonti:")
    print(f"  Registry online presente: {str(status.sources_online.registry_exists).lower()}")
    print(f"  Fonti online abilitate: {status.sources_online.enabled_source_count}")
    print(f"  Profili candidati fonti: {status.sources_online.profile_count}")
    print(
        "  Offline intake: "
        f"{status.offline_intake.top_level_dirs} cartelle, {status.offline_intake.top_level_files} file"
    )
    print(
        "  Offline processati: "
        f"{status.offline_processed.top_level_dirs} cartelle, {status.offline_processed.top_level_files} file"
    )
    print("")
    print("Walkthrough read-only:")
    print(f'  memoria mvp demo --data-root "{resolution.path}"')
    print(f'  memoria mvp demo-build --data-root "{resolution.path}" --run-id <canonical-run-id>')
    print(f'  memoria profiles status --data-root "{resolution.path}"')
    print(f'  memoria review discover --data-root "{resolution.path}"')
    print(f'  memoria review status --data-root "{resolution.path}"')
    print(f'  memoria review work --data-root "{resolution.path}"')
    print(f'  memoria review decisions --data-root "{resolution.path}"')
    print(f'  memoria consolidate status --data-root "{resolution.path}"')
    print(f'  memoria sources online status --data-root "{resolution.path}"')
    print(f'  memoria sources offline status --data-root "{resolution.path}"')
    print("")
    print("Nota: comando Python read-only; non genera report, non crea run e non modifica il data root.")
    return 0


def _command_mvp_demo(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    explicit_descriptor = Path(args.descriptor).expanduser().resolve() if args.descriptor.strip() else None
    status = inspect_mvp_demo_descriptor(resolution.path, explicit_descriptor)
    print("Me.Mo.Ria MVP demo descriptor")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print(f"Descriptor: {status.descriptor_path}")
    print(f"Presente: {str(status.exists).lower()}")
    print(f"JSON valido: {str(status.valid_json).lower()}")
    if not status.exists:
        print("")
        print("Descriptor non ancora creato.")
        print("Path atteso T30:")
        print(f"  {resolution.path / DEFAULT_MVP_DEMO_DESCRIPTOR}")
        print("")
        print("Nota: comando Python read-only; non crea il descrittore e non modifica il data root.")
        return 1
    if not status.valid_json:
        print("ERROR Descriptor presente ma non leggibile come oggetto JSON.", file=sys.stderr)
        return 1

    print(f"Contract version: {status.contract_version or 'missing'}")
    print(f"Status: {status.status or 'missing'}")
    print(f"Preview-only: {_format_optional_bool(status.preview_only)}")
    print(f"Publication status: {status.publication_status or 'missing'}")
    print(f"Run: {status.run_id or 'missing'}")
    print(f"Run dir: {status.run_dir if status.run_dir is not None else 'missing'}")
    print(f"Run dir presente: {str(status.run_dir_exists).lower()}")
    print(f"Profili principali: {len(status.primary_profile_ids)}")
    for profile_id in status.primary_profile_ids:
        print(f"- {profile_id}")
    print(f"Profili contrasto: {len(status.contrast_profile_ids)}")
    for profile_id in status.contrast_profile_ids:
        print(f"- {profile_id}")
    print(f"Documenti sorgente: {len(status.source_document_ids)}")
    for document_id in status.source_document_ids:
        print(f"- {document_id}")
    print(f"Famiglie fonte: {', '.join(status.source_families) if status.source_families else 'none'}")
    print("Artefatti:")
    if status.artifact_paths:
        for name, path_text, exists in status.artifact_paths:
            print(f"- {name}: {path_text or 'missing'} | presente={str(exists).lower()}")
    else:
        print("- none")
    print("Safety:")
    if status.safety_flags:
        for name, value in status.safety_flags:
            print(f"- {name}: {str(value).lower()}")
    else:
        print("- none")
    print("")
    print("Nota: comando Python read-only; non crea run, non rigenera artefatti e non modifica il data root.")
    return 0


def _command_mvp_final_gate(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    run_dir = Path(args.run_dir).expanduser().resolve() if args.run_dir.strip() else None
    descriptor = Path(args.descriptor).expanduser().resolve() if args.descriptor.strip() else None
    if descriptor is None and run_dir is None:
        print("ERROR Specificare --run-dir oppure --descriptor.", file=sys.stderr)
        return 2
    if descriptor is None:
        assert run_dir is not None
        descriptor = run_dir / "memoria_mvp_demo.candidate.json"
    if run_dir is None:
        payload = _load_json_object(descriptor)
        run_dir_text = str(payload.get("run_dir", "")).strip() if payload else ""
        if run_dir_text:
            run_dir = Path(run_dir_text).expanduser().resolve()
        else:
            run_id = str(payload.get("run_id", "")).strip() if payload else ""
            run_dir = resolution.path / "risultati" / "runs" / run_id
    active_descriptor = Path(args.active_descriptor).expanduser().resolve() if args.active_descriptor.strip() else None
    report = build_mvp_final_gate_report(
        run_dir=run_dir,
        candidate_descriptor_json=descriptor,
        active_descriptor_json=active_descriptor,
    )
    print("Me.Mo.Ria T33 final gate")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print(f"Gate status: {report.get('gate_status', '')}")
    print(f"Run candidata: {report.get('candidate_run_id', '') or 'missing'}")
    print(f"Descriptor candidato: {report.get('candidate_descriptor_json', '')}")
    print(f"Descriptor attivo: {report.get('active_descriptor_json', '') or 'not_checked'}")
    print(f"Funding package: {report.get('funding_overall_status', '') or 'missing'}")
    print(f"Blocker tecnici: {report.get('blocker_count', 0)}")
    print(f"Review blocker: {report.get('review_blocker_count', 0)}")
    print("")
    print("Checklist:")
    for item in _list_items(report.get("checks")):
        print(f"- {item.get('id', '')}: {item.get('status', '')} | {item.get('note', '')}")
    print("")
    print("Prossime azioni:")
    for action in _string_list(report.get("next_actions")):
        print(f"- {action}")
    print("")
    print(
        "Nota: comando Python read-only; non promuove descriptor, non applica ProfilePatch "
        "e non crea verified facts canonici."
    )
    return 0 if report.get("gate_status") == "ready_for_human_approval" else 1


def _command_mvp_demo_build(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    output_descriptor = Path(args.output_descriptor).expanduser().resolve() if args.output_descriptor.strip() else None
    output_reconciliation = (
        Path(args.output_reconciliation).expanduser().resolve() if args.output_reconciliation.strip() else None
    )
    output_aligned_ledger = Path(args.output_aligned_ledger).expanduser().resolve() if args.output_aligned_ledger.strip() else None
    build_kwargs = {
        "data_root": resolution.path,
        "run_id": args.run_id,
        "primary_profile_id": args.primary_profile_id,
        "contrast_profile_id": args.contrast_profile_id,
        "source_document_id": args.source_document_id,
        "ledger_json": Path(args.ledger).expanduser().resolve() if args.ledger.strip() else None,
        "review_queue_json": Path(args.review_queue).expanduser().resolve() if args.review_queue.strip() else None,
        "review_decisions_summary_json": (
            Path(args.review_decisions_summary).expanduser().resolve() if args.review_decisions_summary.strip() else None
        ),
        "verified_facts_preview_json": (
            Path(args.verified_facts_preview).expanduser().resolve() if args.verified_facts_preview.strip() else None
        ),
        "profile_patch_preview_json": (
            Path(args.profile_patch_preview).expanduser().resolve() if args.profile_patch_preview.strip() else None
        ),
        "readiness_report_json": (
            Path(args.readiness_report).expanduser().resolve() if args.readiness_report.strip() else None
        ),
    }
    aligned_ledger_label = output_aligned_ledger if output_aligned_ledger is not None else "skipped"
    if output_aligned_ledger is not None:
        try:
            build_mvp_demo_aligned_ledger(
                data_root=resolution.path,
                run_id=args.run_id,
                primary_profile_id=args.primary_profile_id,
                contrast_profile_id=args.contrast_profile_id,
                source_document_id=args.source_document_id,
                ledger_json=build_kwargs["ledger_json"],
                output_json=output_aligned_ledger,
            )
        except (FileNotFoundError, ValueError) as exc:
            print(f"ERROR {exc}", file=sys.stderr)
            return 1
        build_kwargs["ledger_json"] = output_aligned_ledger
    try:
        descriptor = build_mvp_demo_descriptor(**build_kwargs)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1

    reconciliation = descriptor.get("reconciliation", {}) if isinstance(descriptor.get("reconciliation"), dict) else {}
    review = descriptor.get("review", {}) if isinstance(descriptor.get("review"), dict) else {}
    readiness = descriptor.get("readiness", {}) if isinstance(descriptor.get("readiness"), dict) else {}
    readiness_status = str(readiness.get("status", "unknown"))
    is_ready = readiness_status == "ready_for_internal_demo"
    if is_ready and (output_descriptor is not None or output_reconciliation is not None):
        descriptor = build_mvp_demo_descriptor(
            **build_kwargs,
            output_json=output_descriptor,
            output_reconciliation_md=output_reconciliation,
        )
        reconciliation = descriptor.get("reconciliation", {}) if isinstance(descriptor.get("reconciliation"), dict) else {}
        review = descriptor.get("review", {}) if isinstance(descriptor.get("review"), dict) else {}
        readiness = descriptor.get("readiness", {}) if isinstance(descriptor.get("readiness"), dict) else {}
    descriptor_output_label = output_descriptor if output_descriptor is not None else "skipped"
    reconciliation_output_label = output_reconciliation if output_reconciliation is not None else "skipped"
    if not is_ready:
        if output_descriptor is not None:
            descriptor_output_label = f"{output_descriptor} (blocked, not written)"
        if output_reconciliation is not None:
            reconciliation_output_label = f"{output_reconciliation} (blocked, not written)"
    compatibility_counts = reconciliation.get("compatibility_counts", {})
    print("Me.Mo.Ria MVP demo descriptor build")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only")
    print("")
    print(f"Run: {descriptor.get('run_id', '')}")
    print(f"Run dir: {descriptor.get('run_dir', '')}")
    print(f"Aligned ledger output: {aligned_ledger_label}")
    print(f"Descriptor output: {descriptor_output_label}")
    print(f"Reconciliation output: {reconciliation_output_label}")
    print(f"Profili principali: {len(descriptor.get('primary_profile_ids', []))}")
    print(f"Profili contrasto: {len(descriptor.get('contrast_profile_ids', []))}")
    print(f"Documenti sorgente: {len(descriptor.get('source_document_ids', []))}")
    print(f"Famiglie coperte nel descriptor: {', '.join(descriptor.get('source_families', [])) or 'none'}")
    print(f"Readiness: {readiness_status}")
    print(f"Readiness errors: {readiness.get('error_count', 0)}")
    for error in readiness.get("errors", []):
        print(f"- ERROR {error}")
    print(f"Readiness warnings: {readiness.get('warning_count', 0)}")
    for warning in readiness.get("warnings", []):
        print(f"- WARNING {warning}")
    print("Azioni successive:")
    for action in readiness.get("next_actions", []):
        print(f"- {action}")
    print(f"Famiglie selezionate: {', '.join(readiness.get('selected_source_families', [])) or 'none'}")
    print(f"Famiglie coperte: {', '.join(readiness.get('covered_source_families', [])) or 'none'}")
    print(f"Famiglie mancanti: {', '.join(readiness.get('missing_source_families', [])) or 'none'}")
    print(f"Documenti coperti: {readiness.get('covered_document_count', 0)}/{readiness.get('selected_document_count', 0)}")
    print("Diagnostica famiglie:")
    for item in readiness.get("source_family_diagnostics", []):
        if not isinstance(item, dict):
            continue
        print(
            "- FAMILY_STATUS "
            f"{item.get('source_family', '')} | "
            f"coverage={item.get('coverage_status', '')} | "
            f"blocked_by={item.get('blocking_reason', '')} | "
            f"selected_documents={item.get('selected_document_count', 0)} | "
            f"covered_documents={item.get('covered_document_count', 0)} | "
            f"missing_documents={item.get('missing_document_count', 0)}"
        )
    print("Diagnostica documenti:")
    for item in readiness.get("document_diagnostics", []):
        if not isinstance(item, dict):
            continue
        print(
            "- DOCUMENT_STATUS "
            f"{item.get('source_document_id', '')} | "
            f"family={item.get('source_family', '')} | "
            f"reconciliation={item.get('reconciliation_status', '')} | "
            f"profile_scope={item.get('profile_scope_status', '')} | "
            f"claims={item.get('candidate_claim_status', '')} | "
            f"blocked_by={item.get('blocking_reason', '')}"
        )
    print("Piano riallineamento preview:")
    alignment_plan = readiness.get("alignment_plan", [])
    if isinstance(alignment_plan, list) and alignment_plan:
        for item in alignment_plan:
            if not isinstance(item, dict):
                continue
            print(
                "- ALIGNMENT_STEP "
                f"{item.get('step', '')} | "
                f"action={item.get('action', '')} | "
                f"document={item.get('source_document_id', '')} | "
                f"family={item.get('source_family', '')} | "
                f"reason={item.get('reason', '')}"
            )
    else:
        print("- none")
    for document_id in readiness.get("covered_source_document_ids", []):
        print(f"- COVERED_DOCUMENT {document_id}")
    for document_id in readiness.get("missing_source_document_ids", []):
        print(f"- MISSING_DOCUMENT {document_id}")
    for document_id in readiness.get("missing_documents_present_in_selected_profiles", []):
        print(f"- MISSING_DOCUMENT_PRESENT_IN_SELECTED_PROFILES {document_id}")
    for document_id in readiness.get("missing_documents_absent_from_selected_profiles", []):
        print(f"- MISSING_DOCUMENT_ABSENT_FROM_SELECTED_PROFILES {document_id}")
    for document_id in readiness.get("missing_documents_without_candidate_claims", []):
        print(f"- MISSING_DOCUMENT_WITHOUT_CANDIDATE_CLAIMS {document_id}")
    for document_id in readiness.get("missing_documents_with_claims_outside_selected_profiles", []):
        print(f"- MISSING_DOCUMENT_WITH_CLAIMS_OUTSIDE_SELECTED_PROFILES {document_id}")
    print(f"Righe riconciliazione: {reconciliation.get('row_count', 0)}")
    print("Compatibilita:")
    if isinstance(compatibility_counts, dict) and compatibility_counts:
        for name in sorted(str(key) for key in compatibility_counts):
            print(f"- {name}: {compatibility_counts.get(name)}")
    else:
        print("- none: 0")
    print(f"Decisioni sostanziali: {review.get('substantive_decision_count', 0)}")
    print(f"Verified facts preview: {review.get('verified_fact_preview_count', 0)}")
    print(f"ProfilePatch preview: {review.get('profile_patch_preview_count', 0)}")
    print("")
    if not is_ready:
        print("Nota: readiness bloccata; nessun output e' stato scritto, anche se richiesto.")
        return 1
    print("Nota: non crea run, non applica decisioni, non applica ProfilePatch e scrive solo sugli output espliciti.")
    return 0


def _command_consolidate_research(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.research_import import prepare_research_import, retrieve_research

    try:
        output = Path(args.output_json).resolve() if args.output_json else None
        if output and (output.exists() or output == Path(args.database).resolve()):
            raise ValueError("Output must be a new file, distinct from the database")
        if args.consolidate_command == "research-retrieve":
            if args.unapplied_reviews:
                from .document_analysis.research_import import retrieve_unapplied_reviews
                report = retrieve_unapplied_reviews(database=Path(args.database))
            elif args.source_run_id:
                from .document_analysis.research_import import retrieve_run_research
                report = retrieve_run_research(database=Path(args.database), run_id=args.source_run_id)
            elif args.source_document_id:
                from .document_analysis.research_import import retrieve_source_research
                report = retrieve_source_research(database=Path(args.database), document_id=args.source_document_id)
            else:
                report = retrieve_research(database=Path(args.database), profile_id=args.profile_id,
                    profiles_index=Path(args.profiles_index) if args.profiles_index else None,
                    entity_jsonld=Path(args.entity_jsonld) if args.entity_jsonld else None)
        elif args.source_associations:
            if args.semantic_manifest or args.reconciliation or args.validation_catalog or args.receipt or args.document_preview:
                raise ValueError("Source associations cannot be combined with other imports")
            from caduti_fonti_report.document_analysis.research_import import prepare_source_associations
            report = prepare_source_associations(manifest=Path(args.source_associations), database=Path(args.database),
                run_id=args.run_id, profiles_index=Path(args.profiles_index) if args.profiles_index else None,
                apply=args.apply, expected_payload_hash=args.expected_payload_hash)
        elif args.semantic_manifest:
            if args.reconciliation or args.validation_catalog or args.receipt or args.document_preview:
                raise ValueError("Semantic manifest cannot be combined with claim import inputs")
            from caduti_fonti_report.document_analysis.semantic_bundle import prepare_semantic_bundle
            report = prepare_semantic_bundle(manifest=Path(args.semantic_manifest), database=Path(args.database),
                run_id=args.run_id, apply=args.apply, expected_payload_hash=args.expected_payload_hash)
        elif args.receipt and not (args.reconciliation or args.validation_catalog or args.document_preview):
            from caduti_fonti_report.document_analysis.research_import import prepare_receipt_import
            report = prepare_receipt_import(receipts=[Path(p) for p in args.receipt], database=Path(args.database),
                run_id=args.run_id, apply=args.apply, expected_payload_hash=args.expected_payload_hash)
        else:
            if not args.reconciliation or not args.validation_catalog or not args.document_preview:
                raise ValueError("Claim import requires reconciliation, validation catalog and document previews")
            report = prepare_research_import(reconciliation=Path(args.reconciliation),
                validation_catalog=Path(args.validation_catalog), receipts=[Path(p) for p in args.receipt],
                document_previews=[Path(p) for p in args.document_preview], database=Path(args.database),
                run_id=args.run_id, apply=args.apply)
        encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("x", encoding="utf-8") as handle:
                handle.write(encoded)
            print(f"{report['@type']}: {output}")
        else:
            print(encoded, end="")
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"ERROR consolidate {args.consolidate_command}: {exc}", file=sys.stderr)
        return 1
    return 0


def _command_consolidate_discover(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    _print_consolidate_discovery(resolution, limit=args.limit)
    return 0


def _command_consolidate_status(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    session_path = _active_consolidate_session_path(resolution.path)
    session = _load_json_object(session_path)
    if session is None:
        _print_consolidate_discovery(resolution, limit=args.limit)
        return 0
    descriptor_status = inspect_mvp_demo_descriptor(resolution.path)
    active_run_id = str(session.get("selected_run_id", "")).strip()

    print("Me.Mo.Ria consolidate status")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print(f"Run attiva: {active_run_id}")
    print(f"Score: {session.get('discovery_score', '')}")
    print(f"Motivo: {session.get('discovery_reason', '')}")
    print(f"Sessione: {session_path}")
    print(f"Run dir: {session.get('selected_run_dir', '')}")
    print(f"Ledger: {session.get('selected_ledger_json', '')}")
    if descriptor_status.exists and descriptor_status.valid_json:
        print("Demo golden run:")
        print(f"  Run canonica: {descriptor_status.run_id or 'missing'}")
        print(f"  Status: {descriptor_status.status or 'missing'}")
        print(f"  Artefatti presenti: {sum(1 for _, _, exists in descriptor_status.artifact_paths if exists)}")
        if descriptor_status.run_id and descriptor_status.run_id != active_run_id:
            print("  Nota: la sessione consolidate attiva non coincide con la golden run demo.")
    print("")
    print("Prossimi comandi PowerShell preview:")
    print(f'  .\\scripts\\memoria.ps1 consolidate dry-run -WorkspaceRoot "{resolution.path}"')
    print(f'  .\\scripts\\memoria.ps1 consolidate run --preview -WorkspaceRoot "{resolution.path}"')
    print("")
    print("Nota: comando Python read-only; non rigenera ledger e non scrive nello store.")
    return 0


def _command_sources_online_discover(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    _print_sources_online_discovery(
        resolution,
        limit=args.limit,
        subject_kind=args.subject_kind,
        subject_id=args.subject_id,
        subject_label=args.subject_label,
        profile_id=args.profile_id,
    )
    return 0


def _command_sources_online_status(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    session_path = _active_sources_online_session_path(resolution.path)
    session = _load_json_object(session_path)
    if session is None:
        _print_sources_online_discovery(
            resolution,
            limit=args.limit,
            subject_kind=args.subject_kind,
            subject_id=args.subject_id,
            subject_label=args.subject_label,
            profile_id=args.profile_id,
        )
        return 0

    print("Me.Mo.Ria sources online status")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print("Sessione sources online attiva:")
    print(f"  Path: {session_path}")
    print("  Stato: presente")
    subject = session.get("subject") if isinstance(session.get("subject"), dict) else {}
    candidate_query = session.get("candidate_query") if isinstance(session.get("candidate_query"), dict) else {}
    print(f"  Soggetto: {subject.get('kind', '')} {subject.get('id', '')}")
    print(f"  Etichetta: {subject.get('label', '')}")
    print(f"  Query seed candidata: {candidate_query.get('seed', '')}")
    print(f"  Intake proposto: {session.get('proposed_intake_path', '')}")
    print(f"  Preview-only: {session.get('preview_only', '')}")
    candidate_sources = _list_items(session.get("candidate_sources"))
    if candidate_sources:
        print("")
        print("Fonti candidate sessione:")
        for source in candidate_sources[: args.limit]:
            print(f"- {source.get('source_id', '')} | {source.get('status', '')}")
    print("")
    print("Nota: comando Python read-only; non avvia rete, browser, download, pipeline o import.")
    return 0


def _command_sources_offline_discover(args: argparse.Namespace) -> int:
    resolution = _resolve_existing_data_root_for_command(args)
    if resolution is None:
        return 1
    _print_sources_offline_discovery(resolution, limit=args.limit)
    return 0


def _command_sources_offline_status(args: argparse.Namespace) -> int:
    return _command_sources_offline_discover(args)


def _command_documents_register_ocr_source(args: argparse.Namespace) -> int:
    import sqlite3

    from caduti_fonti_report.document_analysis.ocr_source_document_registration import register_ocr_source_document

    try:
        report = register_ocr_source_document(manifest_path=Path(args.manifest), database_path=Path(args.database),
            sources_registry_path=Path(args.sources_registry) if args.sources_registry else None, apply=args.apply)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"Errore documents register-ocr-source: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_place_preview(args: argparse.Namespace) -> int:
    try:
        manifest = run_place_preview(
            segments_dir=Path(args.segments_dir), places_index_json=Path(args.places_index_json),
            place_jsonld=Path(args.place_jsonld), candidate_claims_json=Path(args.candidate_claims_json),
            source_documents_db=Path(args.source_documents_db), output_dir=Path(args.output_dir),
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents place-preview: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"manifest": str(Path(args.output_dir) / "manifest.json"),
                      "place_id": manifest["place_id"], "counts": manifest["counts"],
                      "preview_only": manifest["preview_only"]}, ensure_ascii=False, indent=2))
    return 0


def _command_documents_event_preview(args: argparse.Namespace) -> int:
    try:
        manifest = run_historical_event_preview(
            segments_dir=Path(args.segments_dir), events_index_json=Path(args.events_index_json),
            event_jsonld=Path(args.event_jsonld), candidate_claims_json=Path(args.candidate_claims_json),
            source_documents_db=Path(args.source_documents_db), output_dir=Path(args.output_dir),
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents event-preview: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"manifest": str(Path(args.output_dir) / "manifest.json"),
                      "event_id": manifest["event_id"], "counts": manifest["counts"],
                      "preview_only": manifest["preview_only"]}, ensure_ascii=False, indent=2))
    return 0


def _command_documents_relationship_preview(args: argparse.Namespace) -> int:
    try:
        result = build_candidate_entity_relationships(
            person_links_json=Path(args.person_links_json), place_links_json=Path(args.place_links_json),
            event_links_json=Path(args.event_links_json), output_dir=Path(args.output_dir),
        )
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        print(f"Errore documents relationship-preview: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"manifest": str(Path(args.output_dir) / "manifest.json"),
                      "relationship_count": result["relationship_count"],
                      "source_document_count": result["source_document_count"],
                      "preview_only": result["preview_only"]}, ensure_ascii=False, indent=2))
    return 0


def _command_feedback_evaluate(args: argparse.Namespace) -> int:
    try:
        report = build_feedback_loop_evaluation(
            feedback_plan_json=Path(args.feedback_plan_json),
            outcome_json=[Path(path) for path in args.outcome_json],
            candidate_claims_json=Path(args.candidate_claims_json) if args.candidate_claims_json else None,
            measurements_json=Path(args.measurements_json) if args.measurements_json else None,
            review_summary_json=Path(args.review_summary_json) if args.review_summary_json else None,
            output_json=Path(args.output_json),
            output_md=Path(args.output_md) if args.output_md else None,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore feedback evaluate: {exc}", file=sys.stderr)
        return 1
    statuses = {name: metric["status"] for name, metric in report.get("metrics", {}).items()}
    print(json.dumps({
        "evaluation": str(Path(args.output_json)),
        "markdown": str(Path(args.output_md)) if args.output_md else None,
        "accepted_outcome_count": len(report.get("accepted_outcome_ids", [])),
        "excluded_outcome_count": report.get("excluded_outcome_count", 0),
        "metric_status": statuses,
        "audit_only": True,
    }, ensure_ascii=False, indent=2))
    return 0


def _command_feedback_plan(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.feedback_search_plan import build_feedback_search_plan

    try:
        report = build_feedback_search_plan(
            actions_json=Path(args.actions_json),
            links_json=Path(args.links_json) if args.links_json else None,
            profiles_index=Path(args.profiles_index),
            sources_yaml=Path(args.sources_yaml),
            output_json=Path(args.output_json),
            output_md=Path(args.output_md) if args.output_md else None,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore feedback plan: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "plan_set": str(Path(args.output_json)),
        "markdown": str(Path(args.output_md)) if args.output_md else None,
        "plan_count": report["plan_count"],
        "skipped_count": report["skipped_count"],
        "review_status": report["review_status"],
        "execution_allowed": report["execution_allowed"],
        "online_search_started": report["online_search_started"],
    }, ensure_ascii=False, indent=2))
    return 0


def _command_feedback_actions_build(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.research_feedback_actions import (
        build_document_research_feedback_actions,
    )

    try:
        if args.claim_review_receipt:
            from caduti_fonti_report.document_analysis.claim_review_feedback import build_claim_review_feedback_actions

            if args.output_dir or args.profile_id or args.person_mention_id:
                raise ValueError("Claim review feedback uses the receipt profile IDs and aggregate outputs.")
            report = build_claim_review_feedback_actions(
                receipt_path=Path(args.claim_review_receipt), claim_ids=args.claim_id,
                suggested_sources=args.suggested_source, output_json=Path(args.output_json),
                output_md=Path(args.output_md) if args.output_md else None,
            )
        else:
            if args.claim_id or args.suggested_source:
                raise ValueError("--claim-id and --suggested-source require --claim-review-receipt.")
            report = build_document_research_feedback_actions(
                mentions_dir=Path(args.mentions_dir),
                output_dir=Path(args.output_dir) if args.output_dir else None,
                output_json=Path(args.output_json),
                output_md=Path(args.output_md) if args.output_md else None,
                person_mention_ids=args.person_mention_id,
                profile_id=args.profile_id or "",
            )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore feedback actions: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "actions": str(Path(args.output_json)),
        "markdown": str(Path(args.output_md)) if args.output_md else None,
        "document_count": report["document_count"],
        "action_count": report["action_count"],
        "skipped_count": report["skipped_count"],
        "preview_only": True,
    }, ensure_ascii=False, indent=2))
    return 0


def _command_feedback_outcome(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.feedback_loop_outcome import build_feedback_loop_outcome

    try:
        report = build_feedback_loop_outcome(
            feedback_plan_json=Path(args.feedback_plan_json),
            review_summary_json=Path(args.review_summary_json) if args.review_summary_json else None,
            action_id=args.action_id,
            plan_id=args.plan_id,
            source_id=args.source_id,
            strategy_ids=args.strategy_id,
            outcome_status=args.outcome_status,
            execution_mode=args.execution_mode,
            query=args.query,
            result_source_document_ids=args.result_source_document_id,
            source_documents_db=Path(args.source_documents_db) if args.source_documents_db else None,
            notes=args.notes,
            run_id=args.run_id,
            executed_at=args.executed_at or None,
            output_json=Path(args.output_json),
            output_md=Path(args.output_md) if args.output_md else None,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore feedback outcome: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "outcome": str(Path(args.output_json)),
        "markdown": str(Path(args.output_md)) if args.output_md else None,
        "outcome_id": report["feedback_loop_outcome_id"],
        "status": report["outcome_status"],
        "loop_status": report["loop_status"],
        "run_id": report["run_id"],
        "executed_at": report["executed_at"],
        "profile_write_allowed": report["profile_write_allowed"],
        "claim_promotion_allowed": report["claim_promotion_allowed"],
    }, ensure_ascii=False, indent=2))
    return 0


def _command_feedback_triage_build_table(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.research_feedback_triage import (
        build_research_feedback_actions_review_table,
    )

    try:
        table = build_research_feedback_actions_review_table(
            actions_json=Path(args.actions_json), output_md=Path(args.output_md), limit=args.limit,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore feedback triage build-table: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"review_table_md": str(Path(args.output_md)), "action_count": table["action_count"],
                      "review_status": table["review_status"]}, ensure_ascii=False, indent=2))
    return 0


def _command_feedback_triage_summarize_table(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.research_feedback_triage import (
        summarize_research_feedback_actions_review_table,
    )

    try:
        summary = summarize_research_feedback_actions_review_table(
            actions_json=Path(args.actions_json), review_table_md=Path(args.review_table_md),
            output_json=Path(args.output_json), output_md=Path(args.output_md),
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore feedback triage summarize-table: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"review_summary_json": str(Path(args.output_json)),
                      "review_summary_md": str(Path(args.output_md)),
                      "review_status": summary["review_status"], "accepted_count": summary["accepted_count"],
                      "pending_count": summary["pending_count"], "invalid_count": summary["invalid_count"],
                      "review_timing_counts": summary["review_timing_counts"]}, ensure_ascii=False, indent=2))
    return 0


def _command_feedback_triage_review_wizard(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.research_feedback_triage import run_research_feedback_triage_wizard

    try:
        if not sys.stdin.isatty():
            raise ValueError("Feedback triage review wizard requires an interactive terminal.")
        summary = run_research_feedback_triage_wizard(
            actions_json=Path(args.actions_json),
            output_review_table_md=Path(args.output_review_table_md),
            output_json=Path(args.output_json), output_md=Path(args.output_md),
        )
        if summary is None:
            print("Review annullata; nessun artifact scritto.")
            return 0
    except (OSError, ValueError, TypeError, KeyError, EOFError, KeyboardInterrupt) as exc:
        print(f"Feedback triage wizard interrotto o non valido: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"review_table_md": str(Path(args.output_review_table_md)),
                      "review_summary_json": str(Path(args.output_json)),
                      "review_summary_md": str(Path(args.output_md)),
                      "review_status": summary["review_status"],
                      "accepted_count": summary["accepted_count"],
                      "review_timing_counts": summary["review_timing_counts"]}, ensure_ascii=False, indent=2))
    return 0


def _write_new_review_artifact(output_path: Path, payload: dict[str, object], protected: list[Path]) -> None:
    output = output_path.resolve()
    if any(output == path.resolve() for path in protected):
        raise ValueError("Review output must not overwrite an input or preview artifact.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def _command_documents_preview_review_template(args: argparse.Namespace) -> int:
    manifest_path, output_path = Path(args.manifest), Path(args.output)
    try:
        template = build_entity_preview_review_template(manifest_json=manifest_path)
        _write_new_review_artifact(output_path, template, [manifest_path] + [
            Path(str(ref["path"])) for ref in template["preview_artifacts"].values()
        ])
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents preview-review-template: {exc}", file=sys.stderr)
        return 1
    print(f"Review template: {output_path}")
    return 0


def _command_documents_preview_review_record(args: argparse.Namespace) -> int:
    manifest_path, decisions_path, output_path = Path(args.manifest), Path(args.decisions_json), Path(args.output)
    try:
        receipt = build_entity_preview_review_receipt(manifest_json=manifest_path, decisions_json=decisions_path)
        protected = [manifest_path, decisions_path] + [
            Path(str(ref["path"])) for ref in receipt["preview_artifacts"].values()
        ]
        _write_new_review_artifact(output_path, receipt, protected)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents preview-review-record: {exc}", file=sys.stderr)
        return 1
    print(f"Review receipt: {output_path}")
    return 0


def _command_documents_preview_review_wizard(args: argparse.Namespace) -> int:
    manifest_path, output_path = Path(args.manifest), Path(args.output)
    try:
        if not sys.stdin.isatty():
            raise ValueError("Review wizard requires an interactive terminal.")
        decisions_payload = run_entity_preview_review_wizard(manifest_json=manifest_path)
        if decisions_payload is None:
            return 0
        receipt = build_entity_preview_review_receipt_from_decisions(
            manifest_json=manifest_path, decisions_payload=decisions_payload,
        )
        protected = [manifest_path] + [Path(str(ref["path"])) for ref in receipt["preview_artifacts"].values()]
        _write_new_review_artifact(output_path, receipt, protected)
    except (OSError, ValueError, TypeError, KeyError, EOFError, KeyboardInterrupt) as exc:
        print(f"Review wizard interrotto o non valido: {exc}", file=sys.stderr)
        return 1
    print(f"Review receipt: {output_path}")
    return 0


def _command_documents_register_online_source(args: argparse.Namespace) -> int:
    try:
        common = {
            "database_path": Path(args.database),
            "sources_registry": Path(args.sources_registry) if args.sources_registry else None,
            "apply": args.apply,
            "timestamp": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        }
        if args.source_report:
            if not args.profile_id or not args.document_id:
                raise ValueError("--source-report requires --profile-id and --document-id.")
            if args.image and args.include_related_images:
                raise ValueError("--image and --include-related-images are mutually exclusive.")
            if any((args.source_id, args.title, args.url, args.access_date, args.expected_existing_title)):
                raise ValueError("Report-bound registration cannot mix manual source metadata.")
            if args.include_related_images:
                report = register_acquired_online_source_family(
                    **common, source_report=Path(args.source_report), profile_id=args.profile_id,
                    document_id=args.document_id,
                )
            else:
                report = register_acquired_online_source_document(
                    **common, source_report=Path(args.source_report), profile_id=args.profile_id,
                    document_id=args.document_id, image=args.image,
                )
        else:
            if args.profile_id or args.image or args.include_related_images:
                raise ValueError("--profile-id, --image and --include-related-images require --source-report.")
            if not all((args.source_id, args.document_id, args.title, args.url, args.access_date)):
                raise ValueError("Manual registration requires --source-id, --document-id, --title, --url and --access-date.")
            report = register_online_source_document(
                **common, source_id=args.source_id, document_id=args.document_id,
                title=args.title, url=args.url, access_date=args.access_date,
                expected_existing_title=args.expected_existing_title,
            )
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"Errore documents register-online-source: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_register_local_source(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.local_source_registration import register_local_source_document
    try:
        report = register_local_source_document(database_path=Path(args.database), file_path=Path(args.file),
            source_id=args.source_id, title=args.title, access_date=args.access_date,
            archival_reference=args.archival_reference, sources_registry=Path(args.sources_registry) if args.sources_registry else None,
            apply=args.apply, timestamp=datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"))
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"Errore documents register-local-source: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_enrich_source(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.source_document_enrichment import enrich_source_document_from_capture
    try:
        report = enrich_source_document_from_capture(
            database_path=Path(args.database), source_report=Path(args.source_report),
            profile_id=args.profile_id, document_id=args.document_id, apply=args.apply,
            expected_preview_sha256=args.expected_preview_sha256,
            sources_registry=Path(args.sources_registry) if args.sources_registry else None)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"Errore documents enrich-source: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_legacy_ocr_bridge(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.legacy_ocr_bridge import bridge_legacy_ocr
    try:
        report = bridge_legacy_ocr(
            original_root=Path(args.original_root), processed_root=Path(args.processed_root),
            pilot_manifest=Path(args.pilot_manifest) if args.pilot_manifest else None,
            database_path=Path(args.database), output_dir=Path(args.output_dir),
            source_id=args.source_id, archival_reference=args.archival_reference,
            access_date=args.access_date, apply=args.apply,
            sources_registry=Path(args.sources_registry) if args.sources_registry else None,
            expected_preview_sha256=args.expected_preview_sha256)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"Errore documents legacy-ocr-bridge: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_transcription_wizard(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.document_transcription_review import run_document_transcription_wizard

    try:
        result = run_document_transcription_wizard(
            source_report=Path(args.source_report), document_ids=args.document_id,
            output_dir=Path(args.output_dir), open_images=args.open_images,
        )
    except (OSError, ValueError, TypeError, KeyError, EOFError, KeyboardInterrupt) as exc:
        print(f"Errore documents transcription-wizard: {exc}", file=sys.stderr)
        return 1
    if result is None:
        print("Trascrizione annullata; nessuna scrittura o receipt.")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _command_documents_text_extract(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.text_extraction import extract_document_text

    metadata_paths = [Path(path) for path in args.metadata_json]
    output_dir = Path(args.output_dir)
    try:
        if output_dir.exists() and any(output_dir.iterdir()):
            raise ValueError("--output-dir deve essere nuova o vuota; nessun artifact esistente viene sovrascritto.")
        report = extract_document_text(
            metadata_dir=metadata_paths[0].parent,
            output_dir=output_dir,
            raw_root_dir=Path(args.raw_root),
            metadata_paths=metadata_paths,
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents text-extract: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "text_set": "ProcessedDocumentTextSet",
        "document_count": report["document_count"],
        "extracted_count": report["extracted_count"],
        "skipped_count": report["skipped_count"],
        "documents": report["documents"],
    }, ensure_ascii=False, indent=2))
    return 0


def _command_documents_pdf_pages(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.pdf_pages import export_pdf_pages

    try:
        report = export_pdf_pages(pdf_path=Path(args.pdf), output_dir=Path(args.output_dir),
                                  dpi=args.dpi, apply=args.apply)
    except (OSError, ValueError) as exc:
        print(f"Errore documents pdf-pages: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_mention_preview(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.document_chunking import chunk_document_texts
    from caduti_fonti_report.document_analysis.mention_extraction import extract_document_mentions
    from caduti_fonti_report.document_analysis.weak_document_segmentation import weak_segment_document_chunks

    text_paths = [Path(path) for path in args.text_json]
    output_dir = Path(args.output_dir)
    try:
        if output_dir.exists() and any(output_dir.iterdir()):
            raise ValueError("--output-dir deve essere nuova o vuota; nessun artifact esistente viene sovrascritto.")
        for text_path in text_paths:
            if not text_path.is_file():
                raise ValueError(f"ProcessedDocumentText non trovato: {text_path}")
            text_payload = json.loads(text_path.read_text(encoding="utf-8"))
            if not isinstance(text_payload, dict) or text_payload.get("@type") != "ProcessedDocumentText":
                raise ValueError(f"Tipo artifact non supportato: {text_path}")
        chunks_dir = output_dir / "chunks"
        segments_dir = output_dir / "segments"
        mentions_dir = output_dir / "mentions"
        chunks = chunk_document_texts(
            text_dir=text_paths[0].parent,
            output_dir=chunks_dir,
            output_json=output_dir / "chunks.json",
            output_md=output_dir / "chunks.md",
            text_paths=text_paths,
        )
        if chunks["skipped_count"]:
            raise ValueError(f"Chunking ha saltato {chunks['skipped_count']} file espliciti.")
        chunk_paths = [Path(document["chunk_file"]) for document in chunks["documents"]]
        segments = weak_segment_document_chunks(
            chunk_dir=chunks_dir,
            output_dir=segments_dir,
            output_json=output_dir / "segments.json",
            output_md=output_dir / "segments.md",
            chunk_paths=chunk_paths,
        )
        if segments["skipped_count"]:
            raise ValueError(f"Segmentazione ha saltato {segments['skipped_count']} file espliciti.")
        segment_paths = [Path(document["segments_file"]) for document in segments["documents"]]
        mentions = extract_document_mentions(
            segments_dir=segments_dir,
            output_dir=mentions_dir,
            output_json=output_dir / "mentions.json",
            output_md=output_dir / "mentions.md",
            segment_paths=segment_paths,
        )
        if mentions["skipped_count"]:
            raise ValueError(f"Estrazione menzioni ha saltato {mentions['skipped_count']} file espliciti.")
        artifact_paths = [
            output_dir / "chunks.json",
            output_dir / "segments.json",
            output_dir / "mentions.json",
        ]
        manifest = {
            "@type": "DocumentMentionPreviewManifest",
            "schema_version": "1.0",
            "review_status": "unreviewed",
            "input_texts": [
                {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                for path in text_paths
            ],
            "artifacts": [
                {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                for path in artifact_paths
            ],
            "document_count": mentions["document_count"],
            "chunk_count": chunks["chunk_count"],
            "segment_count": segments["segment_count"],
            "mention_count": mentions["mention_count"],
            "claim_extraction_allowed": False,
        }
        manifest_path = output_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents mention-preview: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "manifest": str(manifest_path),
        "document_count": manifest["document_count"],
        "chunk_count": manifest["chunk_count"],
        "segment_count": manifest["segment_count"],
        "mention_count": manifest["mention_count"],
        "review_status": manifest["review_status"],
        "claim_extraction_allowed": manifest["claim_extraction_allowed"],
    }, ensure_ascii=False, indent=2))
    return 0


def _command_documents_register(args: argparse.Namespace) -> int:
    try:
        options = {
            "root_dir": Path(args.root),
            "source_id": args.source_id,
            "archival_reference": args.archival_reference,
            "access_date": args.access_date,
            "title_template": args.title_template,
            "review_status": args.review_status,
        }
        report = register_manual_documents_batch(**options) if args.apply else preview_manual_documents_batch(**options)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Errore documents register: {exc}", file=sys.stderr)
        return 1

    summary = report["summary"]
    print("Me.Mo.Ria documents register")
    print(f"Root: {report['root_dir']}")
    print(f"Source ID: {report['source_id']}")
    print(f"Riferimento archivistico: {report['archival_reference']}")
    print(f"Modalita: {'apply esplicito' if args.apply else 'preview read-only'}")
    print(f"Immagini trovate: {summary['total']}")
    print(f"Da registrare: {summary['would_register']}")
    print(f"Registrate: {summary['registered']}")
    print(f"Sidecar esistenti saltati: {summary['skipped_existing_sidecar']}")
    if not args.apply:
        candidates = [item for item in report["documents"] if item.get("status") == "would_register"]
        if candidates:
            print("Candidati preview:")
            for candidate in candidates:
                print(f"- {candidate['file']} -> {candidate['sidecar_path']}")
        print("Per creare i sidecar mancanti, ripeti il comando con --apply.")
    return 0


def _command_documents_process(args: argparse.Namespace) -> int:
    if bool(args.corpus_index) != bool(args.corpus_root) or (args.corpus_index and not args.apply):
        print("Errore documents process: --corpus-index e --corpus-root richiedono insieme --apply.", file=sys.stderr)
        return 1
    def update_corpus():
        if not args.corpus_index:
            return
        from caduti_fonti_report.document_analysis.local_corpus import update
        print(json.dumps(update(Path(args.corpus_root), Path(args.corpus_index)), ensure_ascii=False))

    if args.workflow_manifest:
        from caduti_fonti_report.document_analysis.ocr_workflow import run_ocr_workflow

        try:
            report = run_ocr_workflow(manifest_path=Path(args.workflow_manifest), output_dir=Path(args.output_dir),
                                      apply=args.apply, resume=args.resume)
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            print(f"Errore documents process: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if args.apply:
            try:
                update_corpus()
            except (OSError, ValueError, sqlite3.Error) as exc:
                print(f"Errore aggiornamento indice: {exc}", file=sys.stderr)
                return 1
        return 1 if report["status"] in {"partial_unreviewed", "manual_review_cap_exceeded"} else 0
    if args.resume:
        print("Errore documents process: --resume richiede --workflow-manifest.", file=sys.stderr)
        return 1
    if args.retry_policy == "raw_pixels_only" and (args.preprocess_before_ocr or args.enable_region_ocr):
        print("Errore documents process: raw_pixels_only esclude preprocessing e OCR di regioni.", file=sys.stderr)
        return 1
    root_dir = Path(args.root)
    output_dir = Path(args.output_dir)
    try:
        if not root_dir.is_dir():
            raise FileNotFoundError(f"Root OCR batch non trovata: {root_dir}")
        if args.apply:
            report = run_document_ocr_batch(
                root_dir=root_dir, output_dir=output_dir, language=args.language,
                tesseract_path=args.tesseract_path, page_segmentation_mode=args.psm,
                engine_mode=args.oem, dpi=args.dpi, preprocess_before_ocr=args.preprocess_before_ocr,
                enable_region_ocr=args.enable_region_ocr, review_status=args.review_status,
                retry_policy=args.retry_policy,
                overwrite=args.overwrite, max_workers=args.max_workers, progress_callback=print,
                progress_every=args.progress_every,
            )
        else:
            documents = _collect_candidates(root=root_dir, output_dir=output_dir, overwrite=args.overwrite)
            for item in documents:
                if item["status"] == "pending":
                    item["status"] = "would_process"
            report = {"root_dir": str(root_dir), "output_dir": str(output_dir), "documents": documents}
    except (FileNotFoundError, ValueError) as exc:
        print(f"Errore documents process: {exc}", file=sys.stderr)
        return 1

    documents = report["documents"]
    counts = Counter(str(item.get("status", "")) for item in documents)
    print("Me.Mo.Ria documents process")
    print(f"Root: {report['root_dir']}")
    print(f"Output OCR: {report['output_dir']}")
    print(f"Modalita: {'apply esplicito' if args.apply else 'preview read-only'}")
    print(f"Immagini considerate: {len(documents)}")
    print(f"Da processare: {counts['would_process']}")
    print(f"Processate: {counts['processed']}")
    print(f"Gia' presenti: {counts['skipped_existing_text']}")
    print(f"Errori: {counts['error']}")
    if documents:
        print("Risultati per documento:")
        for item in documents:
            detail = item.get("reason") or item.get("error") or item.get("text_path", "")
            suffix = f" | {detail}" if detail else ""
            print(f"- {item.get('status', '')}: {item.get('file', '')}{suffix}")
    if not args.apply:
        print("Per eseguire OCR e scrivere gli output, ripeti il comando con --apply.")
    else:
        try:
            update_corpus()
        except (OSError, ValueError, sqlite3.Error) as exc:
            print(f"Errore aggiornamento indice: {exc}", file=sys.stderr)
            return 1
    return 0


def _command_documents_markdown(args: argparse.Namespace) -> int:
    try:
        report = export_ocr_pages_markdown(
            root_dir=Path(args.root), output_dir=Path(args.output_dir), apply=args.apply,
        )
    except FileNotFoundError as exc:
        print(f"Errore documents markdown: {exc}", file=sys.stderr)
        return 1

    documents = report["documents"]
    counts = Counter(str(item.get("status", "")) for item in documents)
    print("Me.Mo.Ria documents markdown")
    print(f"Root OCR: {report['root_dir']}")
    print(f"Output derivati (Markdown + DocumentStructure JSON): {report['output_dir']}")
    print(f"Modalita: {'apply esplicito' if args.apply else 'preview read-only'}")
    print(f"Pagine candidate: {len(documents)}")
    print(f"Da scrivere: {counts['would_write']}")
    print(f"Scritte: {counts['written']}")
    print(f"Output gia' presenti: {counts['skipped_existing_output']}")
    print(f"Layout vuoti: {counts['skipped_empty_layout']}")
    print(f"JSON/documenti non validi: {counts['skipped_invalid_json'] + counts['skipped_invalid_document']}")
    for item in documents:
        detail = item.get("reason") or item.get("output_path", "")
        suffix = f" | {detail}" if detail else ""
        print(f"- {item.get('status', '')}: {item.get('text_path', '')}{suffix}")
    if not args.apply:
        print("Per scrivere i Markdown per pagina, ripeti il comando con --apply.")
    return 0


def _command_documents_structure(args: argparse.Namespace) -> int:
    try:
        report = export_structured_pages_markdown(
            root_dir=Path(args.root), output_dir=Path(args.output_dir), profile=args.profile, apply=args.apply,
        )
    except FileNotFoundError as exc:
        print(f"Errore documents structure: {exc}", file=sys.stderr)
        return 1

    documents = report["documents"]
    counts = Counter(str(item.get("status", "")) for item in documents)
    print("Me.Mo.Ria documents structure")
    print(f"Root evidenze: {report['root_dir']}")
    print(f"Output Markdown: {report['output_dir']}")
    print(f"Profilo: {report['profile']}")
    print(f"Modalita: {'apply esplicito' if args.apply else 'preview read-only'}")
    print(f"Checkpoint batch: {report['checkpoint_id']} ({report['checkpoint_item_count']} evidenze)")
    checkpoint_manifest = report["checkpoint_manifest"]
    print(f"Manifest checkpoint: {checkpoint_manifest['status']} | {checkpoint_manifest['path']}")
    if checkpoint_manifest["status"] == "mismatch_existing_manifest":
        print(f"Mismatch manifest: {checkpoint_manifest.get('reason') or checkpoint_manifest.get('mismatches')}")
    print(f"Evidenze considerate: {len(documents)}")
    print(f"Da scrivere: {counts['would_write']}")
    print(f"Scritte: {counts['written']}")
    print(f"Gia' presenti: {counts['skipped_existing_output']}")
    print(f"Non valide: {counts['skipped_invalid_json'] + counts['skipped_invalid_evidence']}")
    print(f"Durata ms: {report['duration_ms']}")
    print(f"Throughput item/s: {report['throughput_items_per_second']}")
    for item in documents:
        if item.get("structure_output_path") and item.get("output_path"):
            print(f"- {item.get('status')}: {item.get('page_id')} | structure={item['structure_output_path']} | markdown={item['output_path']}")
    if not args.apply:
        print("Per scrivere DocumentStructure JSON e Markdown derivato, ripeti il comando con --apply.")
    return 1 if args.apply and checkpoint_manifest["status"] == "mismatch_existing_manifest" else 0


def _command_documents_tesseract_evidence_batch(args: argparse.Namespace) -> int:
    try:
        report = run_tesseract_evidence_batch(
            manifest_path=Path(args.manifest),
            output_dir=Path(args.output_dir) if args.output_dir else None,
            report_path=Path(args.report) if args.report else None, apply=args.apply,
        )
    except (OSError, ValueError) as exc:
        print(f"Errore documents tesseract-evidence-batch: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["summary"]["error"] else 0


def _command_documents_hunspell_lexicon(args: argparse.Namespace) -> int:
    try:
        terms = json.loads(Path(args.terms).read_text(encoding="utf-8"))
        if not isinstance(terms, list):
            raise ValueError("--terms richiede una lista JSON di forme da controllare.")
        report = export_hunspell_lexicon(
            catalog_path=Path(args.catalog), language=args.language, variant=args.variant,
            terms=terms, output_path=Path(args.output), apply=args.apply,
        )
    except (OSError, ValueError) as exc:
        print(f"Errore documents hunspell-lexicon: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_lexicon_review(args: argparse.Namespace) -> int:
    try:
        report = build_document_lexicon_review(
            structure_path=Path(args.structure), lexicon_path=Path(args.lexicon),
            glossary_path=Path(args.glossary) if args.glossary else None,
            output_path=Path(args.output), apply=args.apply,
            max_distance=args.max_distance, max_suggestions=args.max_suggestions,
        )
    except (OSError, ValueError) as exc:
        print(f"Errore documents lexicon-review: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_visual_review_audit(args: argparse.Namespace) -> int:
    try:
        report = audit_ocr_visual_review_ledger(
            ledger_path=Path(args.ledger), image_path=Path(args.image),
            evidence_path=Path(args.evidence), structure_path=Path(args.structure),
        )
    except (OSError, ValueError) as exc:
        print(f"Errore documents ocr-visual-review-audit: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["processability_status"] == "blocked" else 0


def _command_documents_ocr_visual_correction(args: argparse.Namespace) -> int:
    try:
        report = apply_ocr_visual_corrections(
            image_path=Path(args.image), evidence_path=Path(args.evidence),
            structure_path=Path(args.structure), markdown_path=Path(args.markdown),
            ledger_path=Path(args.ledger), correction_set_path=Path(args.correction_set),
            output_dir=Path(args.output_dir), apply=args.apply)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Errore documents ocr-visual-correct: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_layout_audit(args: argparse.Namespace) -> int:
    report = audit_ocr_page_layout(
        layout_path=Path(args.layout), evidence_path=Path(args.evidence),
        visual_audit_path=Path(args.visual_audit),
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["processability_status"] == "blocked" else 0


def _command_documents_ocr_alert_dispositions(args: argparse.Namespace) -> int:
    try:
        report = audit_ocr_alert_dispositions(
            structure_path=Path(args.structure), lexicon_review_path=Path(args.lexicon_review),
            visual_audit_path=Path(args.visual_audit), ledger_path=Path(args.ledger),
            dispositions_path=Path(args.dispositions),
        )
    except (OSError, ValueError) as exc:
        print(f"Errore documents ocr-alert-dispositions-audit: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["processability_status"] == "blocked" else 0


def _command_documents_ocr_review(args: argparse.Namespace) -> int:
    try:
        report = run_ocr_review(
            image_path=Path(args.image), evidence_path=Path(args.evidence),
            structure_path=Path(args.structure), markdown_path=Path(args.markdown),
            lexicon_review_path=Path(args.lexicon_review), layout_path=Path(args.layout),
            ledger_path=Path(args.ledger), dispositions_path=Path(args.dispositions),
            comparison_path=Path(args.comparison), tesseract_evidence_path=Path(args.tesseract_evidence),
        )
    except (OSError, ValueError, TypeError) as exc:
        print(f"Errore documents ocr-review: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "blocked" else 0


def _command_documents_ocr_review_scaffold(args: argparse.Namespace) -> int:
    try:
        report = scaffold_ocr_review(
            image_path=Path(args.image), evidence_path=Path(args.evidence),
            comparison_path=Path(args.comparison), tesseract_evidence_path=Path(args.tesseract_evidence),
            structure_path=Path(args.structure), markdown_path=Path(args.markdown),
            lexicon_path=Path(args.lexicon), glossary_path=Path(args.glossary) if args.glossary else None,
            output_dir=Path(args.output_dir), apply=args.apply, tile_size=args.tile_size,
            visual_ledger_path=Path(args.visual_ledger) if args.visual_ledger else None,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-review-scaffold: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_candidate_assessment(args: argparse.Namespace) -> int:
    try:
        report = build_ocr_candidate_assessment(
            structure_path=Path(args.structure), markdown_path=Path(args.markdown),
            evidence_path=Path(args.evidence), lexicon_review_path=Path(args.lexicon_review),
            output_path=Path(args.output), apply=args.apply,
        )
    except (OSError, ValueError) as exc:
        print(f"Errore documents candidate-assessment: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["processability_status"] == "blocked" else 0


def _command_documents_ocr_risk_score(args: argparse.Namespace) -> int:
    try:
        report = build_ocr_risk_score(
            bundle_path=Path(args.bundle), output_path=Path(args.output), apply=args.apply,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-risk-score: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["score_status"] == "not_scorable" else 0


def _command_documents_ocr_risk_features(args: argparse.Namespace) -> int:
    try:
        report = build_ocr_risk_features(
            **{name + "_path": Path(getattr(args, name)) for name in (
                "assessment", "structure", "markdown", "evidence", "lexicon_review",
                "comparison", "left", "right", "image", "output")}, apply=args.apply,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-risk-features: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["processability_status"] == "blocked" else 0


def _command_documents_ocr_material_error_draft(args: argparse.Namespace) -> int:
    try:
        report = build_ocr_material_error_draft(
            reference_path=Path(args.reference), evidence_path=Path(args.evidence),
            structure_path=Path(args.structure), image_path=Path(args.image),
            output_path=Path(args.output), apply=args.apply,
        )
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        print(f"Errore documents ocr-material-error-draft: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_cohort_preregistration(args: argparse.Namespace) -> int:
    try:
        target = require_external_path(Path(args.output))
        inputs = [Path(args.manifest).resolve()]
        if args.freeze_receipt:
            inputs.append(Path(args.freeze_receipt).resolve())
        if target in inputs:
            raise ValueError("Il report deve essere separato dagli input.")
        report = validate_ocr_cohort_preregistration(
            manifest_path=Path(args.manifest),
            freeze_receipt_path=Path(args.freeze_receipt) if args.freeze_receipt else None,
        )
        if args.apply:
            encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            if target.exists():
                if target.read_bytes() != encoded.encode("utf-8"):
                    raise ValueError("Report esistente diverso; sovrascrittura vietata.")
                report["operation_status"] = "skipped_existing"
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(encoded)
                report["operation_status"] = "written"
        else:
            report["operation_status"] = "preview"
    except (OSError, ValueError) as exc:
        print(f"Errore documents ocr-cohort-preregistration: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_threshold_calibration(args: argparse.Namespace) -> int:
    try:
        report = calibrate_ocr_threshold(dataset_path=Path(args.dataset))
        encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        target = Path(args.output)
        if args.apply:
            if target.exists():
                if target.read_text(encoding="utf-8") != encoded:
                    raise ValueError(f"Output gia' esistente e diverso: {target}")
                report["operation_status"] = "skipped_existing"
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(encoded)
                report["operation_status"] = "written"
        else:
            report["operation_status"] = "preview"
    except (OSError, ValueError) as exc:
        print(f"Errore documents ocr-threshold-calibration: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_threshold_audit(args: argparse.Namespace) -> int:
    try:
        report = audit_ocr_auto_validation_threshold(
            dataset_path=Path(args.dataset),
            cohort_manifest_path=Path(args.cohort_manifest),
        )
        if args.apply:
            encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            target = Path(args.output)
            if target.exists():
                if target.read_text(encoding="utf-8") != encoded:
                    raise ValueError(f"Output gia' esistente e diverso: {target}")
                report["operation_status"] = "skipped_existing"
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(encoded)
                report["operation_status"] = "written"
        else:
            report["operation_status"] = "preview"
            report["output_path"] = args.output
    except (OSError, ValueError) as exc:
        print(f"Errore documents ocr-threshold-audit: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["pilot_activation_eligible"] else 2


def _command_documents_ocr_evidence_compare(args: argparse.Namespace) -> int:
    try:
        left_path, right_path = Path(args.left), Path(args.right)
        left_raw, right_raw = left_path.read_bytes(), right_path.read_bytes()
        left, right = json.loads(left_raw.decode("utf-8")), json.loads(right_raw.decode("utf-8"))
        if not isinstance(left, dict) or not isinstance(right, dict):
            raise ValueError("Entrambe le evidence devono essere oggetti JSON.")
        report = compare_ocr_page_evidence(left=left, right=right)
        report["inputs"] = {
            "left": {"path": str(left_path), "sha256": hashlib.sha256(left_raw).hexdigest()},
            "right": {"path": str(right_path), "sha256": hashlib.sha256(right_raw).hexdigest()},
        }
        report["machine_pass"] = False
        report["auto_validation_enabled"] = False
        report["semantic_accuracy_status"] = "not_attested"
        report["review_status"] = "unreviewed"
        report["promotion_status"] = "unreviewed"
        target = Path(args.output)
        if args.apply:
            report["operation_status"] = "written"
            report["output_path"] = str(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(encoded)
        else:
            report["operation_status"] = "preview"
            report["output_path"] = str(target)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"Errore documents ocr-evidence-compare: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_threshold_provisional_calibrate(args: argparse.Namespace) -> int:
    try:
        report = calibrate_provisional_ocr_threshold(
            dataset_path=Path(args.dataset), sample_manifest_path=Path(args.sample_manifest))
        target = Path(args.output)
        if args.apply:
            encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(encoded)
            report["operation_status"] = "written"
        else:
            report["operation_status"] = "preview"
            report["output_path"] = str(target.resolve())
    except (OSError, ValueError) as exc:
        print(f"Errore documents ocr-threshold-provisional-calibrate: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_threshold_provisional_dataset(args: argparse.Namespace) -> int:
    try:
        confirmations, sample = Path(args.confirmations).resolve(), Path(args.sample_manifest).resolve()
        target = Path(args.output).resolve()
        if target in {confirmations, sample}:
            raise ValueError("Output dataset deve essere distinto da modulo e sample manifest.")
        report = build_provisional_threshold_dataset(
            confirmations_path=confirmations, sample_manifest_path=sample)
        encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.apply:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                if target.read_text(encoding="utf-8") != encoded:
                    raise FileExistsError(f"Output dataset gia' esistente e diverso: {target}")
                report["operation_status"] = "skipped_existing"
            else:
                with target.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(encoded)
                report["operation_status"] = "written"
        else:
            report["operation_status"] = "preview"
        report["output_path"] = str(target)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-threshold-provisional-dataset: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_threshold_provisional_evaluate(args: argparse.Namespace) -> int:
    try:
        report = evaluate_provisional_ocr_threshold(
            threshold_path=Path(args.threshold), score_path=Path(args.score),
            output_path=Path(args.output), apply=args.apply)
    except (OSError, ValueError) as exc:
        print(f"Errore documents ocr-threshold-provisional-evaluate: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_vlm_crop_evaluate(args: argparse.Namespace) -> int:
    try:
        target = Path(args.output)
        if args.apply and target.exists():
            raise FileExistsError(f"Output gia' esistente: {target}")
        report = evaluate_ocr_vlm_crop_cohort(
            manifest_path=Path(args.manifest), model=args.model,
            endpoint=args.endpoint, timeout_seconds=args.timeout,
        )
        report["operation_status"] = "written" if args.apply else "preview"
        report["output_path"] = str(target)
        if args.apply:
            encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(encoded)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents vlm-crop-evaluate: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_transform_batch(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.ocr_transform_batch import run_ocr_transform_batch

    try:
        identity = local_paddle_checkpoint_identity(
            text_detection_model_dir=Path(args.text_detection_model_dir),
            text_recognition_model_dir=Path(args.text_recognition_model_dir),
        )
        result = run_ocr_transform_batch(
            manifest_path=Path(args.manifest), output_dir=Path(args.output_dir), language=args.language,
            model={"ocr_version": "PP-OCRv5", "text_detection_model_name": args.text_detection_model_name,
                   "text_recognition_model_name": args.text_recognition_model_name},
            runner_factory=lambda: create_local_paddle_ocr_v5_runner(
                language=args.language, text_detection_model_dir=Path(args.text_detection_model_dir),
                text_detection_model_name=args.text_detection_model_name,
                text_recognition_model_dir=Path(args.text_recognition_model_dir),
                text_recognition_model_name=args.text_recognition_model_name, device=args.device,
                enable_mkldnn=args.enable_mkldnn, text_det_limit_side_len=args.text_det_limit_side_len,
                text_det_limit_type=args.text_det_limit_type),
            runtime_identity=identity, tile_width=args.tile_width, tile_height=args.tile_height,
            tile_overlap=args.tile_overlap, device=args.device, retry_limit=args.retry_limit,
            enable_mkldnn=args.enable_mkldnn, text_det_limit_side_len=args.text_det_limit_side_len,
            text_det_limit_type=args.text_det_limit_type, resume=args.resume, apply=args.apply,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Errore documents ocr-transform-batch: {exc}", file=sys.stderr)
        return 1
    if not args.apply:
        report = result
    else:
        report = {"status": result["manifest"]["status"] + "_unreviewed",
                  "manifest_path": result["manifest_path"], "report_path": result["report_path"],
                  "metrics": result["manifest"]["metrics"], "checkpoint_reused": result["reused"],
                  "review_status": "unreviewed", "semantic_accuracy_status": "not_attested",
                  "machine_pass": False, "auto_validation_enabled": False}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if args.apply and result["manifest"]["status"] == "partial" else 0


def _command_documents_ocr_transform_pilot(args: argparse.Namespace) -> int:
    sources = [Path(item).resolve() for item in args.input]
    destination = Path(args.output_dir).resolve()
    try:
        if len(sources) != 2 or len(set(sources)) != 2:
            raise ValueError("Il pilot T36 richiede esattamente due TIFF distinti con --input.")
        for source in sources:
            if not source.is_file() or source.suffix.lower() not in {".tif", ".tiff"}:
                raise ValueError(f"Input T36 non e' un TIFF esistente: {source}")
        if not Path(args.text_detection_model_dir).is_dir() or not Path(args.text_recognition_model_dir).is_dir():
            raise FileNotFoundError("Le directory locali detection e recognition dichiarate devono esistere.")
        if "PP-OCRv5" not in args.text_detection_model_name or "PP-OCRv5" not in args.text_recognition_model_name:
            raise ValueError("I nomi dei modelli dichiarati devono identificare PP-OCRv5.")
        repository_root = Path(__file__).resolve().parents[3]
        try:
            destination.relative_to(repository_root)
        except ValueError:
            pass
        else:
            raise ValueError(f"La directory output deve restare esterna al repository: {repository_root}")
        if destination.exists() and not args.resume:
            raise FileExistsError(f"La directory output T36 deve essere nuova: {destination}")
        runtime_identity = None
        if args.apply or args.resume:
            runtime_identity = local_paddle_checkpoint_identity(
                text_detection_model_dir=Path(args.text_detection_model_dir),
                text_recognition_model_dir=Path(args.text_recognition_model_dir),
            )
        resume_result = None
        if args.resume:
            resume_result = run_ocr_transform_pilot(
                input_tiffs=sources, output_dir=destination, language=args.language,
                model={"ocr_version": "PP-OCRv5", "text_detection_model_name": args.text_detection_model_name,
                       "text_recognition_model_name": args.text_recognition_model_name},
                prediction_runner=None, tile_width=args.tile_width, tile_height=args.tile_height,
                tile_overlap=args.tile_overlap, device=args.device, runtime_identity=runtime_identity,
                enable_mkldnn=args.enable_mkldnn, text_det_limit_side_len=args.text_det_limit_side_len,
                text_det_limit_type=args.text_det_limit_type, resume=True, retry_limit=args.retry_limit,
            )
        if not args.apply:
            print(json.dumps({
                "@type": "OcrTransformPilotCliPreview",
                "status": "preview",
                "inputs": [str(item) for item in sources],
                "output_dir": str(destination),
                "language": args.language,
                "model": {
                    "ocr_version": "PP-OCRv5",
                    "text_detection_model_name": args.text_detection_model_name,
                    "text_recognition_model_name": args.text_recognition_model_name,
                },
                "inference_performed": False,
                "writes_performed": False,
                "resume_requested": args.resume,
                "retry_limit": args.retry_limit,
                "checkpoint_validated": resume_result is not None,
                "next_step": "Ripetere con --apply per eseguire il pilot e scrivere il pacchetto T36.",
            }, ensure_ascii=False, indent=2))
            return 0
        runner = None if args.resume else create_local_paddle_ocr_v5_runner(
            language=args.language,
            text_detection_model_dir=Path(args.text_detection_model_dir),
            text_detection_model_name=args.text_detection_model_name,
            text_recognition_model_dir=Path(args.text_recognition_model_dir),
            text_recognition_model_name=args.text_recognition_model_name,
            device=args.device,
            enable_mkldnn=args.enable_mkldnn,
            text_det_limit_side_len=args.text_det_limit_side_len,
            text_det_limit_type=args.text_det_limit_type,
        )
        result = resume_result if args.resume else run_ocr_transform_pilot(
            input_tiffs=sources,
            output_dir=destination,
            language=args.language,
            model={
                "ocr_version": "PP-OCRv5",
                "text_detection_model_name": args.text_detection_model_name,
                "text_recognition_model_name": args.text_recognition_model_name,
            },
            prediction_runner=runner,
            tile_width=args.tile_width,
            tile_height=args.tile_height,
            tile_overlap=args.tile_overlap,
            retry_limit=args.retry_limit,
            device=args.device,
            runtime_identity=runtime_identity,
            enable_mkldnn=args.enable_mkldnn,
            text_det_limit_side_len=args.text_det_limit_side_len,
            text_det_limit_type=args.text_det_limit_type,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Errore documents ocr-transform-pilot: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "@type": "OcrTransformPilotCliResult",
        "status": "partial_unreviewed" if result.get("manifest", {}).get("status") == "partial" else "completed_unreviewed",
        "checkpoint_reused": result.get("reused", False),
        "metrics": result.get("manifest", {}).get("metrics"),
        "input_count": len(sources),
        "output_dir": str(destination),
        "manifest_path": result["manifest_path"],
        "report_path": result["report_path"],
        "review_status": "unreviewed",
        "semantic_accuracy_status": "not_attested",
        "machine_pass": False,
        "auto_validation_enabled": False,
        "next_step": "Esaminare il pacchetto T36; questa slice non esegue ancora T37, lessico o review page-level.",
    }, ensure_ascii=False, indent=2))
    return 1 if result.get("manifest", {}).get("status") == "partial" else 0


def _command_documents_ocr_review_batch(args: argparse.Namespace) -> int:
    try:
        report = run_ocr_review_batch(manifest_path=Path(args.manifest),
                                      output_path=Path(args.output), apply=args.apply)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-review-batch: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "blocked" else 0


def _command_documents_ocr_review_finalize(args: argparse.Namespace) -> int:
    try:
        report = finalize_ocr_review_package(
            manifest_path=Path(args.manifest), final_manifest_path=Path(args.final_manifest),
            output_path=Path(args.output), apply=args.apply)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-review-finalize: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["review_batch"]["status"] == "blocked" else 0


def _command_documents_ocr_tesseract_page_batch(args: argparse.Namespace) -> int:
    from caduti_fonti_report.document_analysis.ocr_tesseract_page_batch import run_tesseract_page_batch
    try:
        report = run_tesseract_page_batch(
            manifest_path=Path(args.manifest), output_dir=Path(args.output_dir),
            report_path=Path(args.report), apply=args.apply,
            tesseract_path=args.tesseract_path, language=args.language,
            page_segmentation_mode=args.psm, engine_mode=args.oem, dpi=args.dpi,
            preprocess_before_ocr=args.preprocess_before_ocr, enable_region_ocr=args.enable_region_ocr,
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-tesseract-page-batch: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["summary"]["error"] else 0


def _command_documents_ocr_tesseract_from_t36(args: argparse.Namespace) -> int:
    try:
        texts: dict[str, Path] = {}
        for item in args.processed_text:
            page_id, separator, path = item.partition("=")
            if not separator or not page_id.strip() or not path.strip() or page_id.strip() in texts:
                raise ValueError("--processed-text richiede page_id=path senza duplicati o voci vuote.")
            texts[page_id.strip()] = Path(path.strip())
        source_document_ids: dict[str, str] = {}
        for item in args.source_document_id:
            page_id, separator, document_id = item.partition("=")
            if not separator or not page_id.strip() or not document_id.strip() or page_id.strip() in source_document_ids:
                raise ValueError("--source-document-id richiede page_id=id senza duplicati o voci vuote.")
            source_document_ids[page_id.strip()] = document_id.strip()
        report = export_tesseract_from_t36(manifest_path=Path(args.manifest), processed_text=texts,
                                          output_dir=Path(args.output_dir),
                                          source_document_ids=source_document_ids or None, apply=args.apply)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-tesseract-from-t36: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_review_package(args: argparse.Namespace) -> int:
    def mapping(values: list[str], label: str) -> dict[str, str]:
        result: dict[str, str] = {}
        for item in values:
            key, separator, value = item.partition("=")
            if not separator or not key.strip() or not value.strip() or key.strip() in result:
                raise ValueError(f"--{label} richiede page_id=valore senza duplicati o voci vuote.")
            result[key.strip()] = value.strip()
        return result
    try:
        report = build_ocr_review_package(manifest_path=Path(args.manifest), variant_id=args.variant,
            page_profiles=mapping(args.page_profile, "page-profile"),
            tesseract_evidence=mapping(args.tesseract_evidence, "tesseract-evidence"),
            lexicons=mapping(args.lexicon, "lexicon"),
            glossaries=mapping(args.glossary, "glossary") if args.glossary else None,
            output_dir=Path(args.output_dir), apply=args.apply)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-review-package: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_ocr_transform_structure(args: argparse.Namespace) -> int:
    try:
        page_profiles: dict[str, str] = {}
        for item in args.page_profile:
            if "=" not in item:
                raise ValueError("--page-profile richiede la forma page_id=profile.")
            page_id, profile = item.split("=", 1)
            if not page_id.strip() or not profile.strip() or page_id.strip() in page_profiles:
                raise ValueError("--page-profile contiene una voce vuota o un page_id duplicato.")
            page_profiles[page_id.strip()] = profile.strip()
        report = export_ocr_transform_structure(
            manifest_path=Path(args.manifest), variant_id=args.variant,
            page_profiles=page_profiles, output_dir=Path(args.output_dir), apply=args.apply,
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        print(f"Errore documents ocr-transform-structure: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _command_documents_glossary_preview(args: argparse.Namespace) -> int:
    try:
        report = build_glossary_preview(
            structure_path=Path(args.structure),
            glossary_path=Path(args.glossary),
            output_path=Path(args.output),
            apply=args.apply,
        )
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"Errore documents glossary-preview: {exc}", file=sys.stderr)
        return 1

    print("Me.Mo.Ria documents glossary-preview")
    print(f"Struttura: {report['source_structure']}")
    print(f"Glossario: {report['glossary_resource']}")
    print(f"Versione: {report['glossary_version']}")
    print(f"Digest: {report['glossary_digest']}")
    print(f"Modalita': {'apply esplicito' if args.apply else 'preview read-only'}")
    print(f"Menzioni candidate: {report['mention_count']}")
    print(f"Stato output: {report['operation_status']} | {report['output_path']}")
    if not args.apply:
        print("Per scrivere il nuovo preview JSON-LD, ripeti il comando con --apply.")
    return 0


def _command_documents_glossary_diff(args: argparse.Namespace) -> int:
    try:
        report = build_glossary_diff(
            previous_path=Path(args.previous), current_path=Path(args.current),
            output_path=Path(args.output) if args.output else None, apply=args.apply,
        )
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"Errore documents glossary-diff: {exc}", file=sys.stderr)
        return 1

    print("Me.Mo.Ria documents glossary-diff")
    print(f"Precedente: {report['previous_preview']}")
    print(f"Corrente: {report['current_preview']}")
    print(f"Versioni: {report['previous_glossary_version']} -> {report['current_glossary_version']}")
    print(f"Conteggi: {json.dumps(report['counts'], ensure_ascii=False, sort_keys=True)}")
    print(f"Stato output: {report['operation_status']} | {report.get('output_path', 'stdout')}")
    return 0


def _resolve_existing_data_root_for_command(args: argparse.Namespace) -> DataRootResolution | None:
    try:
        resolution = resolve_data_root(explicit_data_root=args.data_root)
    except DataRootResolutionError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return None
    if not resolution.path.is_dir():
        print(f"Data root: {resolution.path}")
        print(f"Source: {resolution.source}")
        print(f"ERROR Data root non trovato: {resolution.path}", file=sys.stderr)
        return None
    return resolution


def _print_review_discovery(resolution: DataRootResolution, *, limit: int) -> None:
    candidates = inspect_review_run_candidates(resolution.path)
    print("Me.Mo.Ria review discovery")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    if not candidates:
        print("Nessuna run review trovata in risultati/runs.")
        return
    recommended = candidates[0]
    print("Run consigliata:")
    print(f"[1] {recommended.run_id}")
    print(f"    Score: {recommended.score}")
    print(f"    Motivo: {recommended.reason}")
    print(f"    Review queue: {recommended.review_queue_count}")
    print(f"    Decisioni: {recommended.decision_count}")
    print(f"    Decisioni storiche sostanziali: {recommended.historical_decision_count}")
    print(f"    Profili ledger: {recommended.profile_count}")
    print(f"    Path: {recommended.run_dir}")
    print("")
    print("Candidate:")
    for index, candidate in enumerate(candidates[:limit], start=1):
        print(
            f"[{index}] {candidate.run_id} | score={candidate.score} | "
            f"queue={candidate.review_queue_count} | decisioni={candidate.decision_count} | motivo={candidate.reason}"
        )
    print("")
    print("Prossimi comandi:")
    print(f'  memoria review status --data-root "{resolution.path}"')
    print(f'  .\\scripts\\memoria.ps1 review start --auto -WorkspaceRoot "{resolution.path}"')


def _print_consolidate_discovery(resolution: DataRootResolution, *, limit: int) -> None:
    candidates = inspect_consolidate_run_candidates(resolution.path)
    print("Me.Mo.Ria consolidate discovery")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    if not candidates:
        print("Nessuna run consolidabile trovata in risultati/runs.")
        return
    recommended = candidates[0]
    print("Run consigliata:")
    print(f"[1] {recommended.run_id}")
    print(f"    Score: {recommended.score}")
    print(f"    Motivo: {recommended.reason}")
    print(f"    Ledger disponibile: {recommended.ledger_available}")
    print(f"    Profili ledger: {recommended.profile_count}")
    print(f"    Decisioni: {recommended.decision_count}")
    print(f"    Path: {recommended.run_dir}")
    print("")
    print("Candidate:")
    for index, candidate in enumerate(candidates[:limit], start=1):
        print(
            f"[{index}] {candidate.run_id} | score={candidate.score} | "
            f"ledger={candidate.ledger_available} | profili={candidate.profile_count} | "
            f"decisioni={candidate.decision_count} | motivo={candidate.reason}"
        )
    print("")
    print("Prossimi comandi:")
    print(f'  memoria consolidate status --data-root "{resolution.path}"')
    print(f'  .\\scripts\\memoria.ps1 consolidate start --auto -WorkspaceRoot "{resolution.path}"')
    print("")
    print("Nota: discovery read-only; non crea sessioni e non rigenera ledger.")


def _print_sources_online_discovery(
    resolution: DataRootResolution,
    *,
    limit: int,
    subject_kind: str,
    subject_id: str,
    subject_label: str,
    profile_id: str,
) -> None:
    discovery = inspect_sources_online(resolution.path, limit=limit)
    print("Me.Mo.Ria sources online discovery")
    print(f"Workspace: {resolution.path}")
    print("Modalita: preview-only/read-only")
    print("")
    print(f"Registry fonti: {discovery.registry_path if discovery.registry_exists else 'non trovato'}")
    print(f"  Presente: {discovery.registry_exists}")
    print(f"  Fonti abilitate: {discovery.enabled_source_count}")
    print(f"  Definizioni fonte: {discovery.source_definition_count}")
    print(
        "Indice profili pilota: "
        f"{discovery.profiles_index_path if discovery.profiles_index_exists else 'non trovato'}"
    )
    print(f"  Presente: {discovery.profiles_index_exists}")
    print(f"  Profili candidati: {discovery.profile_count}")
    if discovery.candidate_source_ids:
        print("")
        print("Fonti candidate:")
        for source_id in discovery.candidate_source_ids:
            print(f"- {source_id}")

    subject = _sources_subject_context(
        subject_kind=subject_kind,
        subject_id=subject_id,
        subject_label=subject_label,
        profile_id=profile_id,
    )
    if subject is not None:
        intake_path = resolution.path / "documenti_da_processare" / "sources_online" / subject["kind"] / subject["safe_id"]
        print("")
        print("Soggetto storico richiesto:")
        print(f"  Tipo: {subject['kind']}")
        print(f"  ID: {subject['id']}")
        print(f"  Etichetta: {subject['label']}")
        print(f"  Intake proposto: {intake_path}")
        print(f"  Query seed candidata: {subject['label']}")
        print("  Stato: fonte/evidenza candidata, non dato canonico")
    print("")
    print("Prossimo comando:")
    print(f'  .\\scripts\\memoria.ps1 sources online start --auto -WorkspaceRoot "{resolution.path}"')
    print("Nota: discovery read-only; non crea sessioni, non avvia rete, non scarica dati e non modifica profili JSON-LD.")


def _print_sources_offline_discovery(resolution: DataRootResolution, *, limit: int) -> None:
    intake = inspect_inventory_section(resolution.path, "documenti_da_processare")
    processed = inspect_inventory_section(resolution.path, "documenti_processati")
    _print_sources_offline_discovery_formatter(resolution, intake, processed, limit=limit)


def _load_json_object(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _load_yaml_object(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8-sig")) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None
    return payload if isinstance(payload, dict) else None


def _descriptor_run_dir(data_root: Path, payload: dict[str, object] | None) -> Path | None:
    if payload is None:
        return None
    run_dir_text = str(payload.get("run_dir", "")).strip()
    if run_dir_text:
        return Path(run_dir_text)
    run_id = str(payload.get("run_id", "")).strip()
    if run_id:
        return data_root / "risultati" / "runs" / run_id
    return None


def _descriptor_artifacts(payload: dict[str, object] | None) -> tuple[tuple[str, str, bool], ...]:
    if payload is None:
        return ()
    artifacts = payload.get("artifacts")
    if not isinstance(artifacts, dict):
        return ()
    result: list[tuple[str, str, bool]] = []
    for name in sorted(str(key) for key in artifacts):
        path_text = str(artifacts.get(name, "")).strip()
        result.append((name, path_text, Path(path_text).is_file() if path_text else False))
    return tuple(result)


def _descriptor_safety_flags(payload: dict[str, object] | None) -> tuple[tuple[str, bool], ...]:
    if payload is None:
        return ()
    safety = payload.get("safety")
    if not isinstance(safety, dict):
        return ()
    result: list[tuple[str, bool]] = []
    for name in sorted(str(key) for key in safety):
        value = safety.get(name)
        if isinstance(value, bool):
            result.append((name, value))
    return tuple(result)


def _bool_or_none(value: object) -> bool | None:
    if isinstance(value, bool):
        return value
    return None


def _format_optional_bool(value: bool | None) -> str:
    if value is None:
        return "missing"
    return str(value).lower()


def _profile_index_count(path: Path) -> int:
    payload = _load_json_object(path)
    if payload is None:
        return 0
    return _list_count(payload, ("profiles",))


def _sources_registry_path(data_root: Path) -> Path:
    engine_root = Path(__file__).resolve().parents[2]
    candidates = (
        engine_root.parent / "memoria-sources" / "registry" / "camalanca_fonti.yaml",
        data_root / DEFAULT_SOURCES_REGISTRY,
        engine_root / DEFAULT_SOURCES_REGISTRY,
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [text for item in value if (text := str(item).strip())]


def _source_ids(value: object) -> list[str]:
    if isinstance(value, dict):
        return [text for key in value if (text := str(key).strip())]
    if isinstance(value, list):
        ids: list[str] = []
        for item in value:
            if isinstance(item, dict):
                source_id = str(item.get("id") or item.get("source_id") or item.get("@id") or "").strip()
                if source_id:
                    ids.append(source_id)
            else:
                source_id = str(item).strip()
                if source_id:
                    ids.append(source_id)
        return ids
    return []


def _list_count(payload: dict[str, object] | None, names: tuple[str, ...]) -> int:
    if payload is None:
        return 0
    for name in names:
        value = payload.get(name)
        if isinstance(value, list):
            return len(value)
        if value is not None:
            return 1
    return 0


def _decision_items(payload: dict[str, object] | None) -> list[dict[str, object]]:
    if payload is None:
        return []
    for name in ("decisions", "provided_decisions"):
        items = _list_items(payload.get(name))
        if items:
            return items
    return []


def _list_items(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _is_substantive_decision(decision: dict[str, object]) -> bool:
    return (
        bool(str(decision.get("profile_id", "")).strip())
        and bool(str(decision.get("source_document_id", "")).strip())
        and str(decision.get("subject_kind", "")).strip() != "workflow"
        and bool(str(decision.get("selected_action", "")).strip())
        and str(decision.get("selected_action", "")).strip() != "pending"
        and str(decision.get("decision_status", "")).strip() in {"accepted", "reviewed", "approved"}
    )


def _active_review_session_path(data_root: Path) -> Path:
    return data_root / "database" / "memoria_review_session.active.json"


def _active_consolidate_session_path(data_root: Path) -> Path:
    return data_root / "database" / "memoria_consolidate_session.active.json"


def _active_consolidate_profile_count(data_root: Path) -> int | None:
    session = _load_json_object(_active_consolidate_session_path(data_root))
    if session is None:
        return None
    ledger_path_text = str(session.get("selected_ledger_json", "")).strip()
    if not ledger_path_text:
        return 0
    return _list_count(_load_json_object(Path(ledger_path_text)), ("profiles", "profile_records", "records"))


def _review_decisions_path_from_session(data_root: Path, session: dict[str, object]) -> Path | None:
    for field_name in ("review_decisions_json", "review_decisions_summary_json"):
        path_text = str(session.get(field_name, "")).strip()
        if path_text:
            return Path(path_text)
    review_session_json = str(session.get("review_session_json", "")).strip()
    if review_session_json:
        return Path(review_session_json).parent / "review_decisions_summary.json"
    selected_run_id = str(session.get("selected_run_id", "")).strip()
    if selected_run_id:
        return data_root / "risultati" / "runs" / selected_run_id / "historian_review" / "review_decisions_summary.json"
    return None


def _review_queue_path_from_session(data_root: Path, session: dict[str, object]) -> Path:
    explicit_path = str(session.get("review_queue_json", "")).strip()
    if explicit_path:
        return Path(explicit_path)
    review_session_json = str(session.get("review_session_json", "")).strip()
    if review_session_json:
        return Path(review_session_json).parent / "review_queue.json"
    selected_run_id = str(session.get("selected_run_id", "")).strip()
    return data_root / "risultati" / "runs" / selected_run_id / "historian_review" / "review_queue.json"


def _review_decisions_compiled_path_from_session(data_root: Path, session: dict[str, object]) -> Path:
    explicit_path = str(session.get("review_decisions_compiled_json", "")).strip()
    if explicit_path:
        return Path(explicit_path)
    review_session_json = str(session.get("review_session_json", "")).strip()
    if review_session_json:
        return Path(review_session_json).parent / "review_decisions.compilato.json"
    selected_run_id = str(session.get("selected_run_id", "")).strip()
    return data_root / "risultati" / "runs" / selected_run_id / "historian_review" / "review_decisions.compilato.json"


def _active_sources_online_session_path(data_root: Path) -> Path:
    return data_root / "database" / "memoria_sources_online_session.active.json"


def _sources_subject_context(
    *,
    subject_kind: str,
    subject_id: str,
    subject_label: str,
    profile_id: str,
) -> dict[str, str] | None:
    kind = subject_kind.strip()
    item_id = subject_id.strip()
    label = subject_label.strip()
    if profile_id.strip() and not kind and not item_id:
        kind = "person"
        item_id = profile_id.strip()
    if not kind and not item_id and not label:
        return None
    if not kind:
        kind = "subject"
    if not item_id:
        item_id = label or kind
    if not label:
        label = item_id
    safe_id = "".join(char if char.isalnum() or char in "._-" else "_" for char in item_id).strip("_")
    return {"kind": kind, "id": item_id, "label": label, "safe_id": safe_id or "subject"}


def _is_decided_work_item(item: dict[str, object]) -> bool:
    selected_action = str(item.get("selected_action", "")).strip()
    decision_status = str(item.get("decision_status", "")).strip()
    return bool(selected_action and selected_action != "pending") or bool(
        decision_status and decision_status not in {"pending", "unreviewed", "draft"}
    )


def _review_dashboard_paths(session: dict[str, object]) -> dict[str, Path] | None:
    review_session_json = str(session.get("review_session_json", "")).strip()
    if not review_session_json:
        return None
    review_dir = Path(review_session_json).parent
    if not str(review_dir):
        return None
    return {"json": review_dir / "review_dashboard.json", "markdown": review_dir / "review_dashboard.md"}


def _int_value(value: object, default: int = 0) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return default


def _status_value(value: object) -> str:
    text = str(value or "").strip()
    return text if text else "unknown"


def _sorted_counts(counter: Counter[str]) -> tuple[tuple[str, int], ...]:
    return tuple(sorted(counter.items(), key=lambda item: item[0]))


def _command_bibliography_preview(args: argparse.Namespace) -> int:
    try:
        result = preview_file(args.input)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Bibliographic preview: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


class CachedDispatchBlocked(BaseException):
    """Prevent a cached-only replay from reaching a transport."""


def _cached_dispatch_blocked(*args, **kwargs):
    raise CachedDispatchBlocked("Cached run is incomplete; live campaign mandate required")


def _command_campaign_recovery(args: argparse.Namespace) -> int:
    from .document_analysis.campaign_recovery import inspect_campaign, inspect_campaigns, recover_campaign
    try:
        if args.bibliography_command == "campaign-audit":
            if args.campaign_id:
                result = inspect_campaign(args.database, args.campaign_id)
            else:
                campaigns = inspect_campaigns(args.database)
                result = {"status": "INSPECTED" if campaigns and all(
                    item.get("status") == "INSPECTED" for item in campaigns
                ) else "NO-GO", "campaigns": campaigns, "execution_allowed": False}
        else:
            result = recover_campaign(args.database, args.campaign_id, args.run_root,
                                      backup_dir=args.backup_dir, apply=args.apply,
                                      confirm_quiescent=args.confirm_quiescent)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 2 if result.get("status") in {"BLOCKED", "NO-GO"} else 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        print(json.dumps({"status": "NO-GO", "error": str(exc), "execution_allowed": False}))
        return 2


def _command_bibliography_offline(args: argparse.Namespace) -> int:
    dispatch_started = False
    try:
        dossier_selection = None
        if args.bibliography_command in ("review-preflight", "acquire-pdf"):
            if args.asset_id is not None:
                from .document_analysis.bibliographic_dossier_catalog import select_dossier

                if args.dossier_catalog is None:
                    raise ValueError("--asset-id requires --dossier-catalog")
                dossier_selection = select_dossier(args.dossier_catalog, args.asset_id, args.archive_sha256)
                args.decision_receipt = Path(dossier_selection["archive_path"])
            elif args.dossier_catalog is not None or args.archive_sha256 is not None:
                raise ValueError("Dossier catalog selection requires --asset-id")
        if args.bibliography_command in ("dossier-list", "dossier-show"):
            payload = {}
        elif getattr(args, "decision_receipt", None) is not None:
            payload = {"decision_receipt_path": str(args.decision_receipt)}
        else:
            payload = json.loads(args.input.read_text(encoding="utf-8"))
        from .document_analysis.bibliographic_discovery import authorize_cli_dispatch
        cache_reports = {"bnf-search": "bnf-report.json", "google-books-search": "title-search-report.json",
                         "archive-title-search": "title-search-report.json", "campaign-run": "report.json",
                         "edition-campaign-run": "edition-report.json", "cross-catalog-run": "cross-catalog-report.json",
                         "archive-campaign-run": "archive-report.json", "z3950-search": "z3950-report.json"}
        cache_name = cache_reports.get(args.bibliography_command)
        cached = bool(cache_name and (args.run_dir / cache_name).is_file())
        offline_fetch = {"fetch": _cached_dispatch_blocked} if cached else {}
        if not cached and args.bibliography_command in {"bnf-search", "google-books-search", "archive-title-search", "campaign-run",
                "edition-campaign-run", "cross-catalog-run", "archive-campaign-run", "z3950-search", "asset-probe", "route"}:
            dispatch_started = authorize_cli_dispatch(args, args.bibliography_command, payload)
        restoration = None
        if getattr(args, "restore_dir", None) is not None:
            from .document_analysis.bibliographic_archive_restore import restore_decision_archive

            if args.decision_receipt is None:
                raise ValueError("--restore-dir requires --decision-receipt")
            restoration = restore_decision_archive(args.decision_receipt, args.restore_dir)
            args.decision_receipt = Path(restoration["archive_path"])
            payload = {"decision_receipt_path": str(args.decision_receipt)}
        if args.bibliography_command == "dossier-register":
            from .document_analysis.bibliographic_dossier_catalog import register_dossier

            result = register_dossier(Path(payload["decision_receipt_path"]), args.dossier_catalog)
        elif args.bibliography_command == "dossier-list":
            from .document_analysis.bibliographic_dossier_catalog import list_dossiers

            result = list_dossiers(args.dossier_catalog, args.asset_id)
        elif args.bibliography_command == "dossier-show":
            from .document_analysis.bibliographic_dossier_catalog import show_dossier

            result = show_dossier(args.dossier_catalog, args.asset_id, args.archive_sha256)
        elif args.bibliography_command == "bnf-search":
            report = run_bnf_search(payload, args.run_dir, **offline_fetch)
            result = {"report": str(args.run_dir / "bnf-report.json"), "status": report["status"],
                      "requests": report["requests"], "record_count": report["record_count"],
                      "records_read": report["records_read"], "claim_eligible": False}
        elif args.bibliography_command == "bnf-audit":
            result = audit_bnf_run(payload)
        elif args.bibliography_command == "acquire-text":
            result = acquire_text(payload, args.database, args.run_dir, apply=args.apply)
        elif args.bibliography_command == "acquire-pdf":
            if args.decision_receipt is not None:
                result = acquire_bibliographic_decision(args.decision_receipt, args.database, args.run_dir, apply=args.apply)
            else:
                result = acquire_pdf(payload, args.database, args.run_dir, apply=args.apply)
        elif args.bibliography_command == "acquire-epub":
            result = acquire_epub(payload, args.database, args.run_dir, apply=args.apply)
        elif args.bibliography_command == "acquisition-draft":
            result = acquisition_draft(payload)
        elif args.bibliography_command == "publication-audit":
            result = audit_publication(payload)
        elif args.bibliography_command == "publication-pages":
            result = read_publication_pages(payload, args.pages)
        elif args.bibliography_command == "publication-dossier":
            result = publication_dossier(payload, index_pages=args.index_pages, credits_page=args.credits_page)
        elif args.bibliography_command == "institutional-evidence":
            result = institutional_evidence(payload)
        elif args.bibliography_command == "publication-source-packet":
            result = publication_source_packet(payload)
        elif args.bibliography_command == "decision-archive-check":
            from .document_analysis.bibliographic_archive_restore import check_archive_package

            result = check_archive_package(Path(payload["decision_receipt_path"]))
        elif args.bibliography_command == "decision-archive-restore":
            from .document_analysis.bibliographic_archive_restore import restore_decision_archive

            result = restore_decision_archive(Path(payload["decision_receipt_path"]), args.run_dir)
        elif args.bibliography_command == "decision-archive":
            from .document_analysis.bibliographic_decision_archive import archive_decision

            result = archive_decision(Path(payload["decision_receipt_path"]), args.run_dir)
        elif args.bibliography_command == "decision-archive-audit":
            from .document_analysis.bibliographic_decision_archive import audit_decision_archive

            result = audit_decision_archive(Path(payload.get("decision_receipt_path") or payload["archive_path"]))
        elif args.bibliography_command == "dossier-prepare":
            from .document_analysis.bibliographic_dossier_storage import prepare_dossier

            result = prepare_dossier(payload, args.run_dir)
        elif args.bibliography_command == "dossier-audit":
            from .document_analysis.bibliographic_dossier_storage import audit_dossier

            result = audit_dossier(Path(payload["manifest_path"]))
        elif args.bibliography_command == "review-wizard":
            def ask_bibliographic(prompt):
                print(prompt, end="", file=sys.stderr, flush=True)
                return input()
            result = run_bibliographic_review_wizard(
                payload, args.output, input_fn=ask_bibliographic,
                output_fn=lambda message: print(message, file=sys.stderr))
        elif args.bibliography_command == "review-handoff":
            result = review_handoff(payload)
        elif args.bibliography_command == "review-preflight":
            result = review_preflight(payload)
        elif args.bibliography_command == "independent-catalog-audit":
            result = independent_catalog_audit(payload)
        elif args.bibliography_command == "independent-edition-record":
            result = inspect_independent_edition_record(payload)
        elif args.bibliography_command == "z3950-search":
            report = run_z3950_search(payload, args.run_dir, **offline_fetch)
            result = {"report": str(args.run_dir / "z3950-report.json"), "status": report["status"],
                      "requests": report["requests"], "record_count": report["record_count"],
                      "operation_upper_bound": report.get("operation_upper_bound"),
                      "records_read": report["records_read"], "claim_eligible": report["claim_eligible"]}
        elif args.bibliography_command == "z3950-inspect":
            packet = inspect_z3950_records(payload)
            result = {"inspection": str(Path(payload["run_dir"]) / "z3950-inspection.json"),
                      "record_count": packet["record_count"],
                      "records_inspected": packet["records_inspected"],
                      "claim_eligible": packet["claim_eligible"]}
        elif args.bibliography_command == "z3950-istoreco-compare":
            packet = compare_z3950_istoreco(payload)
            result = {"comparison": str(Path(payload["run_dir"]) / "z3950-istoreco-comparison.json"),
                      "record_count": packet["record_count"],
                      "records_compared": packet["records_compared"],
                      "records_unread": packet["records_unread"],
                      "title_candidate_count": packet["title_candidate_count"],
                      "comparison_status": packet["comparison_status"],
                      "claim_eligible": packet["claim_eligible"]}
        elif args.bibliography_command == "z3950-coverage":
            result = audit_z3950_coverage(payload)
        elif args.bibliography_command == "z3950-runs-compare":
            result = compare_z3950_runs(payload)
        elif args.bibliography_command == "pdf-coverage":
            result = pdf_coverage(payload)
        elif args.bibliography_command == "route":
            result = route_research(payload)
        elif args.bibliography_command == "pilot-evaluate":
            result = evaluate_pilot(payload)
        elif args.bibliography_command == "edition-campaign-run":
            report = run_edition_campaign(payload, args.run_dir, **offline_fetch)
            result = {"report": str(args.run_dir / "edition-report.json"),
                      "metrics": report["metrics"], "evaluation": report["evaluation"]}
        elif args.bibliography_command in ("google-books-search", "archive-title-search"):
            from caduti_fonti_report.document_analysis.bibliographic_title_search import run_title_search

            expected_source = "google_books" if args.bibliography_command == "google-books-search" else "internet_archive"
            if payload.get("source_id") != expected_source:
                raise ValueError("Source differs from the selected title search command")
            report = run_title_search(payload, args.run_dir, **offline_fetch)
            result = {"report": str(args.run_dir / "title-search-report.json"),
                      "status": report["status"],
                      "metrics": report["metrics"], "search_outcomes": report["search_outcomes"],
                      "metadata_outcomes": report["metadata_outcomes"]}
        elif args.bibliography_command == "cross-catalog-run":
            report = run_cross_catalog(payload, args.run_dir, **offline_fetch)
            result = {"report": str(args.run_dir / "cross-catalog-report.json"),
                      "metrics": report["metrics"], "evaluation": report["evaluation"]}
        elif args.bibliography_command == "archive-campaign-run":
            report = run_archive_campaign(payload, args.run_dir, **offline_fetch)
            result = {"report": str(args.run_dir / "archive-report.json"),
                      "metrics": report["metrics"], "evaluation": report["evaluation"]}
        elif args.bibliography_command == "edition-resolve":
            result = resolve_editions(payload["work"], lambda _url: payload["response"], limit=payload.get("limit", 10))
        elif args.bibliography_command == "edition-availability":
            result = assess_edition_asset(payload["edition"], probe=payload.get("probe"), rights=payload.get("rights"))
        elif args.bibliography_command == "retrieve-text":
            result = retrieve_text(args.input, args.database, args.query)
        elif args.bibliography_command == "retrieve-matches":
            result = retrieve_matches(args.input, args.database, args.query, limit=args.limit,
                                      whole_word=args.whole_word)
        elif args.bibliography_command == "search-corpus":
            result = search_corpus(payload, args.database, args.query, limit=args.limit,
                                   whole_word=args.whole_word)
        elif args.bibliography_command == "read-pdf-pages":
            result = read_pdf_pages(args.input, args.database, args.start_page, args.end_page)
        elif args.bibliography_command == "citation-packet":
            result = citation_packet(payload, args.database)
        elif args.bibliography_command == "campaign-run":
            report = run_campaign(payload, args.run_dir, **offline_fetch)
            result = {"report": str(args.run_dir / "report.json"), "metrics": report["metrics"],
                      "outcomes": [{"query": o["query"], "status": o["status"]} for o in report["outcomes"]]}
        elif args.bibliography_command == "asset-probe":
            if not payload.get("authorized"):
                raise ValueError("Asset probe requires explicit authorization")
            result = check_asset_url(payload["url"])
        elif args.bibliography_command == "adapter-preview":
            pages = payload["pages"]
            result = {"capabilities": open_library_capabilities(),
                      "search": open_library_search(payload["query"], lambda _q, page: pages[page - 1],
                                                    max_pages=min(len(pages), 3), page_size=payload.get("page_size", 25))}
        elif args.bibliography_command == "federate":
            providers = {source: (lambda _query, result=data: result) for source, data in payload["providers"].items()}
            result = federate(payload["queries"], providers, max_requests=payload["max_requests"])
        elif args.bibliography_command == "availability":
            preview = preview_file(args.input) if "records" in payload else payload["preview"]
            if args.catalog is None:
                result = {"preview": preview, "assets": [assess_asset(x) for x in payload.get("assets", [])]}
            else:
                result = catalog_snapshot(args.catalog, preview, payload.get("assets", []))
        elif args.bibliography_command == "rank":
            result = {"ranking": rank_editions(payload["preview"], payload["terms"]), "llm_tokens": 0}
        elif args.bibliography_command == "campaign":
            result = campaign_checkpoint(args.database, payload["campaign_id"], payload["config"],
                                         args.attempt_id, max_attempts=payload["max_attempts"], outcome=args.outcome)
        elif args.bibliography_command == "campaign-status":
            result = campaign_status(args.database, payload["campaign_id"])
        elif args.bibliography_command == "campaign-memory":
            from .document_analysis.bibliographic_discovery import campaign_memory
            result = campaign_memory(args.database, payload["campaign_id"])
        elif args.bibliography_command == "campaign-extend":
            from .document_analysis.bibliographic_discovery import extend_campaign
            result = extend_campaign(args.database, payload["campaign_id"], payload["attempt_id"],
                                     payload["runner"], payload["payload"], payload["track_id"])
        elif args.bibliography_command == "campaign-plan":
            result = campaign_plan(payload)
        elif args.bibliography_command == "campaign-request":
            result = reserve_campaign_request(args.database, payload["campaign_id"],
                                              payload["attempt_id"], payload["request_id"],
                                              max_requests=payload["max_requests"])
        else:
            result = catalog_query(args.catalog, payload["term"])
        if dispatch_started:
            from .document_analysis.bibliographic_discovery import finish_cli_dispatch
            dispatch_started = False
            finish_cli_dispatch(args, "failed" if result.get("status") in {"failed", "error", "incomplete"} else "completed")
    except CachedDispatchBlocked as exc:
        print(f"Bibliographic {args.bibliography_command}: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, IndexError, TypeError, sqlite3.Error) as exc:
        if dispatch_started:
            from .document_analysis.bibliographic_discovery import finish_cli_dispatch
            try:
                finish_cli_dispatch(args, "failed")
            except ValueError as finalization_error:
                print(str(finalization_error), file=sys.stderr)
        print(f"Bibliographic {args.bibliography_command}: {exc}", file=sys.stderr)
        return 2
    if dossier_selection is not None:
        result["dossier_selection"] = dossier_selection
    if restoration is not None:
        result["restoration"] = restoration
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.bibliography_command in ("z3950-search", "bnf-search") and result["status"] == "failed":
        return 2
    if args.bibliography_command in ("google-books-search", "archive-title-search") and result["status"] != "completed":
        return 2
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="memoria", description="Me.Mo.Ri.A diagnostic CLI.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    from caduti_fonti_report.memoria_cli_database_group import register_database_group
    register_database_group(subparsers)
    from caduti_fonti_report.memoria_cli_ops_group import register_ops_group
    register_ops_group(subparsers)
    from caduti_fonti_report.corpus_cli import register_corpus_group
    register_corpus_group(subparsers)
    from caduti_fonti_report.memoria_cli_research_group import register_research_group
    register_research_group(subparsers)

    bibliography = subparsers.add_parser("bibliography", help="Preview bibliografica da metadati offline.")
    bibliography_subparsers = bibliography.add_subparsers(dest="bibliography_command", required=True)
    bibliography_preview = bibliography_subparsers.add_parser("preview", help="Normalizza record bibliografici JSON senza rete o DB.")
    bibliography_preview.add_argument("--input", required=True, type=Path, help="Fixture JSON di record bibliografici.")
    bibliography_preview.set_defaults(handler=_command_bibliography_preview)
    for name in ("dossier-register", "dossier-list", "dossier-show", "decision-archive-check", "decision-archive-restore", "decision-archive", "decision-archive-audit", "dossier-prepare", "dossier-audit", "review-wizard", "bnf-search", "bnf-audit", "google-books-search", "archive-title-search", "adapter-preview", "federate", "availability", "rank", "campaign", "campaign-status", "campaign-plan", "campaign-request", "campaign-run", "edition-campaign-run", "cross-catalog-run", "archive-campaign-run", "z3950-search", "z3950-inspect", "z3950-istoreco-compare", "z3950-coverage", "z3950-runs-compare", "asset-probe", "catalog-query", "acquire-text", "acquire-pdf", "acquire-epub", "acquisition-draft", "publication-audit", "publication-pages", "publication-dossier", "institutional-evidence", "publication-source-packet", "review-handoff", "review-preflight", "independent-catalog-audit", "independent-edition-record", "pdf-coverage", "retrieve-text", "retrieve-matches", "search-corpus", "read-pdf-pages", "citation-packet", "route", "pilot-evaluate", "edition-resolve", "edition-availability"):
        help_text = {
            "dossier-register": "Registra un archivio verificato nell indice dei dossier.",
            "dossier-list": "Elenca i dossier registrati, filtrando per asset_id esatto.",
            "dossier-show": "Mostra il dossier verificato selezionato per asset_id esatto.",
            "decision-archive-check": "Verifica i byte di una copia trasportata senza leggere il percorso originario.",
            "decision-archive-restore": "Ripristina una copia trasportata in una nuova directory persistente.",
            "decision-archive": "Conserva una ricevuta esistente con gli input persistenti del dossier.",
            "decision-archive-audit": "Verifica archivio e binding della decisione originaria.",
            "dossier-prepare": "Conserva gli input del dossier in una nuova directory persistente.",
            "dossier-audit": "Verifica inventario, hash e binding di un dossier conservato.",
            "review-wizard": "Raccoglie una decisione umana sul dossier bibliografico e salva una ricevuta.",
            "google-books-search": "Cerca titoli autonomamente su Google Books con budget e ledger.",
            "archive-title-search": "Cerca titoli autonomamente su Internet Archive e ispeziona metadata limitati.",
            "bnf-search": "Recherche BnF SRU limitee a une requete et dix notices.",
            "bnf-audit": "Verifica offline ledger, XML e titoli BnF contro il packet editoriale.",
            "acquire-text": "Acquisisce un TXT locale approvato nel catalogo probatorio.",
            "acquire-pdf": "Acquisisce un PDF locale approvato con livello testuale.",
            "acquire-epub": "Acquisisce un EPUB locale approvato con testo XHTML nello spine.",
            "acquisition-draft": "Prepara una bozza non approvata da asset e snapshot selezionati.",
            "publication-audit": "Verifica bibliografica offline di un PDF Istoreco senza registrarlo.",
            "publication-pages": "Legge fino a cinque pagine del PDF Istoreco non registrato.",
            "publication-dossier": "Confronta indice, crediti e paginazione interna del PDF Istoreco.",
            "institutional-evidence": "Verifica una osservazione datata della pagina istituzionale e il suo ledger.",
            "publication-source-packet": "Confronta pagina Istoreco, PDF e dossier senza promozione probatoria.",
            "review-handoff": "Prepara questioni e richiesta di approval per un asset bibliografico preciso.",
            "review-preflight": "Verifica offline un'approval compilata senza acquisire l'asset.",
            "independent-catalog-audit": "Verifica ledger e candidati di una ricerca catalografica pubblica per il packet Istoreco.",
            "independent-edition-record": "Ispeziona una scheda d'edizione fornita dallo storico con digest esatto.",
            "z3950-search": "Esegue una query OPAC SBN Z39.50 e legge al massimo dieci record indicizzati.",
            "pdf-coverage": "Misura la copertura testuale di un PDF locale senza OCR.",
            "retrieve-text": "Recupera la prima occorrenza da un documento acquisito.",
            "retrieve-matches": "Recupera occorrenze multiple da un documento acquisito.",
            "search-corpus": "Cerca in receipt esplicite di documenti acquisiti.",
            "read-pdf-pages": "Legge fino a cinque pagine di un PDF acquisito e verificato.",
            "citation-packet": "Prepara passaggi selezionati verificati, senza claim automatici.",
            "edition-campaign-run": "Risolve un campione T100 con budget e ledger, senza acquisire asset.",
            "cross-catalog-run": "Consulta Google Books per edizioni T100 selezionate con ledger e budget.",
            "archive-campaign-run": "Cerca item Internet Archive e file lead senza scaricare opere.",
            "z3950-inspect": "Estrae offline campi editoriali dai record SUTRS Z39.50.",
            "z3950-istoreco-compare": "Confronta offline i titoli SBN ispezionati con il packet Istoreco.",
            "z3950-coverage": "Verifica indici e identificativi attraverso run SBN distinti.",
            "z3950-runs-compare": "Confronta col packet Istoreco schede verificate in run SBN distinti.",
        }.get(name, "Operazione bibliografica offline su fixture JSON.")
        command = bibliography_subparsers.add_parser(name, help=help_text)
        if name in ("dossier-list", "dossier-show"):
            command.add_argument("--asset-id", required=name == "dossier-show")
            if name == "dossier-show":
                command.add_argument("--archive-sha256")
        elif name in ("review-preflight", "acquire-pdf", "dossier-register", "decision-archive", "decision-archive-audit", "decision-archive-check", "decision-archive-restore"):
            selection = command.add_mutually_exclusive_group(required=True)
            selection.add_argument("--input", type=Path)
            selection.add_argument("--decision-receipt", type=Path)
            if name in ("review-preflight", "acquire-pdf"):
                selection.add_argument("--asset-id")
        else:
            command.add_argument("--input", required=True, type=Path)
        if name in ("dossier-register", "dossier-list", "dossier-show", "review-preflight", "acquire-pdf"):
            command.add_argument("--dossier-catalog", type=Path,
                                 required=name in ("dossier-register", "dossier-list", "dossier-show"))
        if name in ("review-preflight", "acquire-pdf"):
            command.add_argument("--archive-sha256")
            command.add_argument("--restore-dir", type=Path, help="Ripristina prima il pacchetto in una directory persistente.")
        if name == "review-wizard":
            command.add_argument("--output", required=True, type=Path)
        if name in ("acquire-text", "acquire-pdf", "acquire-epub"):
            command.add_argument("--database", required=True, type=Path)
            command.add_argument("--run-dir", required=True, type=Path)
            command.add_argument("--apply", action="store_true")
        if name in ("retrieve-text", "retrieve-matches", "search-corpus", "read-pdf-pages"):
            command.add_argument("--database", required=True, type=Path)
        if name == "citation-packet":
            command.add_argument("--database", required=True, type=Path)
        if name in ("retrieve-text", "retrieve-matches", "search-corpus"):
            command.add_argument("--query", required=True)
        if name in ("retrieve-matches", "search-corpus"):
            command.add_argument("--limit", type=int, default=20)
            command.add_argument("--whole-word", action="store_true")
        if name == "read-pdf-pages":
            command.add_argument("--start-page", required=True, type=int)
            command.add_argument("--end-page", required=True, type=int)
        if name == "publication-pages":
            command.add_argument("--pages", required=True, nargs="+", type=int)
        if name == "publication-dossier":
            command.add_argument("--index-pages", nargs="+", type=int, default=[3, 4, 5, 6])
            command.add_argument("--credits-page", type=int, default=2)
        if name in ("google-books-search", "archive-title-search", "decision-archive-restore", "decision-archive", "dossier-prepare", "bnf-search", "campaign-run", "edition-campaign-run", "cross-catalog-run", "archive-campaign-run", "z3950-search"):
            command.add_argument("--run-dir", required=True, type=Path)
        if name in ("availability", "catalog-query"):
            command.add_argument("--catalog", type=Path, help="Nuovo snapshot JSON separato dal DB probatorio.")
        if name in ("campaign", "campaign-status", "campaign-request"):
            command.add_argument("--database", required=True, type=Path, help="Ledger SQLite discovery separato.")
        if name in ("bnf-search", "google-books-search", "archive-title-search", "campaign-run", "edition-campaign-run",
                    "cross-catalog-run", "archive-campaign-run", "z3950-search", "asset-probe", "route"):
            from .document_analysis.bibliographic_discovery import add_campaign_arguments
            add_campaign_arguments(command)
        if name == "campaign":
            command.add_argument("--attempt-id", required=True)
            command.add_argument("--outcome", choices=("completed", "failed", "cancelled"))
        command.set_defaults(handler=_command_bibliography_offline)

    for name in ("campaign-audit", "campaign-recover"):
        command = bibliography_subparsers.add_parser(name, help="Verifica o recupera offline il ledger di campagna.")
        command.add_argument("--database", type=Path, required=True)
        command.add_argument("--campaign-id", required=name == "campaign-recover")
        if name == "campaign-recover":
            command.add_argument("--run-root", type=Path, required=True)
            command.add_argument("--backup-dir", type=Path)
            command.add_argument("--apply", action="store_true")
            command.add_argument("--confirm-quiescent", action="store_true")
        command.set_defaults(handler=_command_campaign_recovery)

    memory_command = bibliography_subparsers.add_parser("campaign-memory", help="Consolida il retrieval iniziale del mandato.")
    memory_command.add_argument("--input", type=Path, required=True)
    memory_command.add_argument("--database", type=Path, required=True)
    memory_command.set_defaults(handler=_command_bibliography_offline)
    extend_command = bibliography_subparsers.add_parser("campaign-extend", help="Aggiunge una pista al mandato persistito.")
    extend_command.add_argument("--input", type=Path, required=True)
    extend_command.add_argument("--database", type=Path, required=True)
    extend_command.set_defaults(handler=_command_bibliography_offline)

    for command_name, command_help, handler in (
        ("data-root", "Stampa il data root risolto.", _command_data_root),
        ("inventory", "Verifica le cartelle principali del data root senza scansione ricorsiva.", _command_inventory),
        ("doctor", "Verifica data root, cartelle principali e repository sibling.", _command_doctor),
    ):
        command = subparsers.add_parser(command_name, help=command_help)
        command.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
        if command_name == "inventory":
            command.add_argument(
                "--section",
                choices=(*INVENTORY_SECTIONS, "all"),
                default="",
                help="Sezione del data root da inventariare superficialmente.",
            )
            command.add_argument(
                "--output",
                choices=("text", "markdown"),
                default="text",
                help="Formato di output.",
            )
        command.set_defaults(handler=handler)

    workspace = subparsers.add_parser("workspace", help="Diagnostica provider workspace local/pCloud.")
    workspace_subparsers = workspace.add_subparsers(dest="workspace_command", required=True)
    workspace_status = workspace_subparsers.add_parser(
        "status",
        help="Mostra il provider workspace selezionato senza esporre credenziali.",
    )
    workspace_status.add_argument("--data-root", default="", help="Path esplicito al data root locale.")
    workspace_status.add_argument(
        "--list",
        default="",
        help="Path logico da elencare in sola lettura. Per pCloud richiede il token configurato.",
    )
    workspace_status.add_argument("--limit", type=int, default=20, help="Numero massimo di entry da mostrare.")
    workspace_status.set_defaults(handler=_command_workspace_status)
    workspace_auth_url = workspace_subparsers.add_parser(
        "pcloud-auth-url",
        help="Genera l'URL OAuth pCloud code flow usando il client_id dal .env.",
    )
    workspace_auth_url.add_argument("--data-root", default="", help="Path esplicito al data root locale.")
    workspace_auth_url.add_argument("--redirect-uri", default="", help="Redirect URI registrata per l'app pCloud.")
    workspace_auth_url.add_argument("--state", default="", help="Valore state opzionale per il flow OAuth.")
    workspace_auth_url.add_argument(
        "--force-reapprove",
        action="store_true",
        help="Richiede a pCloud una nuova approvazione anche se l'app era gia' autorizzata.",
    )
    workspace_auth_url.set_defaults(handler=_command_workspace_pcloud_auth_url)
    workspace_exchange_code = workspace_subparsers.add_parser(
        "pcloud-exchange-code",
        help="Scambia un authorization code pCloud con un access token OAuth.",
    )
    workspace_exchange_code.add_argument("--data-root", default="", help="Path esplicito al data root locale.")
    workspace_exchange_code.add_argument("--code", required=True, help="Authorization code restituito da pCloud.")
    workspace_exchange_code.add_argument(
        "--api-host",
        default="",
        help="Host API da usare per oauth2_token; default dal manifest/env.",
    )
    workspace_exchange_code.add_argument(
        "--save-env",
        action="store_true",
        help="Salva l'access token ottenuto nel .env locale senza stamparlo.",
    )
    workspace_exchange_code.set_defaults(handler=_command_workspace_pcloud_exchange_code)

    profiles = subparsers.add_parser("profiles", help="Gestione e diagnostica dei profili persona.")
    profiles_subparsers = profiles.add_subparsers(dest="profiles_command", required=True)
    profiles_status = profiles_subparsers.add_parser(
        "status",
        help="Verifica stato profili/schede dal data root esterno.",
    )
    profiles_status.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
    profiles_status.add_argument(
        "--profiles-index",
        default="",
        help="Indice profili esplicito; di default usa ricerche/person_profiles/purocielo.index.jsonld nel data root.",
    )
    profiles_status.add_argument(
        "--output",
        choices=("text", "markdown"),
        default="text",
        help="Formato di output.",
    )
    profiles_status.set_defaults(handler=_command_profiles_status)

    profiles_seed_migration = profiles_subparsers.add_parser(
        "seed-migration",
        help="Rimuove i riferimenti attivi ai seed CSV legacy con backup e audit espliciti.",
    )
    profiles_seed_migration.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
    profiles_seed_migration.add_argument("--profiles-index", default="", help="Indice profili esplicito.")
    profiles_seed_migration.add_argument("--output-dir", required=True, help="Directory esplicita per audit e backup.")
    profiles_seed_migration.add_argument(
        "--expected-legacy-count",
        required=True,
        type=int,
        help="Conteggio precondizione dei profili seed legacy da migrare.",
    )
    profiles_seed_migration.add_argument(
        "--apply",
        action="store_true",
        help="Applica la migrazione canonica dopo backup verificati; default preview-only.",
    )
    profiles_seed_migration.set_defaults(handler=_command_profiles_seed_migration)

    mvp = subparsers.add_parser("mvp", help="Vista read-only del walkthrough MVP demo.")
    mvp_subparsers = mvp.add_subparsers(dest="mvp_command", required=True)
    mvp_status = mvp_subparsers.add_parser(
        "status",
        help="Compone lo stato read-only del walkthrough MVP demo.",
    )
    mvp_status.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
    mvp_status.set_defaults(handler=_command_mvp_status)
    mvp_demo = mvp_subparsers.add_parser(
        "demo",
        help="Legge il descrittore golden run MVP demo senza modificarlo.",
    )
    mvp_demo.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
    mvp_demo.add_argument(
        "--descriptor",
        default="",
        help="Path esplicito al descrittore; di default usa database/memoria_mvp_demo.active.json nel data root.",
    )
    mvp_demo.set_defaults(handler=_command_mvp_demo)
    mvp_final_gate = mvp_subparsers.add_parser(
        "final-gate",
        help="Verifica read-only del gate finale T33 senza promuovere la candidata.",
    )
    mvp_final_gate.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
    mvp_final_gate.add_argument(
        "--run-dir",
        default="",
        help="Directory della run candidata; default derivato dal descriptor se possibile.",
    )
    mvp_final_gate.add_argument(
        "--descriptor",
        default="",
        help="Descriptor candidato; default <run-dir>/memoria_mvp_demo.candidate.json.",
    )
    mvp_final_gate.add_argument(
        "--active-descriptor",
        default="",
        help="Descriptor attivo da confrontare per verificare che la candidata non sia gia' promossa.",
    )
    mvp_final_gate.set_defaults(handler=_command_mvp_final_gate)
    mvp_demo_build = mvp_subparsers.add_parser(
        "demo-build",
        help="Prepara il descrittore golden run MVP demo da una run esistente; scrive solo su output espliciti.",
    )
    mvp_demo_build.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
    mvp_demo_build.add_argument("--run-id", required=True, help="Run canonica da leggere in risultati/runs/<run-id>.")
    mvp_demo_build.add_argument(
        "--primary-profile-id",
        action="append",
        default=None,
        help="Profilo principale da includere; ripetibile. Default: caso T30.",
    )
    mvp_demo_build.add_argument(
        "--contrast-profile-id",
        action="append",
        default=None,
        help="Profilo di contrasto da includere; ripetibile. Default: caso T30.",
    )
    mvp_demo_build.add_argument(
        "--source-document-id",
        action="append",
        default=None,
        help="Documento sorgente da includere; ripetibile. Default: documenti T30.",
    )
    mvp_demo_build.add_argument("--ledger", default="", help="Ledger consolidato esplicito.")
    mvp_demo_build.add_argument("--review-queue", default="", help="Review queue esplicita.")
    mvp_demo_build.add_argument("--review-decisions-summary", default="", help="Decision summary esplicito.")
    mvp_demo_build.add_argument("--verified-facts-preview", default="", help="Verified facts preview esplicito.")
    mvp_demo_build.add_argument("--profile-patch-preview", default="", help="ProfilePatch preview esplicito.")
    mvp_demo_build.add_argument("--readiness-report", default="", help="Readiness report esplicito.")
    mvp_demo_build.add_argument(
        "--output-aligned-ledger",
        default="",
        help="Path sidecar ledger preview riallineato al perimetro T30. Se omesso, non viene scritto.",
    )
    mvp_demo_build.add_argument(
        "--output-descriptor",
        default="",
        help="Path di output descriptor. Se omesso, non viene scritto alcun descriptor.",
    )
    mvp_demo_build.add_argument(
        "--output-reconciliation",
        default="",
        help="Path di output tabella markdown. Se omesso, non viene scritta alcuna tabella.",
    )
    mvp_demo_build.set_defaults(handler=_command_mvp_demo_build)

    review = subparsers.add_parser("review", help="Bridge read-only dei workflow review MVP.")
    review_subparsers = review.add_subparsers(dest="review_command", required=True)
    review_claims_reconcile = review_subparsers.add_parser(
        "claims-reconcile", help="Confronta candidati da input verificati per ID soggetto esatto, in preview.")
    review_claims_reconcile.add_argument("--input", required=True, help="Richiesta con profile_ids e input candidati espliciti.")
    review_claims_reconcile.add_argument("--source-documents-db", required=True, help="Catalogo SourceDocument esistente.")
    review_claims_reconcile.add_argument("--output-dir", required=True, help="Nuova directory o preview identica.")
    review_claims_reconcile.set_defaults(handler=_command_review_claims_reconcile)
    review_citation_prepare = review_subparsers.add_parser(
        "citation-prepare", help="Prepara un nuovo candidato esplicito da una citazione bibliografica verificata.")
    review_citation_prepare.add_argument("--input", required=True, help="Proposta con soggetto, asserzione e selezione esatta.")
    review_citation_prepare.add_argument("--source-documents-db", required=True, help="Catalogo esistente, letto senza modifiche.")
    review_citation_prepare.add_argument("--output-dir", required=True, help="Directory nuova o preparazione identica.")
    review_citation_prepare.set_defaults(handler=_command_review_citation_prepare)
    review_claims_build = review_subparsers.add_parser(
        "claims-build", help="Converte un profilo esplicito del report fonte in claim candidati hash-bound.")
    review_claims_build.add_argument("--report-json", required=True, help="SourceResearchReport esplicito.")
    review_claims_build.add_argument("--profile-id", required=True, help="ID esatto del solo profilo selezionato.")
    review_claims_build.add_argument(
        "--source-document-id", required=True, action="append",
        help="ID esatto di un documento del profilo da includere; ripetibile. Gli altri claim sono esclusi.")
    review_claims_build.add_argument("--output-dir", required=True, help="Directory nuova o preview precedente identica.")
    review_claims_build.set_defaults(handler=_command_review_claims_build)
    review_claims_preview = review_subparsers.add_parser(
        "claims-preview", help="Genera una review queue hash-bound dai claim persona espliciti; nessuna decisione.")
    review_claims_preview.add_argument("--claims-json", required=True, help="CandidateEvidenceClaimSet esplicito.")
    review_claims_preview.add_argument("--source-documents-db", required=True, help="Catalogo SQLite esistente; sola lettura.")
    review_claims_preview.add_argument("--quote-verification", help="CandidateEvidenceQuoteVerification per lo stesso input; sola diagnostica.")
    review_claims_preview.add_argument("--claim-id", action="append", help="Seleziona un claim dell'input; ripetibile. Default: tutti.")
    review_claims_preview.add_argument("--comparison-claim-id", help="Claim selezionato a cui associare il confronto documentale.")
    review_claims_preview.add_argument("--transcription-receipt", help="Receipt completa del transcription-wizard per il confronto.")
    review_claims_preview.add_argument("--transcription-document-id", help="ID esatto dell'immagine trascritta da confrontare.")
    review_claims_preview.add_argument("--citation-claim-id", help="Claim selezionato per una citazione bibliografica.")
    review_claims_preview.add_argument("--citation-selection", help="Selezione dei passaggi verificabili per citation-packet.")
    review_claims_preview.add_argument("--reconciliation", help="Preview claims-reconcile da riverificare e mostrare nella review.")
    review_claims_preview.add_argument("--output-dir", required=True, help="Directory nuova o preview precedente identica.")
    review_claims_preview.set_defaults(handler=_command_review_claims_preview)
    review_claims_prepare = review_subparsers.add_parser(
        "claims-prepare", help="Prepara dal report e dal catalogo una review queue senza assemblare artifact intermedi.")
    review_claims_prepare.add_argument("--report-json", required=True, help="Report online gia' salvato con dettaglio acquisito.")
    review_claims_prepare.add_argument("--profile-id", required=True, help="Profilo esatto del report.")
    review_claims_prepare.add_argument("--source-document-id", required=True, help="Un dettaglio testuale registrato nel catalogo.")
    review_claims_prepare.add_argument("--source-documents-db", required=True, help="Catalogo SQLite esistente; sola lettura.")
    review_claims_prepare.add_argument("--output-dir", required=True, help="Nuova directory per handoff e preview.")
    review_claims_prepare.add_argument("--quote-check", action="store_true", help="Estrae il testo acquisito e verifica le citazioni.")
    review_claims_prepare.add_argument("--comparison-claim-id", help="Claim esatto da confrontare con trascrizione gia' revisionata.")
    review_claims_prepare.add_argument("--transcription-receipt", help="Receipt completata del transcription-wizard.")
    review_claims_prepare.add_argument("--transcription-document-id", help="ID immagine figlia della cattura selezionata.")
    review_claims_prepare.set_defaults(handler=_command_review_claims_prepare)
    review_memory_inventory = review_subparsers.add_parser(
        "memory-inventory", help="Verifica receipt di review e artifact espliciti senza modificare gli input.")
    review_memory_inventory.add_argument("--receipt", action="append", required=True,
                                         help="Receipt CandidateEvidenceClaimReviewReceipt; ripetibile.")
    review_memory_inventory.add_argument("--output-dir", required=True, help="Directory nuova per l'inventario verificato.")
    review_memory_inventory.set_defaults(handler=_command_review_memory_inventory)
    review_memory_view = review_subparsers.add_parser(
        "memory-view", help="Compone una vista read-only da inventari verificati, decisioni e feedback espliciti.")
    review_memory_view.add_argument("--inventory-json", required=True, help="ResearchMemorySessionInventory verificato da T57a.")
    review_memory_view.add_argument("--feedback-outcome", action="append", default=[], help="FeedbackLoopOutcome; ripetibile.")
    review_memory_view.add_argument("--lineage", action="append", default=[], help="CandidateSourceDocumentLineageSet; ripetibile.")
    review_memory_view.add_argument("--quote-verification", action="append", default=[], help="CandidateEvidenceQuoteVerification; ripetibile.")
    review_memory_view.add_argument("--output-dir", required=True, help="Directory nuova per la vista consolidata.")
    review_memory_view.set_defaults(handler=_command_review_memory_view)
    review_evidence_verify = review_subparsers.add_parser(
        "evidence-verify", help="Verifica exact evidence_span nei ProcessedDocumentText espliciti; non corregge i claim.")
    review_evidence_verify.add_argument("--claims-json", required=True, help="CandidateEvidenceClaimSet esplicito.")
    review_evidence_verify.add_argument("--processed-text", action="append", required=True,
                                        help="ProcessedDocumentText hash-bound; ripetibile.")
    review_evidence_verify.add_argument("--output-dir", required=True, help="Directory nuova per il report read-only.")
    review_evidence_verify.set_defaults(handler=_command_review_evidence_verify)
    review_source_lineage = review_subparsers.add_parser(
        "source-lineage-preview", help="Verifica e descrive relazioni esplicite tra SourceDocument senza modificarli.")
    review_source_lineage.add_argument("--links-json", required=True, help="SourceDocumentLineageRequest esplicita.")
    review_source_lineage.add_argument("--source-documents-db", required=True, help="Catalogo SQLite esistente; sola lettura.")
    review_source_lineage.add_argument("--output-dir", required=True, help="Directory nuova per l'artifact preview.")
    review_source_lineage.set_defaults(handler=_command_review_source_lineage_preview)
    review_claims_wizard = review_subparsers.add_parser(
        "claims-wizard", help="Revisiona un claim per volta e scrive una receipt solo dopo conferma.")
    review_claims_input = review_claims_wizard.add_mutually_exclusive_group(required=True)
    review_claims_input.add_argument("--manifest", help="Manifest esatto di claims-preview.")
    review_claims_input.add_argument("--handoff", help="review-handoff.json completo di claims-prepare.")
    review_claims_wizard.add_argument("--output", required=True, help="Nuova receipt review-only.")
    review_claims_wizard.set_defaults(handler=_command_review_claims_wizard)
    review_claims_updates = review_subparsers.add_parser(
        "claims-updates-preview", help="Compone proposte pending dai soli claim accettati in una receipt verificata.")
    review_claims_updates.add_argument("--receipt", required=True, help="Receipt completa di claims-wizard.")
    review_claims_updates.add_argument("--profile-jsonld", required=True, help="Profilo persona esatto; non viene modificato.")
    review_claims_updates.add_argument("--output-dir", required=True, help="Directory nuova o preview precedente identica.")
    review_claims_updates.set_defaults(handler=_command_review_claims_updates_preview)
    for command_name, command_help, handler in (
        ("discover", "Scopre run review candidate senza creare sessioni.", _command_review_discover),
        ("status", "Mostra stato review o discovery se non esiste una sessione attiva.", _command_review_status),
        ("start", "Crea la sessione review attiva in modalità preview tramite CLI.", _command_review_start),
        ("work", "Mostra la worklist della sessione review attiva senza applicare decisioni.", _command_review_work),
        ("targets", "Mostra i target storici della run review in sola lettura.", _command_review_targets),
        ("decide", "Registra una decisione review preview tramite CLI.", _command_review_decide),
        ("decisions", "Mostra il riepilogo decisioni review senza registrare nuove decisioni.", _command_review_decisions),
        ("verified-facts", "Genera verified facts preview dalle decisioni nello evidence store.", _command_review_verified_facts),
    ):
        command = review_subparsers.add_parser(command_name, help=command_help)
        command.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
        if command_name != "decisions":
            command.add_argument("--limit", type=int, default=5, help="Numero massimo di elementi da mostrare.")
        if command_name == "targets":
            command.add_argument("--profile-id", action="append", default=[], help="Filtra per profilo; ripetibile.")
            command.add_argument(
                "--format",
                choices=("text", "json"),
                default="text",
                help="Formato output; text è il default compatibile, json restituisce il payload strutturato.",
            )
        if command_name == "decide":
            command.add_argument("--item", required=True, help="Numero display o item_id della worklist review.")
            command.add_argument("--action", required=True, help="Azione esatta fra quelle ammesse dall'item.")
            command.add_argument("--preview", action="store_true", help="Conferma la scrittura esclusivamente preview.")
        if command_name == "verified-facts":
            command.add_argument("--profile-id", action="append", default=[], help="Filtra per profilo; ripetibile.")
            command.add_argument("--output-json", default="", help="Output JSON preview; default nella cartella historian_review.")
            command.add_argument("--output-md", default="", help="Output Markdown preview; default nella cartella historian_review.")
            command.add_argument("--preview", action="store_true", help="Conferma la scrittura esclusivamente preview.")
        if command_name == "start":
            command.set_defaults(handler=_command_review_start)
            command.add_argument("--run-id", default="", help="Run review esplicita; default: run raccomandata.")
            command.add_argument("--preview", action="store_true", help="Conferma la creazione esclusivamente preview.")
        command.set_defaults(handler=handler)

    consolidate = subparsers.add_parser("consolidate", help="Bridge read-only dei workflow consolidate MVP.")
    consolidate_subparsers = consolidate.add_subparsers(dest="consolidate_command", required=True)
    for command_name, command_help, handler in (
        ("discover", "Scopre run consolidabili senza creare sessioni.", _command_consolidate_discover),
        ("status", "Mostra stato consolidate o discovery se non esiste una sessione attiva.", _command_consolidate_status),
    ):
        command = consolidate_subparsers.add_parser(command_name, help=command_help)
        command.add_argument("--data-root", default="", help="Path esplicito al data root esterno.")
        command.add_argument("--limit", type=int, default=5, help="Numero massimo di elementi da mostrare.")
        command.set_defaults(handler=handler)

    research_import = consolidate_subparsers.add_parser("research-import", help="Preview or atomically append a validated research bundle.")
    research_import.add_argument("--database", required=True)
    research_import.add_argument("--validation-catalog", default="", help="Catalogo isolato usato dalla riconciliazione.")
    research_import.add_argument("--reconciliation", default="")
    research_import.add_argument("--semantic-manifest", default="", help="Manifest con digest degli artefatti semantici.")
    research_import.add_argument("--source-associations", default="")
    research_import.add_argument("--profiles-index", default="")
    research_import.add_argument("--expected-payload-hash", default="", help="Digest della preview autorizzata per l'import semantico.")
    research_import.add_argument("--receipt", action="append", default=[],
        help="Da sola (senza riconciliazione) importa i claim rivisti per documenti gia' nello store.")
    research_import.add_argument("--document-preview", action="append", default=[])
    research_import.add_argument("--run-id", required=True)
    research_import.add_argument("--output-json", default="")
    research_import.add_argument("--apply", action="store_true", help="Scrive atomicamente nello store operativo.")
    research_import.set_defaults(handler=_command_consolidate_research)
    research_retrieve = consolidate_subparsers.add_parser("research-retrieve", help="Retrieve stored evidence for an exact profile ID.")
    research_retrieve.add_argument("--database", required=True)
    retrieval_id = research_retrieve.add_mutually_exclusive_group(required=True)
    retrieval_id.add_argument("--profile-id")
    retrieval_id.add_argument("--source-document-id")
    retrieval_id.add_argument("--source-run-id")
    retrieval_id.add_argument("--unapplied-reviews", action="store_true",
                              help="Elenca i record di review non collegabili a un claim.")
    research_retrieve.add_argument("--profiles-index", default="", help="Indice JSON-LD operativo dei profili.")
    research_retrieve.add_argument("--entity-jsonld", default="", help="Identità PlaceResearchIdentity o HistoricalEvent da raccordare per ID.")
    research_retrieve.add_argument("--output-json", default="")
    research_retrieve.set_defaults(handler=_command_consolidate_research)

    feedback = subparsers.add_parser("feedback", help="Workflow ed evaluation audit-only del feedback loop.")
    feedback_subparsers = feedback.add_subparsers(dest="feedback_command", required=True)
    feedback_actions = feedback_subparsers.add_parser("actions", help="Genera azioni candidate da menzioni o decisioni claim selezionate.")
    feedback_actions_input = feedback_actions.add_mutually_exclusive_group(required=True)
    feedback_actions_input.add_argument("--mentions-dir", help="Directory esplicita dei DocumentMentionCandidate.")
    feedback_actions_input.add_argument("--claim-review-receipt", help="Receipt completa verificabile dei claim da cui richiedere altra evidenza.")
    feedback_actions.add_argument("--claim-id", action="append", default=[], help="Decisione needs_more_evidence selezionata; ripetibile.")
    feedback_actions.add_argument("--suggested-source", action="append", default=[], help="Fonte candidata per il piano da receipt; ripetibile, senza autorizzazione live.")
    feedback_actions.add_argument("--output-dir", help="Directory opzionale per artifact per documento.")
    feedback_actions.add_argument("--output-json", required=True, help="Nuovo ResearchFeedbackActionSet JSON.")
    feedback_actions.add_argument("--output-md", help="Preview Markdown opzionale.")
    feedback_actions.add_argument(
        "--profile-id", default="",
        help="Profilo destinatario del linking candidato; richiede --person-mention-id espliciti.",
    )
    feedback_actions.add_argument(
        "--person-mention-id", action="append", default=[],
        help="Menzione persona esatta da includere; ripetibile e legata all'hash dell'intero file menzioni.",
    )
    feedback_actions.set_defaults(handler=_command_feedback_actions_build)
    feedback_triage = feedback_subparsers.add_parser("triage", help="Genera e riepiloga il triage delle azioni feedback.")
    feedback_triage_subparsers = feedback_triage.add_subparsers(dest="feedback_triage_command", required=True)
    feedback_triage_build = feedback_triage_subparsers.add_parser(
        "build-table", help="Genera una tabella Markdown per decisioni umane.")
    feedback_triage_build.add_argument("--actions-json", required=True, help="ResearchFeedbackActionSet esplicito.")
    feedback_triage_build.add_argument("--output-md", required=True, help="Nuova tabella di review Markdown.")
    feedback_triage_build.add_argument("--limit", type=int, default=0, help="Numero massimo di azioni; 0 include tutte.")
    feedback_triage_build.set_defaults(handler=_command_feedback_triage_build_table)
    feedback_triage_summary = feedback_triage_subparsers.add_parser(
        "summarize-table", help="Valida decisioni e timestamp di una tabella Markdown compilata.")
    feedback_triage_summary.add_argument("--actions-json", required=True, help="ResearchFeedbackActionSet originale.")
    feedback_triage_summary.add_argument("--review-table-md", required=True, help="Tabella compilata dal reviewer.")
    feedback_triage_summary.add_argument("--output-json", required=True, help="Nuovo ResearchFeedbackActionReviewSummary.")
    feedback_triage_summary.add_argument("--output-md", required=True, help="Nuovo riepilogo Markdown.")
    feedback_triage_summary.set_defaults(handler=_command_feedback_triage_summarize_table)
    feedback_triage_wizard = feedback_triage_subparsers.add_parser(
        "review-wizard", help="Raccoglie decisioni e tempi di review interattivamente, senza JSON manuale.")
    feedback_triage_wizard.add_argument("--actions-json", required=True, help="ResearchFeedbackActionSet generato a monte.")
    feedback_triage_wizard.add_argument("--output-review-table-md", required=True,
                                        help="Nuovo artifact Markdown con decisioni umane e timestamp.")
    feedback_triage_wizard.add_argument("--output-json", required=True, help="Nuovo riepilogo JSON review-only.")
    feedback_triage_wizard.add_argument("--output-md", required=True, help="Nuovo riepilogo Markdown.")
    feedback_triage_wizard.set_defaults(handler=_command_feedback_triage_review_wizard)
    feedback_plan = feedback_subparsers.add_parser(
        "plan", help="Genera un FeedbackSearchPlanSet deterministico e review-only.")
    feedback_plan.add_argument("--actions-json", required=True, help="Azioni di ricerca feedback generate a monte.")
    feedback_plan.add_argument("--links-json", help="CandidateDocumentPersonLinks opzionali.")
    feedback_plan.add_argument("--profiles-index", required=True, help="Indice profili esplicito.")
    feedback_plan.add_argument("--sources-yaml", required=True, help="Registry fonti esplicito.")
    feedback_plan.add_argument("--output-json", required=True, help="Nuovo output FeedbackSearchPlanSet.")
    feedback_plan.add_argument("--output-md", help="Output Markdown opzionale.")
    feedback_plan.set_defaults(handler=_command_feedback_plan)
    feedback_outcome = feedback_subparsers.add_parser(
        "outcome", help="Registra un outcome reale come preview auditabile; nessun write canonico.")
    feedback_outcome.add_argument("--feedback-plan-json", required=True, help="FeedbackSearchPlanSet che identifica l'azione.")
    feedback_outcome.add_argument("--review-summary-json", help="Decisione storica esplicita, se disponibile.")
    feedback_outcome.add_argument("--action-id", required=True, help="ResearchFeedbackAction eseguita.")
    feedback_outcome.add_argument("--plan-id", required=True, help="FeedbackSearchPlan eseguito.")
    feedback_outcome.add_argument("--source-id", required=True, help="Fonte effettivamente tentata.")
    feedback_outcome.add_argument("--strategy-id", action="append", required=True, help="Strategia effettiva; ripetibile.")
    feedback_outcome.add_argument("--outcome-status", required=True,
                                  choices=("candidate_results", "no_results", "needs_manual_review", "blocked_or_dynamic"))
    feedback_outcome.add_argument("--execution-mode", default="manual_review_session")
    feedback_outcome.add_argument("--query", required=True, help="Query realmente eseguita.")
    feedback_outcome.add_argument("--result-source-document-id", action="append", default=[],
                                  help="SourceDocument identificabile trovato; ripetibile, non basta un risultato web.")
    feedback_outcome.add_argument("--source-documents-db",
                                  help="Catalogo SQLite esistente; richiesto con candidate_results e documenti.")
    feedback_outcome.add_argument("--notes", default="")
    feedback_outcome.add_argument("--run-id", required=True, help="Identificativo del run effettivamente avvenuto.")
    feedback_outcome.add_argument("--executed-at", help="Timestamp reale ISO-8601 con timezone; default: istante CLI.")
    feedback_outcome.add_argument("--output-json", required=True, help="Nuovo FeedbackLoopOutcome JSON.")
    feedback_outcome.add_argument("--output-md", help="Markdown preview opzionale.")
    feedback_outcome.set_defaults(handler=_command_feedback_outcome)
    feedback_evaluate = feedback_subparsers.add_parser(
        "evaluate", help="Calcola KPI da artifact FeedbackLoop espliciti; nessuna scrittura canonica.")
    feedback_evaluate.add_argument("--feedback-plan-json", required=True, help="FeedbackSearchPlanSet registrato.")
    feedback_evaluate.add_argument("--outcome-json", action="append", required=True,
                                   help="FeedbackLoopOutcome; ripetibile per ogni outcome.")
    feedback_evaluate.add_argument("--candidate-claims-json", help="CandidateEvidenceClaimSet opzionale.")
    feedback_evaluate.add_argument("--measurements-json", help="FeedbackLoopEvaluationMeasurements opzionale.")
    feedback_evaluate.add_argument("--review-summary-json", help="Riepilogo review legato ad action_id, opzionale.")
    feedback_evaluate.add_argument("--output-json", required=True, help="Nuovo o esplicito output evaluation JSON.")
    feedback_evaluate.add_argument("--output-md", help="Output Markdown opzionale.")
    feedback_evaluate.set_defaults(handler=_command_feedback_evaluate)

    documents = subparsers.add_parser("documents", help="Intake documenti locali con registrazione esplicita.")
    documents_subparsers = documents.add_subparsers(dest="documents_command", required=True)
    documents_ocr_source = documents_subparsers.add_parser(
        "register-ocr-source", help="Valida un manifest OCR e registra SourceDocument solo con --apply.")
    documents_ocr_source.add_argument("--manifest", required=True, help="Manifest OcrSourceDocumentRegistration v1.0.")
    documents_ocr_source.add_argument("--database", required=True, help="SQLiteEvidenceStore destinazione esplicito.")
    documents_ocr_source.add_argument("--sources-registry", default="", help="Registry fonti alternativo esplicito.")
    documents_ocr_source.add_argument("--apply", action="store_true", help="Registra senza sovrascrivere documenti esistenti.")
    documents_ocr_source.set_defaults(handler=_command_documents_register_ocr_source)
    documents_online_source = documents_subparsers.add_parser(
        "register-online-source", help="Preview o registra un SourceDocument online da una fonte abilitata nel registry.")
    documents_online_source.add_argument("--database", required=True, help="SQLiteEvidenceStore operativo già esistente.")
    documents_online_source.add_argument("--source-report", help="Report online salvato con cattura offline; selezione esplicita per profilo e ID.")
    documents_online_source.add_argument("--profile-id", help="Profilo del dettaglio nel report salvato.")
    documents_online_source.add_argument("--image", action="store_true",
                                         help="Seleziona un'immagine acquisita; richiede il parent testuale gia' registrato.")
    documents_online_source.add_argument("--include-related-images", action="store_true",
                                         help="Registra il dettaglio e tutte le immagini gia' acquisite in una transazione.")
    documents_online_source.add_argument("--source-id", help="ID abilitato in camalanca_fonti.yaml, per registrazione manuale.")
    documents_online_source.add_argument("--document-id", help="ID SourceDocument esplicito; non sovrascrive record esistenti.")
    documents_online_source.add_argument("--title", help="Titolo esatto della pagina online, per registrazione manuale.")
    documents_online_source.add_argument("--url", help="URL HTTPS della pagina, per registrazione manuale.")
    documents_online_source.add_argument("--access-date", help="Data di accesso YYYY-MM-DD, per registrazione manuale.")
    documents_online_source.add_argument("--sources-registry", default="", help="Registry fonti esplicito opzionale.")
    documents_online_source.add_argument("--expected-existing-title", default=None,
                                         help="Titolo attuale esatto, richiesto per correggere solo il titolo di un record esistente.")
    documents_online_source.add_argument("--apply", action="store_true", help="Registra SourceDocument e SearchRun; default preview.")
    documents_online_source.set_defaults(handler=_command_documents_register_online_source)
    documents_enrich_source = documents_subparsers.add_parser(
        "enrich-source", help="Arricchisce un SourceDocument excerpt_only con la sua acquisizione verificata; preview per default.")
    documents_enrich_source.add_argument("--database", required=True, help="SQLiteEvidenceStore esistente.")
    documents_enrich_source.add_argument("--source-report", required=True, help="Report T90 salvato con acquisizione completa.")
    documents_enrich_source.add_argument("--profile-id", required=True, help="Profilo esplicito nel report acquisito.")
    documents_enrich_source.add_argument("--document-id", required=True, help="ID SourceDocument già registrato; identità preservata.")
    documents_enrich_source.add_argument("--sources-registry", default="", help="Registry fonti esplicito opzionale.")
    documents_enrich_source.add_argument("--apply", action="store_true", help="Applica la transizione atomica; default preview read-only.")
    documents_enrich_source.add_argument("--expected-preview-sha256", default=None, help="Digest richiesto per applicare esattamente la preview corrente.")
    documents_enrich_source.set_defaults(handler=_command_documents_enrich_source)
    documents_local_source = documents_subparsers.add_parser(
        "register-local-source", help="Preview or register one explicit local file as an unreviewed SourceDocument.")
    documents_local_source.add_argument("--database", required=True, help="Existing operational SQLiteEvidenceStore.")
    documents_local_source.add_argument("--file", required=True, help="One local file; no directory recursion.")
    documents_local_source.add_argument("--source-id", required=True, help="Source ID enabled in the registry.")
    documents_local_source.add_argument("--title", required=True, help="Explicit document title.")
    documents_local_source.add_argument("--access-date", required=True, help="Access date YYYY-MM-DD.")
    documents_local_source.add_argument("--archival-reference", default="", help="Optional archival reference.")
    documents_local_source.add_argument("--sources-registry", default="", help="Optional explicit source registry.")
    documents_local_source.add_argument("--apply", action="store_true", help="Register; default is read-only preview.")
    documents_local_source.set_defaults(handler=_command_documents_register_local_source)
    documents_legacy_ocr = documents_subparsers.add_parser(
        "legacy-ocr-bridge", help="Deriva e registra originali e OCR diagnostico legacy hash-bound; non esegue OCR.")
    documents_legacy_ocr.add_argument("--original-root", required=True, help="Root esplicita di originali e sidecar.")
    documents_legacy_ocr.add_argument("--processed-root", required=True, help="Root esplicita degli artifact OCR esistenti.")
    documents_legacy_ocr.add_argument("--pilot-manifest", help="Manifest T36 già esistente; nessun runner OCR viene avviato.")
    documents_legacy_ocr.add_argument("--database", required=True, help="Evidence Store esistente; usare inizialmente una copia isolata.")
    documents_legacy_ocr.add_argument("--output-dir", required=True, help="Nuova directory esterna al repository per il manifest derivato.")
    documents_legacy_ocr.add_argument("--source-id", required=True, help="ID fonte esatto già presente nel registry.")
    documents_legacy_ocr.add_argument("--archival-reference", required=True, help="Segnatura esatta presente nei sidecar.")
    documents_legacy_ocr.add_argument("--access-date", required=True, help="Timestamp ISO UTC della registrazione.")
    documents_legacy_ocr.add_argument("--sources-registry", default="", help="Registry fonti alternativo esplicito.")
    documents_legacy_ocr.add_argument("--apply", action="store_true", help="Registra su DB; default preview read-only.")
    documents_legacy_ocr.add_argument("--expected-preview-sha256", default=None, help="Digest richiesto per applicare esattamente la preview corrente.")
    documents_legacy_ocr.set_defaults(handler=_command_documents_legacy_ocr_bridge)
    documents_transcription = documents_subparsers.add_parser(
        "transcription-wizard", help="Trascrizione manuale e review di immagini acquisite esplicite; nessun OCR/VLM.")
    documents_transcription.add_argument("--source-report", required=True, help="Report di acquisizione online esistente.")
    documents_transcription.add_argument("--document-id", action="append", required=True,
                                         help="ID dell'immagine correlata, ripetibile; nessuna scansione.")
    documents_transcription.add_argument("--output-dir", required=True, help="Nuovo run per draft, testi, manifest e receipt.")
    documents_transcription.add_argument("--open-images", action="store_true",
                                         help="Apre soltanto i file immagine locali verificati con il viewer di sistema.")
    documents_transcription.set_defaults(handler=_command_documents_transcription_wizard)
    documents_text_extract = documents_subparsers.add_parser(
        "text-extract",
        help="Estrae testo da metadata e file espliciti; non esegue OCR né scansioni ricorsive.",
    )
    documents_text_extract.add_argument(
        "--metadata-json", action="append", required=True,
        help="Sidecar JSON o YAML esplicito (inclusi i sidecar online *.document.yaml); ripetibile.",
    )
    documents_text_extract.add_argument("--raw-root", required=True, help="Radice esplicita per risolvere raw_file relativi; i sidecar online possono indicare file assoluti.")
    documents_text_extract.add_argument("--output-dir", required=True, help="Nuova directory per ProcessedDocumentText.")
    documents_text_extract.set_defaults(handler=_command_documents_text_extract)
    documents_pdf_pages = documents_subparsers.add_parser(
        "pdf-pages",
        help="Converte le pagine di un PDF in immagini con hash; non esegue OCR, scrive solo con --apply.",
    )
    documents_pdf_pages.add_argument("--pdf", required=True, help="PDF locale esplicito, letto senza modifiche.")
    documents_pdf_pages.add_argument("--output-dir", required=True, help="Nuova directory per le immagini e il manifest.")
    documents_pdf_pages.add_argument("--dpi", type=int, default=300, help="Risoluzione richiesta, 72-600.")
    documents_pdf_pages.add_argument("--apply", action="store_true", help="Scrive immagini e manifest.")
    documents_pdf_pages.set_defaults(handler=_command_documents_pdf_pages)
    documents_mention_preview = documents_subparsers.add_parser(
        "mention-preview",
        help="Compone chunk, segmenti deboli e DocumentMentionCandidate da testi espliciti; solo preview.",
    )
    documents_mention_preview.add_argument(
        "--text-json", action="append", required=True,
        help="ProcessedDocumentText esplicito; ripetibile per documenti selezionati.",
    )
    documents_mention_preview.add_argument("--output-dir", required=True, help="Nuova directory per gli artifact collegati.")
    documents_mention_preview.set_defaults(handler=_command_documents_mention_preview)
    for command_name, description, handler, specific_args in (
        ("place-preview", "Compone la preview Place offline con review obbligatoria.",
         _command_documents_place_preview,
         (("places-index-json", "Indice Place esplicito."), ("place-jsonld", "Place JSON-LD esplicito."))),
        ("event-preview", "Compone la preview HistoricalEvent offline con review obbligatoria.",
         _command_documents_event_preview,
         (("events-index-json", "Indice HistoricalEvent esplicito."), ("event-jsonld", "HistoricalEvent JSON-LD esplicito."))),
    ):
        preview = documents_subparsers.add_parser(command_name, help=description)
        preview.add_argument("--segments-dir", required=True, help="Directory esplicita di segmenti weak.")
        preview.add_argument("--candidate-claims-json", required=True, help="CandidateEvidenceClaimSet esplicito.")
        preview.add_argument("--source-documents-db", required=True,
                             help="Catalogo SQLite esistente; verifica SourceDocument in sola lettura.")
        preview.add_argument("--output-dir", required=True, help="Directory nuova o preview identica preesistente.")
        for argument, help_text in specific_args:
            preview.add_argument("--" + argument, required=True, help=help_text)
        preview.set_defaults(handler=handler)
    relationship_preview = documents_subparsers.add_parser(
        "relationship-preview", help="Compone relazioni candidate tipizzate da link Person/Place/Event espliciti.")
    relationship_preview.add_argument("--person-links-json", required=True, help="CandidateDocumentPersonLinkSet esplicito.")
    relationship_preview.add_argument("--place-links-json", required=True, help="CandidateDocumentPlaceLinkSet esplicito.")
    relationship_preview.add_argument("--event-links-json", required=True, help="CandidateDocumentEventLinkSet esplicito.")
    relationship_preview.add_argument("--output-dir", required=True, help="Directory nuova o preview identica preesistente.")
    relationship_preview.set_defaults(handler=_command_documents_relationship_preview)
    review_template = documents_subparsers.add_parser(
        "preview-review-template", help="Genera un template vuoto legato agli artifact di preview Place/Event.")
    review_template.add_argument("--manifest", required=True, help="Manifest hash-bound Place/Event preview.")
    review_template.add_argument("--output", required=True, help="Nuovo file template; non sovrascrive input.")
    review_template.set_defaults(handler=_command_documents_preview_review_template)
    review_record = documents_subparsers.add_parser(
        "preview-review-record", help="Valida decisioni umane e produce una receipt senza apply canonico.")
    review_record.add_argument("--manifest", required=True, help="Manifest esatto della preview revisionata.")
    review_record.add_argument("--decisions-json", required=True, help="Decisioni compilate da un reviewer umano.")
    review_record.add_argument("--output", required=True, help="Nuova receipt; non sovrascrive input o preview.")
    review_record.set_defaults(handler=_command_documents_preview_review_record)
    review_wizard = documents_subparsers.add_parser(
        "preview-review-wizard", help="Conduce la review in terminale e genera receipt senza JSON decisionale manuale.")
    review_wizard.add_argument("--manifest", required=True, help="Manifest hash-bound della preview Place/Event.")
    review_wizard.add_argument("--output", required=True, help="Nuova receipt; scritta solo dopo conferma finale.")
    review_wizard.set_defaults(handler=_command_documents_preview_review_wizard)
    documents_register = documents_subparsers.add_parser(
        "register",
        help="Mostra immagini ricorsive; crea sidecar solo con --apply.",
    )
    documents_register.add_argument("--root", required=True, help="Directory radice da scandire ricorsivamente.")
    documents_register.add_argument("--source-id", required=True, help="Identificativo della fonte dichiarativa.")
    documents_register.add_argument("--archival-reference", required=True, help="Riferimento archivistico obbligatorio.")
    documents_register.add_argument("--access-date", default="", help="Data accesso opzionale (YYYY-MM-DD).")
    documents_register.add_argument("--title-template", default="{filename}", help="Template titolo: filename, stem, relative_path, parent.")
    documents_register.add_argument("--review-status", default="unreviewed", help="Stato iniziale di revisione.")
    documents_register.add_argument("--apply", action="store_true", help="Crea solo i sidecar mancanti; non sovrascrive quelli esistenti.")
    documents_register.set_defaults(handler=_command_documents_register)
    documents_process = documents_subparsers.add_parser("process", help="Mostra il batch OCR; esegue e scrive output solo con --apply.")
    documents_process_input = documents_process.add_mutually_exclusive_group(required=True)
    documents_process_input.add_argument("--root", help="Directory radice delle immagini gia' registrate.")
    documents_process_input.add_argument("--workflow-manifest", help="OcrWorkflow v1.0-v1.4; v1.4 consuma un artifact threshold provisional hash-bound nel flusso OCR.")
    documents_process.add_argument("--resume", action="store_true", help="Riprende esclusivamente il workflow con checkpoint verificati.")
    documents_process.add_argument("--output-dir", required=True, help="Directory esplicita per gli output del processo OCR.")
    documents_process.add_argument("--language", default="ita", help="Lingua OCR Tesseract.")
    documents_process.add_argument("--tesseract-path", default="tesseract", help="Comando o percorso Tesseract locale.")
    documents_process.add_argument("--psm", default="", help="Page segmentation mode Tesseract opzionale.")
    documents_process.add_argument("--oem", default="", help="Engine mode Tesseract opzionale.")
    documents_process.add_argument("--dpi", default="", help="DPI sorgente opzionale.")
    documents_process.add_argument("--preprocess-before-ocr", action="store_true", help="Abilita preprocessing gia' supportato dal runner.")
    documents_process.add_argument("--enable-region-ocr", action="store_true", help="Abilita OCR per regioni gia' supportato dal runner.")
    documents_process.add_argument("--retry-policy", choices=("legacy_quality", "raw_pixels_only"),
                                   default="legacy_quality",
                                   help="raw_pixels_only conserva testo diagnostico non vuoto sotto soglia, senza preprocessing automatico.")
    documents_process.add_argument("--corpus-index", default="", help="Indice derivato da aggiornare dopo OCR con --apply.")
    documents_process.add_argument("--corpus-root", default="", help="Data root per aggiornamento indice derivato.")
    documents_process.add_argument("--review-status", default="unreviewed", help="Stato iniziale dei testi OCR.")
    documents_process.add_argument("--overwrite", action="store_true", help="Consenti al runner di sostituire output OCR esistenti.")
    documents_process.add_argument("--max-workers", type=int, default=2, help="Numero massimo di worker OCR.")
    documents_process.add_argument("--progress-every", type=int, default=25, help="Intervallo dei messaggi di avanzamento.")
    documents_process.add_argument("--apply", action="store_true", help="Esegue OCR e scrive output; senza questo flag il comando e' read-only.")
    documents_process.set_defaults(handler=_command_documents_process)
    documents_transform_pilot = documents_subparsers.add_parser(
        "ocr-transform-pilot",
        help="Esegue il pilot T36 PP-OCRv5 su due TIFF; preview senza inferenza, output unreviewed con --apply.",
    )
    documents_transform_pilot.add_argument("--input", action="append", required=True, help="TIFF esplicito; ripetere due volte.")
    documents_transform_pilot.add_argument("--output-dir", required=True, help="Directory esterna al repository: nuova per eseguire, esistente solo con --resume.")
    documents_transform_pilot.add_argument("--language", required=True, help="Codice lingua PaddleOCR, per esempio deu o ita.")
    documents_transform_pilot.add_argument("--text-detection-model-dir", required=True, help="Directory locale esplicita dei pesi detection.")
    documents_transform_pilot.add_argument("--text-detection-model-name", required=True, help="Nome PP-OCRv5 esplicito del modello detection.")
    documents_transform_pilot.add_argument("--text-recognition-model-dir", required=True, help="Directory locale esplicita dei pesi recognition.")
    documents_transform_pilot.add_argument("--text-recognition-model-name", required=True, help="Nome PP-OCRv5 esplicito del modello recognition.")
    documents_transform_pilot.add_argument("--device", default="cpu", help="Device locale PaddleOCR (default: cpu).")
    documents_transform_pilot.add_argument("--enable-mkldnn", action="store_true")
    documents_transform_pilot.add_argument("--text-det-limit-side-len", type=int, default=8192)
    documents_transform_pilot.add_argument("--text-det-limit-type", choices=("min", "max"), default="max")
    documents_transform_pilot.add_argument("--resume", action="store_true", help="Riusa solo un run completato con fingerprint e tutti gli hash verificati; non esegue inferenza.")
    documents_transform_pilot.add_argument("--tile-width", type=int, default=2400, help="Larghezza tile raw (default: 2400).")
    documents_transform_pilot.add_argument("--tile-height", type=int, default=2400, help="Altezza tile raw (default: 2400).")
    documents_transform_pilot.add_argument("--tile-overlap", type=int, default=200, help="Sovrapposizione tile raw (default: 200).")
    documents_transform_pilot.add_argument("--retry-limit", type=int, choices=(0, 1), default=1, help="Retry per eccezioni del runner OCR (0 oppure 1; default: 1).")
    documents_transform_pilot.add_argument("--apply", action="store_true", help="Esegue il pilot o riusa il checkpoint con --resume; senza flag e' solo preflight.")
    documents_transform_pilot.set_defaults(handler=_command_documents_ocr_transform_pilot)
    documents_transform_batch = documents_subparsers.add_parser(
        "ocr-transform-batch", help="T36 da manifest esplicito con checkpoint per pagina; preview senza --apply.",
    )
    documents_transform_batch.add_argument("--manifest", required=True, help="JSON v1.0: pages con page_id, path TIFF/JPEG e sha256 espliciti.")
    documents_transform_batch.add_argument("--output-dir", required=True, help="Directory esterna nuova; esistente solo con --resume.")
    documents_transform_batch.add_argument("--language", required=True)
    documents_transform_batch.add_argument("--text-detection-model-dir", required=True)
    documents_transform_batch.add_argument("--text-detection-model-name", required=True)
    documents_transform_batch.add_argument("--text-recognition-model-dir", required=True)
    documents_transform_batch.add_argument("--text-recognition-model-name", required=True)
    documents_transform_batch.add_argument("--device", default="cpu")
    documents_transform_batch.add_argument("--enable-mkldnn", action="store_true")
    documents_transform_batch.add_argument("--text-det-limit-side-len", type=int, default=8192)
    documents_transform_batch.add_argument("--text-det-limit-type", choices=("min", "max"), default="max")
    documents_transform_batch.add_argument("--tile-width", type=int, default=2400)
    documents_transform_batch.add_argument("--tile-height", type=int, default=2400)
    documents_transform_batch.add_argument("--tile-overlap", type=int, default=200)
    documents_transform_batch.add_argument("--retry-limit", type=int, choices=(0, 1), default=1)
    documents_transform_batch.add_argument("--resume", action="store_true", help="Verifica e riusa pagine complete; riprova pagine failed/interrotte con --apply.")
    documents_transform_batch.add_argument("--apply", action="store_true", help="Esegue le pagine pendenti e scrive il manifest aggregato unreviewed.")
    documents_transform_batch.set_defaults(handler=_command_documents_ocr_transform_batch)
    documents_transform_structure = documents_subparsers.add_parser(
        "ocr-transform-structure",
        help="Valida manifest T36 e genera evidence, DocumentStructure e Markdown T37; non esegue OCR.",
    )
    documents_transform_structure.add_argument("--manifest", required=True, help="OcrTransformPilot JSON v1.0 esistente.")
    documents_transform_structure.add_argument("--variant", required=True, choices=["raw", "grayscale", "contrast", "threshold"], help="Variante full-page esplicita.")
    documents_transform_structure.add_argument("--page-profile", action="append", required=True, help="Profilo esplicito page_id=leader_list_report|numbered_report; ripetere per ogni pagina.")
    documents_transform_structure.add_argument("--output-dir", required=True, help="Directory nuova esterna al repository per gli output T37.")
    documents_transform_structure.add_argument("--apply", action="store_true", help="Scrive evidence, struttura, Markdown e run manifest; senza flag esegue preview read-only.")
    documents_transform_structure.set_defaults(handler=_command_documents_ocr_transform_structure)
    documents_tesseract_page_batch = documents_subparsers.add_parser(
        "ocr-tesseract-page-batch", help="OCR Tesseract per pagine raster esplicite legate a T36; preview senza scritture."
    )
    documents_tesseract_page_batch.add_argument("--manifest", required=True, help="TesseractPageBatchManifest JSON v1.0/v1.1.")
    documents_tesseract_page_batch.add_argument("--output-dir", required=True, help="Directory dei nuovi ProcessedDocumentText.")
    documents_tesseract_page_batch.add_argument("--report", required=True, help="Nuovo rapporto JSON per pagina.")
    documents_tesseract_page_batch.add_argument("--language", default="ita")
    documents_tesseract_page_batch.add_argument("--tesseract-path", default="tesseract")
    documents_tesseract_page_batch.add_argument("--psm", default="")
    documents_tesseract_page_batch.add_argument("--oem", default="")
    documents_tesseract_page_batch.add_argument("--dpi", default="")
    documents_tesseract_page_batch.add_argument("--preprocess-before-ocr", action="store_true")
    documents_tesseract_page_batch.add_argument("--enable-region-ocr", action="store_true")
    documents_tesseract_page_batch.add_argument("--apply", action="store_true", help="Esegue OCR e scrive nuovi output e rapporto.")
    documents_tesseract_page_batch.set_defaults(handler=_command_documents_ocr_tesseract_page_batch)
    documents_tesseract_t36 = documents_subparsers.add_parser("ocr-tesseract-from-t36", help="Collega ProcessedDocumentText Tesseract esistenti alle pagine raw T36; non esegue OCR.")
    documents_tesseract_t36.add_argument("--manifest", required=True, help="OcrTransformPilot JSON v1.0 esistente.")
    documents_tesseract_t36.add_argument("--processed-text", action="append", required=True, help="Mappa esplicita page_id=path ProcessedDocumentText; ripetere per ogni pagina.")
    documents_tesseract_t36.add_argument("--source-document-id", action="append", default=[], help="Mappa opzionale page_id=source_document_id; ripetere per ogni pagina per legare l'evidenza alla provenienza archivistica.")
    documents_tesseract_t36.add_argument("--output-dir", required=True, help="Directory nuova esterna al repository.")
    documents_tesseract_t36.add_argument("--apply", action="store_true", help="Scrive atomicamente evidence e manifest; senza flag preview read-only.")
    documents_tesseract_t36.set_defaults(handler=_command_documents_ocr_tesseract_from_t36)
    documents_package = documents_subparsers.add_parser("ocr-review-package", help="Compone T37, confronto e template review incompleti da artifact espliciti; non esegue OCR.")
    documents_package.add_argument("--manifest", required=True)
    documents_package.add_argument("--variant", required=True, choices=["raw"], help="Variante raw byte-identica al TIFF; le altre trasformazioni non sono coordinate compatibili con lo scaffold.")
    for option in ("page-profile", "tesseract-evidence", "lexicon"):
        documents_package.add_argument("--" + option, action="append", required=True, help="Mappa esplicita page_id=valore per ogni pagina.")
    documents_package.add_argument("--glossary", action="append", required=True, help="Mappa esplicita page_id=path MilitaryGlossary per ogni pagina; entries può essere vuoto.")
    documents_package.add_argument("--output-dir", required=True, help="Directory nuova esterna al repository.")
    documents_package.add_argument("--apply", action="store_true", help="Scrive atomicamente il pacchetto; senza flag esegue preview.")
    documents_package.set_defaults(handler=_command_documents_ocr_review_package)
    documents_batch = documents_subparsers.add_parser("ocr-review-batch", help="Ricalcola il gate finale per pagina su un package hash-bound; non esegue OCR.")
    documents_batch.add_argument("--manifest", required=True, help="OcrReviewPackage con review_inputs espliciti.")
    documents_batch.add_argument("--output", required=True, help="Report nuovo esterno al package e al repository.")
    documents_batch.add_argument("--apply", action="store_true", help="Scrive esclusivamente il report nuovo; senza flag preview read-only.")
    documents_batch.set_defaults(handler=_command_documents_ocr_review_batch)
    documents_finalize = documents_subparsers.add_parser(
        "ocr-review-finalize",
        help="Aggiorna in un manifest derivato solo gli hash dei sidecar di review editabili ed esegue il gate batch; non esegue OCR.",
    )
    documents_finalize.add_argument("--manifest", required=True, help="Manifest originale OcrReviewPackage generato dal workflow.")
    documents_finalize.add_argument("--final-manifest", required=True, help="Nuovo manifest derivato nella directory del package.")
    documents_finalize.add_argument("--output", required=True, help="Nuovo report batch esterno al package e al repository.")
    documents_finalize.add_argument("--apply", action="store_true", help="Scrive il manifest derivato e il report; senza flag esegue preview read-only.")
    documents_finalize.set_defaults(handler=_command_documents_ocr_review_finalize)
    documents_markdown = documents_subparsers.add_parser("markdown", help="Esporta righe OCR in Markdown per pagina; scrive solo con --apply.")
    documents_markdown.add_argument("--root", required=True, help="Directory dei ProcessedDocumentText OCR da leggere ricorsivamente.")
    documents_markdown.add_argument("--output-dir", required=True, help="Directory esplicita per Markdown per pagina.")
    documents_markdown.add_argument("--apply", action="store_true", help="Scrive solo output mancanti; senza questo flag il comando e' read-only.")
    documents_markdown.set_defaults(handler=_command_documents_markdown)
    documents_structure = documents_subparsers.add_parser(
        "structure", help="Esporta DocumentStructure in Markdown; scrive solo con --apply."
    )
    documents_structure.add_argument("--root", required=True, help="Directory delle OcrPageEvidence JSON.")
    documents_structure.add_argument("--output-dir", required=True, help="Directory esplicita per DocumentStructure JSON e Markdown derivato.")
    documents_structure.add_argument("--profile", choices=["leader_list_report", "numbered_report"], required=True)
    documents_structure.add_argument("--apply", action="store_true", help="Scrive output mancanti; senza flag e' read-only.")
    documents_structure.set_defaults(handler=_command_documents_structure)
    documents_tesseract = documents_subparsers.add_parser(
        "tesseract-evidence-batch", help="Adatta pagine Tesseract da manifest JSON v1; output solo diagnostici."
    )
    documents_tesseract.add_argument("--manifest", required=True, help="TesseractEvidenceBatchManifest JSON v1.0.")
    documents_tesseract.add_argument("--output-dir", help="Directory esplicita dei nuovi OcrPageEvidence.")
    documents_tesseract.add_argument("--report", help="Nuovo rapporto JSON con esito per pagina.")
    documents_tesseract.add_argument("--apply", action="store_true", help="Scrive nuovi output e rapporto; richiede entrambe le destinazioni.")
    documents_tesseract.set_defaults(handler=_command_documents_tesseract_evidence_batch)
    documents_hunspell = documents_subparsers.add_parser(
        "hunspell-lexicon", help="Esporta forme riconosciute da Hunspell locale per lexicon-review; preview-only."
    )
    documents_hunspell.add_argument("--catalog", required=True, help="OcrHunspellCatalog JSON con metadata delle risorse locali.")
    documents_hunspell.add_argument("--language", required=True, choices=["ita", "ita_old", "eng", "rus", "deu"])
    documents_hunspell.add_argument("--variant", help="Variante esplicita del catalogo (obbligatoria se ambigua).")
    documents_hunspell.add_argument("--terms", required=True, help="Lista JSON di forme da sottoporre al backend.")
    documents_hunspell.add_argument("--output", required=True, help="Nuovo OcrLanguageLexicon JSON campionato.")
    documents_hunspell.add_argument("--apply", action="store_true", help="Scrive solo il nuovo lessico diagnostico.")
    documents_hunspell.set_defaults(handler=_command_documents_hunspell_lexicon)
    documents_lexicon = documents_subparsers.add_parser(
        "lexicon-review", help="Diagnostica parole e sigle da risorse esplicite; copertura limitata, revisione umana richiesta."
    )
    documents_lexicon.add_argument("--structure", required=True, help="DocumentStructure JSON da controllare.")
    documents_lexicon.add_argument("--lexicon", required=True, help="OcrLanguageLexicon JSON esplicito e versionato.")
    documents_lexicon.add_argument("--glossary", required=True, help="MilitaryGlossary JSON-LD esplicito per le sigle; entries può essere vuoto.")
    documents_lexicon.add_argument("--output", required=True, help="Nuovo sidecar JSON-LD diagnostico.")
    documents_lexicon.add_argument("--max-distance", type=int, default=2)
    documents_lexicon.add_argument("--max-suggestions", type=int, default=5)
    documents_lexicon.add_argument("--apply", action="store_true", help="Scrive solo il sidecar; senza flag stampa la preview.")
    documents_lexicon.set_defaults(handler=_command_documents_lexicon_review)
    documents_visual_audit = documents_subparsers.add_parser(
        "ocr-visual-review-audit", help="Audita il ledger visuale in sola lettura; nessuna attestazione semantica.",
    )
    documents_visual_audit.add_argument("--ledger", required=True, help="OcrVisualReviewLedger JSON v1.")
    documents_visual_audit.add_argument("--image", required=True, help="TIFF originale da verificare per SHA-256 e frame.")
    documents_visual_audit.add_argument("--evidence", required=True, help="OcrPageEvidence JSON originale.")
    documents_visual_audit.add_argument("--structure", required=True, help="DocumentStructure JSON candidato.")
    documents_visual_audit.set_defaults(handler=_command_documents_ocr_visual_review_audit)
    documents_visual_correct = documents_subparsers.add_parser(
        "ocr-visual-correct",
        help="Applica correzioni esplicite legate a osservazioni visuali leggibili e produce una candidata versionata; sidecar dipendenti da rigenerare.",
    )
    documents_visual_correct.add_argument("--image", required=True, help="Immagine originale verificata dal ledger visuale.")
    documents_visual_correct.add_argument("--evidence", required=True, help="OcrPageEvidence sorgente.")
    documents_visual_correct.add_argument("--structure", required=True, help="DocumentStructure candidata sorgente.")
    documents_visual_correct.add_argument("--markdown", required=True, help="Markdown deterministico della struttura sorgente.")
    documents_visual_correct.add_argument("--ledger", required=True, help="OcrVisualReviewLedger completo e image-bound.")
    documents_visual_correct.add_argument("--correction-set", required=True, help="OcrVisualCorrectionSet JSON v1.0 esplicito.")
    documents_visual_correct.add_argument("--output-dir", required=True, help="Nuova directory per la candidata corretta e il ledger ri-auditato.")
    documents_visual_correct.add_argument("--apply", action="store_true", help="Scrive solo in una directory nuova; senza flag mostra preview.")
    documents_visual_correct.set_defaults(handler=_command_documents_ocr_visual_correction)
    documents_layout_audit = documents_subparsers.add_parser(
        "ocr-layout-audit", help="Audita righe/celle OCR in sola lettura; nessuna attestazione semantica.",
    )
    documents_layout_audit.add_argument("--layout", required=True, help="OcrPageLayout JSON v1.")
    documents_layout_audit.add_argument("--evidence", required=True, help="OcrPageEvidence JSON originale.")
    documents_layout_audit.add_argument("--visual-audit", required=True, help="OcrVisualReviewLedgerAudit JSON v1 completo.")
    documents_layout_audit.set_defaults(handler=_command_documents_ocr_layout_audit)
    documents_dispositions = documents_subparsers.add_parser(
        "ocr-alert-dispositions-audit",
        help="Audita le disposition degli alert OCR; nessuna correzione o autorizzazione review.",
    )
    documents_dispositions.add_argument("--structure", required=True, help="DocumentStructure candidata JSON.")
    documents_dispositions.add_argument("--lexicon-review", required=True, help="OcrDocumentLexiconReview JSON.")
    documents_dispositions.add_argument("--visual-audit", required=True, help="OcrVisualReviewLedgerAudit JSON v1.")
    documents_dispositions.add_argument("--ledger", required=True, help="OcrVisualReviewLedger JSON v1.")
    documents_dispositions.add_argument("--dispositions", required=True, help="OcrLexicalDispositionLedger JSON v1.")
    documents_dispositions.set_defaults(handler=_command_documents_ocr_alert_dispositions)
    documents_ocr_review = documents_subparsers.add_parser(
        "ocr-review", help="Esegue tutti i gate page-level prima di preparare un'eventuale review manuale.",
    )
    documents_ocr_review.add_argument("--image", required=True, help="TIFF originale con frame esplicito nel ledger.")
    documents_ocr_review.add_argument("--evidence", required=True, help="OcrPageEvidence JSON.")
    documents_ocr_review.add_argument("--tesseract-evidence", required=True, help="OcrPageEvidence Tesseract corrente per la stessa pagina.")
    documents_ocr_review.add_argument("--comparison", required=True, help="OcrPageEvidenceComparison diagnostico con path e digest delle due evidence correnti.")
    documents_ocr_review.add_argument("--structure", required=True, help="DocumentStructure candidata JSON.")
    documents_ocr_review.add_argument("--markdown", required=True, help="Markdown derivato deterministico.")
    documents_ocr_review.add_argument("--lexicon-review", required=True, help="OcrDocumentLexiconReview JSON.")
    documents_ocr_review.add_argument("--layout", required=True, help="OcrPageLayout JSON v1.")
    documents_ocr_review.add_argument("--ledger", required=True, help="OcrVisualReviewLedger JSON v1.")
    documents_ocr_review.add_argument("--dispositions", required=True, help="OcrLexicalDispositionLedger JSON v1.")
    documents_ocr_review.set_defaults(handler=_command_documents_ocr_review)
    documents_ocr_scaffold = documents_subparsers.add_parser(
        "ocr-review-scaffold", help="Prepara sidecar OCR incompleti e crop; non inventa letture o struttura."
    )
    documents_ocr_scaffold.add_argument("--image", required=True, help="TIFF originale legato all'evidence.")
    documents_ocr_scaffold.add_argument("--evidence", required=True, help="OcrPageEvidence JSON.")
    documents_ocr_scaffold.add_argument("--tesseract-evidence", required=True, help="OcrPageEvidence Tesseract corrente per la stessa pagina.")
    documents_ocr_scaffold.add_argument("--comparison", required=True, help="Confronto PP-OCR/Tesseract diagnostico con path e digest delle evidence correnti.")
    documents_ocr_scaffold.add_argument("--structure", required=True, help="DocumentStructure JSON candidata.")
    documents_ocr_scaffold.add_argument("--markdown", required=True, help="Markdown candidato, incluso nel manifest tramite hash.")
    documents_ocr_scaffold.add_argument("--lexicon", required=True, help="OcrLanguageLexicon JSON esplicito.")
    documents_ocr_scaffold.add_argument("--glossary", required=True, help="MilitaryGlossary JSON-LD esplicito; entries può essere vuoto.")
    documents_ocr_scaffold.add_argument("--visual-ledger", help="Ledger completo da riusare dopo una correzione; deve passare l'audit sulla candidata corrente.")
    documents_ocr_scaffold.add_argument("--output-dir", required=True, help="Directory nuova per i sidecar e crop.")
    documents_ocr_scaffold.add_argument("--tile-size", type=int, default=1200, help="Lato massimo dei tile TIFF (128..4096).")
    documents_ocr_scaffold.add_argument("--apply", action="store_true", help="Scrive atomicamente; senza flag esegue solo preview.")
    documents_ocr_scaffold.set_defaults(handler=_command_documents_ocr_review_scaffold)
    documents_assessment = documents_subparsers.add_parser(
        "candidate-assessment",
        help="Diagnostica la candidata OCR; non autorizza la richiesta di review umana né l'auto-pass.",
    )
    documents_assessment.add_argument("--structure", required=True, help="DocumentStructure JSON candidato.")
    documents_assessment.add_argument("--markdown", required=True, help="Markdown derivato deterministico della struttura.")
    documents_assessment.add_argument("--evidence", required=True, help="OcrPageEvidence JSON originale.")
    documents_assessment.add_argument("--lexicon-review", required=True, help="Review lessicale legata alla candidata.")
    documents_assessment.add_argument("--output", required=True, help="Nuovo sidecar OcrCandidateAssessment.")
    documents_assessment.add_argument("--apply", action="store_true", help="Scrive il sidecar; senza flag stampa la preview.")
    documents_assessment.set_defaults(handler=_command_documents_candidate_assessment)
    documents_material_error_draft = documents_subparsers.add_parser(
        "ocr-material-error-draft",
        help="Prepara disallineamenti parola per parola per adjudication visuale; non classifica errori materiali.",
    )
    documents_material_error_draft.add_argument("--reference", required=True, help="OcrPageReference human_verified/verified JSON.")
    documents_material_error_draft.add_argument("--evidence", required=True, help="OcrPageEvidence candidata esatta JSON.")
    documents_material_error_draft.add_argument("--structure", required=True, help="DocumentStructure derivata dall'evidence esatta.")
    documents_material_error_draft.add_argument("--image", required=True, help="TIFF originale legato a reference ed evidence.")
    documents_material_error_draft.add_argument("--output", required=True, help="Nuova bozza esterna al repository; nessuna label gold.")
    documents_material_error_draft.add_argument("--apply", action="store_true", help="Scrive la bozza; senza flag esegue preview read-only.")
    documents_material_error_draft.set_defaults(handler=_command_documents_ocr_material_error_draft)
    documents_risk_features = documents_subparsers.add_parser(
        "ocr-risk-features",
        help="Ricalcola feature OCR diagnostiche da assessment e confronto verificati; score non calibrato.",
    )
    for option, description in (
        ("assessment", "OcrCandidateAssessment corrente."),
        ("structure", "DocumentStructure candidata."),
        ("markdown", "Markdown candidato."),
        ("evidence", "Evidence esatta della candidata; deve essere left o right."),
        ("lexicon-review", "Review lessicale corrente."),
        ("comparison", "Confronto evidence con path e hash correnti."),
        ("left", "Evidence sinistra del confronto."),
        ("right", "Evidence destra del confronto."),
        ("image", "TIFF sorgente originale; hash verificato contro tutte le evidence."),
        ("output", "Nuovo OcrRiskFeatureBundle diagnostico."),
    ):
        documents_risk_features.add_argument("--" + option, required=True, help=description)
    documents_risk_features.add_argument("--apply", action="store_true", help="Scrive il nuovo sidecar; default preview.")
    documents_risk_features.set_defaults(handler=_command_documents_ocr_risk_features)
    documents_risk_score = documents_subparsers.add_parser(
        "ocr-risk-score", help="Indice OCR max(perdita copertura, disaccordo), senza cutoff o auto-validazione."
    )
    documents_risk_score.add_argument("--bundle", required=True, help="OcrRiskFeatureBundle v1.1 sorgente.")
    documents_risk_score.add_argument("--output", required=True, help="Nuovo OcrRiskScore diagnostico.")
    documents_risk_score.add_argument("--apply", action="store_true", help="Scrive un sidecar esclusivo e idempotente; default preview.")
    documents_risk_score.set_defaults(handler=_command_documents_ocr_risk_score)
    documents_cohort = documents_subparsers.add_parser(
        "ocr-cohort-preregistration", help="Valida solo manifest pre-OCR e ricevuta esterna; preview senza scritture."
    )
    documents_cohort.add_argument("--manifest", required=True, help="OcrCohortPreregistration JSON v1.0.")
    documents_cohort.add_argument("--output", required=True, help="Report esterno ai repository.")
    documents_cohort.add_argument("--freeze-receipt", help="Ricevuta esterna del digest esatto; obbligatoria per frozen.")
    documents_cohort.add_argument("--apply", action="store_true", help="Scrive un report esclusivo e idempotente.")
    documents_cohort.set_defaults(handler=_command_documents_ocr_cohort_preregistration)
    documents_calibration = documents_subparsers.add_parser(
        "ocr-threshold-calibration", help="Congela cutoff da soli casi calibration adjudicati; default preview."
    )
    documents_calibration.add_argument("--dataset", required=True, help="OcrAutoValidationCalibration JSON v1.0.")
    documents_calibration.add_argument("--output", required=True, help="Nuovo artefatto calibration congelato.")
    documents_calibration.add_argument("--apply", action="store_true", help="Scrive esclusivamente il nuovo artefatto.")
    documents_calibration.set_defaults(handler=_command_documents_ocr_threshold_calibration)
    documents_threshold_audit = documents_subparsers.add_parser(
        "ocr-threshold-audit",
        help="Audita errori materiali <=2%% delle parole reference per pagina e rischio di falsa accettazione <=5%%; non abilita machine_pass.",
    )
    documents_threshold_audit.add_argument("--dataset", required=True, help="OcrAutoValidationHoldout JSON v1.2.")
    documents_threshold_audit.add_argument(
        "--cohort-manifest", required=True,
        help="Manifest preregistrato OcrAutoValidationHoldoutCohort JSON v1.1.",
    )
    documents_threshold_audit.add_argument("--output", required=True, help="Nuovo rapporto OcrAutoValidationThresholdAudit.")
    documents_threshold_audit.add_argument("--apply", action="store_true", help="Scrive il rapporto; senza flag stampa la preview.")
    documents_threshold_audit.set_defaults(handler=_command_documents_ocr_threshold_audit)
    provisional_dataset = documents_subparsers.add_parser(
        "ocr-threshold-provisional-dataset",
        help="Collega le dieci conferme manuali ai file hash-bound del package e crea il dataset del calibratore.",
    )
    provisional_dataset.add_argument("--confirmations", required=True, help="OcrProvisionalThresholdConfirmationForm completato.")
    provisional_dataset.add_argument("--sample-manifest", required=True, help="OcrProvisionalThresholdSample frozen prima della review.")
    provisional_dataset.add_argument("--output", required=True, help="Nuovo OcrProvisionalThresholdDataset JSON.")
    provisional_dataset.add_argument("--apply", action="store_true", help="Scrive il dataset; senza flag esegue preview read-only.")
    provisional_dataset.set_defaults(handler=_command_documents_ocr_threshold_provisional_dataset)
    provisional_calibrate = documents_subparsers.add_parser(
        "ocr-threshold-provisional-calibrate",
        help="Congela il cutoff empirico del pilot operativo preregistrato di esattamente dieci pagine; nessuna garanzia statistica.",
    )
    provisional_calibrate.add_argument("--dataset", required=True, help="OcrProvisionalThresholdDataset JSON v1.0 con dieci verifiche umane.")
    provisional_calibrate.add_argument("--sample-manifest", required=True, help="OcrProvisionalThresholdSample JSON v1.0 congelato prima delle review.")
    provisional_calibrate.add_argument("--output", required=True, help="Nuovo OcrProvisionalThresholdArtifact JSON.")
    provisional_calibrate.add_argument("--apply", action="store_true", help="Scrive l'artifact; senza flag stampa la preview.")
    provisional_calibrate.set_defaults(handler=_command_documents_ocr_threshold_provisional_calibrate)
    provisional_evaluate = documents_subparsers.add_parser(
        "ocr-threshold-provisional-evaluate",
        help="Applica il cutoff empirico scoped; abilita solo auto-validation provisional accepted, senza attestare review umana o fatti archivistici.",
    )
    provisional_evaluate.add_argument("--threshold", required=True, help="OcrProvisionalThresholdArtifact JSON v1.0.")
    provisional_evaluate.add_argument("--score", required=True, help="OcrRiskScore JSON v1.0 prodotto dal CLI.")
    provisional_evaluate.add_argument("--output", required=True, help="Nuovo OcrProvisionalThresholdDecision JSON.")
    provisional_evaluate.add_argument("--apply", action="store_true", help="Scrive la decisione; senza flag stampa la preview.")
    provisional_evaluate.set_defaults(handler=_command_documents_ocr_threshold_provisional_evaluate)
    documents_evidence_compare = documents_subparsers.add_parser(
        "ocr-evidence-compare",
        help="Confronta due evidence OCR compatibili; report diagnostic-only, nessuna correzione o validazione.",
    )
    documents_evidence_compare.add_argument("--left", required=True, help="Prima OcrPageEvidence JSON.")
    documents_evidence_compare.add_argument("--right", required=True, help="Seconda OcrPageEvidence JSON di engine/modello distinto.")
    documents_evidence_compare.add_argument("--output", required=True, help="Percorso del nuovo report JSON.")
    documents_evidence_compare.add_argument("--apply", action="store_true", help="Scrive il report esclusivamente se il file non esiste.")
    documents_evidence_compare.set_defaults(handler=_command_documents_ocr_evidence_compare)
    documents_vlm_evaluate = documents_subparsers.add_parser(
        "vlm-crop-evaluate",
        help="Valuta live una coorte di crop ambigui con reference verificate; diagnostico, senza auto-pass.",
    )
    documents_vlm_evaluate.add_argument("--manifest", required=True, help="OcrVlmCropEvaluationCohort JSON v1.0 esterno al repository.")
    documents_vlm_evaluate.add_argument("--model", required=True, help="Tag vision esplicito presente in Ollama WSL.")
    documents_vlm_evaluate.add_argument("--output", required=True, help="Percorso per il rapporto diagnostico JSON.")
    documents_vlm_evaluate.add_argument("--endpoint", default="http://127.0.0.1:11434", help="Endpoint Ollama loopback; su Windows le richieste passano da WSL/curl.")
    documents_vlm_evaluate.add_argument("--timeout", type=float, default=300.0, help="Timeout secondi per richiesta Ollama (1..600).")
    documents_vlm_evaluate.add_argument("--apply", action="store_true", help="Scrive il rapporto solo se il percorso non esiste; l'inferenza live avviene anche in preview.")
    documents_vlm_evaluate.set_defaults(handler=_command_documents_vlm_crop_evaluate)
    documents_glossary = documents_subparsers.add_parser(
        "glossary-preview",
        help="Ricalcola menzioni candidate con una versione esplicita del glossario; scrive solo con --apply.",
    )
    documents_glossary.add_argument("--structure", required=True, help="File DocumentStructure JSON da annotare.")
    documents_glossary.add_argument("--glossary", required=True, help="Risorsa JSON-LD MilitaryGlossary esplicita.")
    documents_glossary.add_argument("--output", required=True, help="Nuovo output JSON-LD del preview.")
    documents_glossary.add_argument("--apply", action="store_true", help="Scrive il preview; senza flag il comando e' read-only.")
    documents_glossary.set_defaults(handler=_command_documents_glossary_preview)
    documents_glossary_diff = documents_subparsers.add_parser(
        "glossary-diff", help="Confronta due preview glossario senza sovrascrivere revisioni umane."
    )
    documents_glossary_diff.add_argument("--previous", required=True, help="Preview JSON-LD precedente.")
    documents_glossary_diff.add_argument("--current", required=True, help="Preview JSON-LD corrente.")
    documents_glossary_diff.add_argument("--output", help="Output JSON-LD opzionale per il diff.")
    documents_glossary_diff.add_argument("--apply", action="store_true", help="Scrive l'output; senza flag e' read-only.")
    documents_glossary_diff.set_defaults(handler=_command_documents_glossary_diff)

    register_sources_group(
        subparsers,
        online_discover_handler=_command_sources_online_discover,
        online_status_handler=_command_sources_online_status,
        offline_discover_handler=_command_sources_offline_discover,
        offline_status_handler=_command_sources_offline_status,
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
