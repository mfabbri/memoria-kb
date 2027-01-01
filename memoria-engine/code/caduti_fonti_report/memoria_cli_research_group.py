"""CLI registration for Research Control Plane state and safe integration views."""
from __future__ import annotations

import hashlib
import importlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import yaml

from .document_analysis import rcp_view, research_bnf_dispatch, research_state
from .document_analysis.research_integration import (
    build_context_page,
    outcome_reference_tokens,
    outcome_status,
    resolve_registered_resource,
    retrieve_document_context,
    retrieve_profile_context,
    validate_context_proposal,
)
from .document_analysis.research_orchestrator import (
    RUNNER_SOURCES,
    native_runner_executors,
    run_campaign_cycle,
)
from .workspace_resolver import resolve_data_root


def register_research_group(subparsers) -> None:
    research = subparsers.add_parser("research", help="Research Control Plane: stato, preview e integrazione scientifica.")
    commands = research.add_subparsers(dest="research_command", required=True)

    state = commands.add_parser("state", help="Inizializza o ispeziona Research State senza Evidence Store writes.")
    state_commands = state.add_subparsers(dest="state_command", required=True)
    initialize = state_commands.add_parser("init", help="Crea esplicitamente un nuovo ledger Research State.")
    initialize.add_argument("--database", type=Path, required=True)
    initialize.add_argument("--create", action="store_true", required=True)
    initialize.set_defaults(handler=_run)
    preflight = state_commands.add_parser("preflight", help="Controllo read-only, fail-closed del ledger.")
    preflight.add_argument("--database", type=Path)
    preflight.add_argument("--workspace-id")
    preflight.set_defaults(handler=_run)
    audit = state_commands.add_parser("audit", help="Audit read-only di budget, revisioni e checkpoint.")
    audit.add_argument("--database", type=Path)
    audit.add_argument("--mandate-id")
    audit.set_defaults(handler=_run)
    resume = state_commands.add_parser("resume", help="Riprendi da checkpoint senza replay di dispatch.")
    resume.add_argument("--database", type=Path)
    resume.add_argument("--campaign-id")
    resume.set_defaults(handler=_run)
    adopt = state_commands.add_parser("adopt", help="Adotta la prossima campagna legacy verificata nel workspace risolto.")
    adopt.add_argument("--database", type=Path)
    adopt.add_argument("--actor", default="local-operator")
    adopt.add_argument("--confirm-quiescent", action="store_true")
    adopt.set_defaults(handler=_run)
    transition = state_commands.add_parser(
        "transition", help="Importa offline le campagne legacy collegate, preservando consenso e incertezze."
    )
    transition.add_argument("--actor", default="local-operator")
    transition.add_argument("--confirm-quiescent", action="store_true")
    transition.set_defaults(handler=_run)

    cycle = commands.add_parser("cycle", help="Preview o applicazione locale di un ciclo deterministico.")
    cycle.add_argument("--database", type=Path, required=True)
    cycle.add_argument("--campaign-id", required=True)
    cycle.add_argument("--proposals-json", type=Path, required=True)
    cycle.add_argument("--source-registry", type=Path, required=True)
    cycle.add_argument("--apply", action="store_true", help="Persisti le azioni locali e il checkpoint.")
    cycle.set_defaults(handler=_run)

    run = commands.add_parser("run", help="Riprendi, valida e governa un incremento scientifico completo.")
    mandate_input = run.add_mutually_exclusive_group(required=True)
    mandate_input.add_argument("--host-mandate-json", type=Path,
                               help="Mandato originale e interpretazione strutturata prodotti dall'host LLM.")
    mandate_input.add_argument("--prompt", help="Compatibilità legacy per mandati con grammatica esplicita.")
    run.add_argument("--database", type=Path, help="Ledger RCP dal binding workspace verificato.")
    run.add_argument("--campaign-id", help="Opzionale; altrimenti risolve la campagna persistita più recente.")
    run.add_argument("--proposals-json", type=Path,
                     help="Compatibilità: azioni strutturate generate dal ricercatore/LLM dal contesto corrente.")
    run.add_argument("--evaluation-response-json", type=Path,
                     help="Risposta host all'ultima richiesta di valutazione strutturata del motore.")
    run.add_argument("--preview", action="store_true", help="Restituisci contesto e costi senza scrivere o dispatchare.")
    run.add_argument("--max-request-chars", type=int,
                     help="Host con contesto piccolo: vista compatta entro questo numero di caratteri.")
    run.add_argument("--recorded-profile", action="append", default=[], metavar="ID",
                     help="Con --max-request-chars: include i claim registrati di questo profilo (uno per chiamata).")
    run.add_argument("--recorded-field", action="append", default=[], metavar="NAME",
                     help="Con --recorded-profile: solo questi campi del profilo (ripetibile, nomi esatti).")
    run.add_argument("--source-registry", type=Path,
                     default=Path(__file__).resolve().parents[3] / "memoria-sources" / "registry" / "camalanca_fonti.yaml")
    run.set_defaults(handler=_run)

    dispatch_bnf = commands.add_parser(
        "dispatch-bnf", help="Prepara offline o applica una singola ricerca BnF autorizzata via RCP.")
    dispatch_mode = dispatch_bnf.add_mutually_exclusive_group(required=True)
    dispatch_mode.add_argument("--prepare", action="store_true", help="Verifica offline l'autorizzazione persistita.")
    dispatch_mode.add_argument("--apply", action="store_true", help="Prenota una sola richiesta con manifest persistito.")
    dispatch_mode.add_argument("--recover", action="store_true", help="Verifica soltanto un checkpoint e ricevuta precedenti.")
    dispatch_bnf.add_argument("--authorization-manifest", type=Path,
                              help="Manifest di autorizzazione persistito sotto il data root.")
    dispatch_bnf.add_argument("--data-root", type=Path, help="Data root che contiene manifest, ledger e ricevute.")
    dispatch_bnf.add_argument("--database", type=Path, help="Solo per recupero read-only di un ledger precedente.")
    dispatch_bnf.add_argument("--campaign-id", help="Solo per recupero read-only di una campagna precedente.")
    dispatch_bnf.add_argument("--run-dir", type=Path, help="Solo per recupero read-only di una ricevuta precedente.")
    dispatch_bnf.add_argument("--source-registry", type=Path,
                              default=Path(__file__).resolve().parents[3] / "memoria-sources" / "registry" / "camalanca_fonti.yaml")
    dispatch_bnf.set_defaults(handler=_run)

    track_review = commands.add_parser(
        "track-review", help="Riapri una pista in attesa solo davanti a una review umana successiva, già registrata.")
    track_review.add_argument("--database", type=Path)
    track_review.add_argument("--campaign-id", required=True)
    track_review.add_argument("--track-id", required=True)
    track_review.add_argument("--apply", action="store_true")
    track_review.set_defaults(handler=_run)
    track_claims = commands.add_parser(
        "track-claims", help="Anteprima dei claim proposti su una pista; --apply li registra come unreviewed.")
    track_claims.add_argument("--database", type=Path)
    track_claims.add_argument("--campaign-id", required=True)
    track_claims.add_argument("--track-id", required=True)
    track_claims.add_argument("--expected-payload-hash", default="")
    track_claims.add_argument("--apply", action="store_true")
    track_claims.set_defaults(handler=_run)
    context = commands.add_parser("context", help="Leggi contesto scientifico paginato, indipendente dal modello.")
    context.add_argument("--database", type=Path, required=True)
    context.add_argument("--campaign-id", required=True)
    context.add_argument("--offset", type=int, default=0)
    context.add_argument("--limit", type=int, default=20)
    context.set_defaults(handler=_run)
    proposal = commands.add_parser("proposal-check", help="Rifiuta proposte generate da contesto obsoleto.")
    proposal.add_argument("--database", type=Path, required=True)
    proposal.add_argument("--campaign-id", required=True)
    proposal.add_argument("--input", type=Path, required=True)
    proposal.set_defaults(handler=_run)
    resource = commands.add_parser("resource-check", help="Controlla URL soltanto contro regole già nel registry.")
    resource.add_argument("--source-registry", type=Path, required=True)
    resource.add_argument("--source-id", required=True)
    resource.add_argument("--url", required=True)
    resource.set_defaults(handler=_run)
    evidence = commands.add_parser("evidence-context", help="Recupera memoria esistente senza promuovere claim.")
    evidence.add_argument("--database", type=Path, help="Evidence Store già esistente; default dal workspace risolto.")
    evidence_target = evidence.add_mutually_exclusive_group(required=True)
    evidence_target.add_argument("--profile-id")
    evidence_target.add_argument("--source-document-id")
    evidence_target.add_argument("--document-title")
    evidence.add_argument("--offset", type=int, default=0)
    evidence.add_argument("--limit", type=int, default=20)
    evidence.set_defaults(handler=_run)


def _read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value


def _resolved_workspace_binding(root: Path) -> dict | None:
    return research_state.read_workspace_binding(
        root / ".memoria-workspace-binding.json", provider="local", workspace_ref=str(root.resolve()),
    )


def _resolved_database(args, *, evidence: bool = False) -> Path:
    if args.database is not None:
        return args.database
    root = resolve_data_root().path
    binding = _resolved_workspace_binding(root)
    key = "evidence_store_database" if evidence else "research_state_database"
    if binding and isinstance(binding.get(key), str):
        candidate = Path(binding[key]).expanduser().resolve()
        if not candidate.is_relative_to(root.resolve()):
            raise ValueError("Bound database path escapes the resolved data root")
        return candidate
    # Compatibility fallback for workspaces without an external binding.
    return (root / "database" / "evidence.sqlite" if evidence else
            root / "risultati" / "research-state.sqlite")


def _bound_evidence_store(root: Path, database: Path) -> Path:
    """Resolve the same verified local Evidence Store binding used at execution."""
    root = Path(root).resolve()
    binding = _resolved_workspace_binding(root)
    ledger_ref = binding.get("research_state_database") if binding else None
    evidence_ref = binding.get("evidence_store_database") if binding else None
    if not isinstance(ledger_ref, str) or not isinstance(evidence_ref, str):
        raise ValueError("Workspace database binding is missing")
    bound_ledger = Path(ledger_ref).expanduser().resolve()
    evidence_store = Path(evidence_ref).expanduser().resolve()
    requested_ledger = Path(database).expanduser().resolve()
    if (not bound_ledger.is_relative_to(root) or not evidence_store.is_relative_to(root)
            or bound_ledger == evidence_store or requested_ledger != bound_ledger
            or not bound_ledger.is_file() or not evidence_store.is_file()
            or not research_state.workspace_binding_matches(
                bound_ledger, provider="local", workspace_ref=str(root), binding=binding)):
        raise ValueError("Workspace database paths are incoherent or outside the verified binding")
    return evidence_store


def _persisted_authorization_ref(database: Path, mandate_id: str) -> str | None:
    if not Path(database).is_file():
        return None
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT payload_json,status FROM rcp_mandates WHERE mandate_id=?", (mandate_id,)).fetchone()
    if not row or row[1] != "active":
        return None
    value = json.loads(row[0])
    consent = value.get("consent_ref")
    return consent if isinstance(consent, str) and consent.strip() else None


def _prompt_scope(prompt: str) -> tuple[str, int]:
    budget = re.search(r"\bbudget\s*:\s*(\d+)\s+richieste\s+esterne\b", prompt, re.IGNORECASE)
    objective = re.search(r"\bsu\s+([^\.\r\n]+)", prompt, re.IGNORECASE)
    if not budget or not objective:
        raise ValueError("Prompt must name one objective and an explicit external request budget")
    amount = int(budget.group(1))
    name = objective.group(1).strip(" \t,;:")
    if not name or amount < 0 or amount > 10000:
        raise ValueError("Prompt objective or request budget is invalid")
    return name, amount


def _host_mandate_contract(value: object) -> dict:
    """Validate the provider-neutral host interpretation without parsing its prose."""
    if not isinstance(value, dict) or set(value) != {
            "schema_version", "original_mandate", "authorization_ref", "interpretation"}:
        raise ValueError("host_mandate_schema_invalid")
    original = value.get("original_mandate")
    if not isinstance(original, str) or not original.strip() or original != original.strip() \
            or len(original) > 10000 or "\x00" in original:
        raise ValueError("host_mandate_original_invalid")
    if type(value.get("schema_version")) is not int or value["schema_version"] != 1:
        raise ValueError("host_mandate_version_unsupported")
    digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
    if value.get("authorization_ref") != "sha256:" + digest:
        raise ValueError("host_mandate_authorization_reference_mismatch")

    interpretation = value.get("interpretation")
    required = {"objective", "entities", "continuation", "budget", "sources", "source_permissions",
                "restrictions", "expected_results", "stop_conditions"}
    if not isinstance(interpretation, dict) or set(interpretation) != required:
        raise ValueError("host_mandate_interpretation_invalid")
    objective = interpretation.get("objective")
    if not isinstance(objective, str) or not objective.strip() or objective != objective.strip() \
            or len(objective) > 500 or "\x00" in objective:
        raise ValueError("host_mandate_objective_invalid")

    entities = interpretation.get("entities")
    entity_kinds = {"people", "events", "places", "periods"}
    if not isinstance(entities, dict) or set(entities) != entity_kinds:
        raise ValueError("host_mandate_entities_invalid")
    normalized_entities = {}
    for kind in sorted(entity_kinds):
        values = entities[kind]
        if (not isinstance(values, list) or len(values) > 32
                or any(not isinstance(item, str) or not item or item != item.strip()
                       or len(item) > 250 or "\x00" in item for item in values)
                or len(set(values)) != len(values)):
            raise ValueError("host_mandate_entities_invalid")
        normalized_entities[kind] = values

    continuation = interpretation.get("continuation")
    if not isinstance(continuation, dict) or set(continuation) != {"mode", "parent_campaign_id"}:
        raise ValueError("host_mandate_continuation_invalid")
    mode, parent = continuation.get("mode"), continuation.get("parent_campaign_id")
    if (mode == "new" and parent is not None) or (mode == "from_campaign" and
            (not isinstance(parent, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,256}", parent))):
        raise ValueError("host_mandate_continuation_invalid")
    if mode not in {"new", "from_campaign"}:
        raise ValueError("host_mandate_continuation_invalid")

    budget = interpretation.get("budget")
    if not isinstance(budget, dict) or set(budget) != {"status", "max_external_requests"} \
            or budget.get("status") != "explicit":
        raise ValueError("host_mandate_budget_ambiguous")
    maximum = budget.get("max_external_requests")
    if type(maximum) is not int or not 0 <= maximum <= 10000:
        raise ValueError("host_mandate_budget_invalid")

    sources = interpretation.get("sources")
    if (not isinstance(sources, dict) or set(sources) != {"access", "registry_source_ids"}
            or sources.get("access") != "public"):
        raise ValueError("host_mandate_source_scope_invalid")
    source_ids = sources.get("registry_source_ids")
    if (not isinstance(source_ids, list) or len(source_ids) > 100
            or any(not isinstance(item, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,99}", item)
                   for item in source_ids)
            or len(set(source_ids)) != len(source_ids)):
        raise ValueError("host_mandate_source_scope_invalid")

    permissions = interpretation.get("source_permissions")
    if not isinstance(permissions, dict) or set(permissions) != set(source_ids):
        raise ValueError("host_mandate_source_permissions_invalid")
    normalized_permissions = {}
    for source_id in source_ids:
        operations = permissions.get(source_id)
        if (not isinstance(operations, list) or not operations
                or len(set(operations)) != len(operations)
                or any(item not in {"search", "consult", "document_acquisition"}
                       for item in operations)):
            raise ValueError("host_mandate_source_permissions_invalid")
        normalized_permissions[source_id] = sorted(operations)

    normalized_lists = {}
    for field in ("restrictions", "expected_results", "stop_conditions"):
        items = interpretation.get(field)
        if (not isinstance(items, list) or len(items) > 32
                or any(not isinstance(item, str) or not item or item != item.strip()
                       or len(item) > 500 or "\x00" in item for item in items)
                or len(set(items)) != len(items)):
            raise ValueError("host_mandate_" + field + "_invalid")
        normalized_lists[field] = items

    return {"schema_version": 1, "original_mandate": original,
            "authorization_ref": "sha256:" + digest,
            "interpretation": {"objective": objective, "entities": normalized_entities,
                               "continuation": {"mode": mode, "parent_campaign_id": parent},
                               "budget": {"status": "explicit", "max_external_requests": maximum},
                               "sources": {"access": "public", "registry_source_ids": source_ids},
                               "source_permissions": normalized_permissions,
                               **normalized_lists}}


def _host_mandate_scope(contract: dict, *, source_registry: Path, root: Path,
                        binding: dict | None) -> dict:
    """Resolve only public registry capabilities; query wording remains host-generated."""
    try:
        registry = yaml.safe_load(Path(source_registry).read_text(encoding="utf-8-sig"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError("source_registry_unavailable") from exc
    rows = registry.get("sources") if isinstance(registry, dict) else None
    if not isinstance(rows, list):
        raise ValueError("source_registry_invalid")
    by_id = {row.get("id"): row for row in rows if isinstance(row, dict)}
    enabled = registry.get("enabled_sources", [])
    if not isinstance(enabled, list):
        raise ValueError("source_registry_invalid")

    allowed_sources = []
    allowed_runners = ["local-deduplicate", "local-evidence-document"]
    document_sources = []
    query_sources = []
    consultation_sources = []
    search_sources = []
    permissions = contract["interpretation"]["source_permissions"]
    for source_id in contract["interpretation"]["sources"]["registry_source_ids"]:
        source = by_id.get(source_id)
        if not isinstance(source, dict):
            raise ValueError("host_mandate_source_not_registered")
        if "consult" in permissions[source_id] and isinstance(source.get("public_consultation"), dict):
            consultation_sources.append(source_id)
            allowed_runners.append("rcp-public-consult")
            if permissions[source_id] == ["consult"]:
                allowed_sources.append(source_id)
                continue
        if ("search" in permissions[source_id] and isinstance(source.get("rcp_search"), dict)
                and source_id in enabled):
            if "document_acquisition" in permissions[source_id]:
                raise ValueError("host_mandate_source_capability_unavailable")
            # The search itself is public: a login the source asks for its detail pages is never used here.
            search_sources.append(source_id)
            allowed_runners.append("rcp-source-search")
            allowed_sources.append(source_id)
            continue
        runner = next((key for key, binding_item in RUNNER_SOURCES.items()
                       if binding_item[0] == source_id), None)
        if runner is not None:
            _, runner_module, _ = RUNNER_SOURCES[runner]
            # BnF keeps its existing manifest-bound dispatch contract.
            if runner == "bnf-search":
                raise ValueError("host_mandate_bnf_requires_dedicated_authorization")
            if "search" not in permissions[source_id]:
                if permissions[source_id] == ["consult"]:
                    allowed_sources.append(source_id)
                    continue
                raise ValueError("host_mandate_source_capability_unavailable")
            capability = source.get("bibliographic_capabilities", {})
            if (source.get("auth") or not isinstance(capability, dict)
                    or capability.get("search") is not True):
                raise ValueError("host_mandate_source_capability_unavailable")
            if runner_module not in {"bibliographic_campaign", "bibliographic_title_search"}:
                raise ValueError("host_mandate_source_capability_unavailable")
            allowed_runners.append(runner)
            query_sources.append(source_id)
            allowed_sources.append(source_id)
            continue
        supports = source.get("supports", [])
        public_policy = source.get("public_consultation")
        if (source_id not in enabled or not isinstance(public_policy, dict)
                or "document_registration" not in supports or source.get("auth")):
            raise ValueError("host_mandate_source_capability_unavailable")
        if "document_acquisition" not in permissions[source_id]:
            if permissions[source_id] == ["consult"]:
                allowed_sources.append(source_id)
                continue
            raise ValueError("host_mandate_source_capability_unavailable")
        allowed_runners.append("rcp-public-document-acquire")
        document_sources.append(source_id)
        allowed_sources.append(source_id)

    if isinstance(binding, dict):
        evidence_ref = binding.get("evidence_store_database")
        if isinstance(evidence_ref, str) and evidence_ref.strip():
            root = Path(root).expanduser().resolve()
            allowed_runners.extend(["local-corpus-research", "local-corpus-read", "local-claim-propose"])
            memory = {"database": str(Path(evidence_ref).expanduser().resolve()),
                      "workspace_root": str(root),
                      "local_corpus_index": str((root / "derived_indexes" / "ocr-search.sqlite").resolve())}
        else:
            memory = None
    else:
        memory = None
    scope = {"allowed_sources": allowed_sources, "allowed_runners": list(dict.fromkeys(allowed_runners)),
             "document_acquisition_sources": document_sources,
             "consultation_sources": consultation_sources,
             "search_sources": search_sources,
             "host_query_authorization": {"kind": "structured_host_mandate",
                                          "authorization_ref": contract["authorization_ref"],
                                          "source_ids": query_sources}}
    if memory:
        scope["memory"] = memory
    return scope


def _start_campaign_from_persisted_mandate(root: Path, database: Path, *, objective: str,
                                           budget: int, mandate_id: str,
                                           consent_ref: str, scope: dict | None,
                                           parent_campaign_id: str | None = None,
                                           initialize_tracks: bool = True) -> dict:
    """Start or resume one exact mandate without selecting another mandate by similarity."""
    root = Path(root).expanduser().resolve()
    database = Path(database).expanduser().resolve()
    if not database.is_relative_to(root):
        return {"status": "BLOCKED", "blockers": ["research_state_outside_workspace"],
                "dispatch_allowed": False}
    binding = _resolved_workspace_binding(root)
    if not binding or binding.get("research_state_database") is None:
        return {"status": "BLOCKED", "blockers": ["workspace_binding_missing"], "dispatch_allowed": False}
    if Path(binding["research_state_database"]).expanduser().resolve() != database:
        return {"status": "BLOCKED", "blockers": ["workspace_binding_path_conflict"], "dispatch_allowed": False}
    workspace_id = research_state.stable_workspace_id("local", str(root))
    check = research_state.preflight(database, workspace_id=workspace_id)
    if check.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": check.get("blockers", ["research_state_preflight_failed"]),
                "dispatch_allowed": False}
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        mandates = db.execute(
            "SELECT mandate_id,payload_json,budget_limit,status,workspace_id FROM rcp_mandates ORDER BY mandate_id"
        ).fetchall()
        campaigns = db.execute(
            "SELECT campaign_id,mandate_id FROM rcp_campaigns ORDER BY updated_at DESC,campaign_id"
        ).fetchall()
        legacy_adoptions = {row[0] for row in db.execute("SELECT campaign_id FROM rcp_legacy_adoptions")}
    candidates = []
    for candidate_id, payload_json, limit, status, bound_workspace in mandates:
        payload = json.loads(payload_json)
        saved_objective = payload.get("objective_ref", "")
        if (candidate_id == mandate_id and bound_workspace == workspace_id and limit == budget
                and objective == saved_objective
                and payload.get("consent_ref") == consent_ref
                and (scope is None or payload.get("scope") == scope)
                and status in {"active", "paused"}):
            mandate_campaigns = [item[0] for item in campaigns if item[1] == candidate_id]
            if any(campaign_id in legacy_adoptions for campaign_id in mandate_campaigns):
                continue
            campaigns_for_mandate = mandate_campaigns
            candidates.append((candidate_id, payload, status, campaigns_for_mandate))
    if len(candidates) != 1:
        return {"status": "BLOCKED", "blockers": ["persisted_mandate_missing_or_ambiguous"],
                "matching_mandates": len(candidates), "dispatch_allowed": False}
    mandate_id, payload, mandate_status, campaigns_for_mandate = candidates[0]
    if len(campaigns_for_mandate) > 1:
        return {"status": "BLOCKED", "blockers": ["mandate_campaign_ambiguous"],
                "mandate_id": mandate_id, "campaign_count": len(campaigns_for_mandate),
                "dispatch_allowed": False}
    if campaigns_for_mandate:
        return research_state.resume_campaign(database, campaigns_for_mandate[0])
    if mandate_status != "active":
        return {"status": "BLOCKED", "blockers": ["paused_mandate_cannot_start_campaign"],
                "dispatch_allowed": False}
    suffix = hashlib.sha256(mandate_id.encode("utf-8")).hexdigest()[:24]
    campaign_id = "campaign:mandate:" + suffix
    if parent_campaign_id is not None:
        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            parent = db.execute(
                "SELECT c.campaign_id FROM rcp_campaigns c JOIN rcp_mandates m "
                "ON m.mandate_id=c.mandate_id WHERE c.campaign_id=? AND m.workspace_id=?",
                (parent_campaign_id, workspace_id),
            ).fetchone()
        if not parent or parent_campaign_id == campaign_id:
            return {"status": "BLOCKED", "blockers": ["continuation_parent_unavailable"],
                    "dispatch_allowed": False}
    research_state.create_campaign(
        database, campaign_id=campaign_id, mandate_id=mandate_id,
        parent_campaign_id=parent_campaign_id,
        config={"objective_ref": payload["objective_ref"], "mandate_revision": 1,
                "max_requests": budget,
                **({"memory": payload["scope"]["memory"]} if isinstance(payload.get("scope"), dict)
                   and isinstance(payload["scope"].get("memory"), dict) else {}),
                "source": "persisted_mandate_start"}, max_attempts=budget,
    )
    if initialize_tracks:
        for lane, question, gaps, priority in (
            ("primary-catalogue", f"Locate catalogue records for {objective}", ["primary catalogue coverage"], 100),
            ("independent-catalogue", f"Compare independent catalogue evidence for {objective}",
             ["independent source comparison"], 90),
            ("local-reconciliation", f"Reconcile records with local knowledge of {objective}",
             ["local provenance and duplicate check"], 80),
        ):
            research_state.create_track(
                database, track_id=f"track:mandate:{suffix}:{lane}", campaign_id=campaign_id,
                question=question, scope={"objective_ref": objective}, gaps=gaps, priority=priority,
            )
    return research_state.resume_campaign(database, campaign_id)


def _prompt_consent_identity(workspace_id: str, prompt: str) -> tuple[str, str, str]:
    """Bind a prompt consent to one workspace without colliding across workspaces."""
    prompt_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    consent_ref = "user-prompt-sha256:" + prompt_sha
    mandate_sha = hashlib.sha256((workspace_id + "\n" + consent_ref).encode("utf-8")).hexdigest()
    mandate_id = "mandate:workspace-prompt-sha256:" + mandate_sha[:32]
    return prompt_sha, consent_ref, mandate_id


def _prompt_consent_scope(objective: str, prompt: str, *, root: Path | None = None,
                          binding: dict | None = None) -> dict:
    """Record the exact query supplied by this consent; legacy scopes are not inherited."""
    prompt_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    sources = {"open_library": "campaign-run", "google_books": "google-books-search",
               "internet_archive": "archive-title-search"}
    scope = {"allowed_sources": list(sources), "allowed_runners": [*sources.values(),
             "local-deduplicate", "local-evidence-document"],
             "manual_queries": {source_id: [objective] for source_id in sources},
             "consent_provenance": {"kind": "user_prompt", "sha256": prompt_sha}}
    document_source_match = re.search(
        r"^\s*document\s+sources\s*:\s*([a-z0-9_, -]+)\s*$", prompt,
        re.IGNORECASE | re.MULTILINE,
    )
    if document_source_match:
        selected = [item.strip() for item in re.split(r"[,\s]+", document_source_match.group(1)) if item.strip()]
        if not selected or len(selected) != len(set(selected)):
            raise ValueError("Document source authorization must list distinct registry source IDs")
        from .source_consultation import _policies
        policies = _policies()
        if any(source_id not in policies for source_id in selected):
            raise ValueError("Document source authorization includes a source without public consultation policy")
        scope["document_acquisition_sources"] = selected
        scope["allowed_sources"] = list(dict.fromkeys([*scope["allowed_sources"], *selected]))
        scope["allowed_runners"].append("rcp-public-document-acquire")
    evidence_ref = binding.get("evidence_store_database") if isinstance(binding, dict) else None
    if root is not None and isinstance(evidence_ref, str) and evidence_ref.strip():
        workspace_root = Path(root).expanduser().resolve()
        scope["allowed_runners"].append("local-corpus-research")
        scope["memory"] = {"database": str(Path(evidence_ref).expanduser().resolve()),
                           "workspace_root": str(workspace_root),
                           "local_corpus_index": str((workspace_root / "derived_indexes" /
                                                       "ocr-search.sqlite").resolve())}
    return scope


def _ensure_prompt_campaign(root: Path, database: Path, *, objective: str, budget: int,
                            prompt: str) -> dict:
    """Resolve existing persisted consent or register this exact user prompt once."""
    root = Path(root).expanduser().resolve()
    database = Path(database).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    binding = _resolved_workspace_binding(root)
    if binding is not None and Path(str(binding.get("research_state_database", ""))).expanduser().resolve() != database:
        return {"status": "BLOCKED", "blockers": ["workspace_binding_path_conflict"],
                "dispatch_allowed": False}
    database.parent.mkdir(parents=True, exist_ok=True)
    database_new = not database.exists()
    if database_new:
        research_state.initialize(database, create=True)
    if binding is None:
        binding = {"research_state_database": str(database)}
        evidence_default = root / "database" / "evidence.sqlite"
        if evidence_default.is_file():
            binding["evidence_store_database"] = str(evidence_default.resolve())
        research_state.register_workspace(database, provider="local", workspace_ref=str(root), binding=binding)
    workspace_id = research_state.stable_workspace_id("local", str(root))
    check = research_state.preflight(database, workspace_id=workspace_id)
    if check.get("blockers") == ["workspace_binding_missing"]:
        research_state.register_workspace(database, provider="local", workspace_ref=str(root), binding=binding)
        check = research_state.preflight(database, workspace_id=workspace_id)
    if check.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": ["research_state_preflight_failed"],
                "dispatch_allowed": False}
    audit = research_state.audit(database)
    if audit.get("status") not in {"GO", "READY_OFFLINE"}:
        return {"status": "BLOCKED", "blockers": ["research_state_audit_failed"],
                "dispatch_allowed": False}
    prompt_sha, consent_ref, mandate_id = _prompt_consent_identity(workspace_id, prompt)
    scope = _prompt_consent_scope(objective, prompt, root=root, binding=binding)
    # Compatibility with mandates created before workspace binding was added to
    # the deterministic ID. Reuse only the row derived from this exact prompt;
    # _start_campaign_from_persisted_mandate verifies its persisted workspace,
    # objective, consent and budget before it can resume.
    previous_prompt_mandate_id = "mandate:prompt-sha256:" + prompt_sha[:32]
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        previous_prompt_mandate_exists = db.execute(
            "SELECT 1 FROM rcp_mandates WHERE mandate_id=? AND workspace_id=?",
            (previous_prompt_mandate_id, workspace_id),
        ).fetchone()
        current_prompt_mandate_exists = db.execute(
            "SELECT 1 FROM rcp_mandates WHERE mandate_id=? AND workspace_id=?", (mandate_id, workspace_id)
        ).fetchone()
    if previous_prompt_mandate_exists and current_prompt_mandate_exists:
        return {"status": "BLOCKED", "blockers": ["prompt_mandate_identity_ambiguous"],
                "dispatch_allowed": False}
    if previous_prompt_mandate_exists:
        return _start_campaign_from_persisted_mandate(
            root, database, objective=objective, budget=budget,
            mandate_id=previous_prompt_mandate_id, consent_ref=consent_ref, scope=None,
        )
    if current_prompt_mandate_exists:
        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            stored_scope_row = db.execute(
                "SELECT payload_json FROM rcp_mandates WHERE mandate_id=? AND workspace_id=?",
                (mandate_id, workspace_id),
            ).fetchone()
        if stored_scope_row:
            try:
                stored_scope = json.loads(stored_scope_row[0]).get("scope")
                if isinstance(stored_scope, dict):
                    scope = stored_scope
            except (TypeError, ValueError, json.JSONDecodeError):
                return {"status": "BLOCKED", "blockers": ["persisted_mandate_scope_invalid"],
                        "dispatch_allowed": False}
    registered = research_state.create_mandate(
        database, mandate_id=mandate_id, workspace_id=workspace_id,
        objective_ref=objective, consent_ref=consent_ref,
        scope=scope,
        budget_limit=budget,
        actor="research-run-user-prompt",
    )
    if registered.get("status") not in {"created", "already_registered"}:
        return {"status": "BLOCKED", "blockers": ["prompt_consent_registration_failed"],
                "dispatch_allowed": False}
    return _start_campaign_from_persisted_mandate(
        root, database, objective=objective, budget=budget,
        mandate_id=mandate_id, consent_ref=consent_ref, scope=scope,
    )


def _ensure_host_mandate_campaign(root: Path, database: Path, *, contract: dict,
                                  source_registry: Path) -> dict:
    """Persist one exact host interpretation and resume only that mandate."""
    root = Path(root).expanduser().resolve()
    database = Path(database).expanduser().resolve()
    if not database.is_relative_to(root):
        return {"status": "BLOCKED", "blockers": ["research_state_outside_workspace"],
                "dispatch_allowed": False}
    requested_continuation = contract["interpretation"]["continuation"]
    if requested_continuation["mode"] == "from_campaign" and not database.is_file():
        return {"status": "BLOCKED", "blockers": ["continuation_parent_unavailable"],
                "dispatch_allowed": False}
    root.mkdir(parents=True, exist_ok=True)
    database.parent.mkdir(parents=True, exist_ok=True)
    binding = _resolved_workspace_binding(root)
    if binding is None:
        binding = {"research_state_database": str(database)}
        evidence_default = root / "database" / "evidence.sqlite"
        if evidence_default.is_file():
            binding["evidence_store_database"] = str(evidence_default.resolve())
        research_state.initialize(database, create=not database.exists())
        research_state.register_workspace(database, provider="local", workspace_ref=str(root), binding=binding)
    elif Path(str(binding.get("research_state_database", ""))).expanduser().resolve() != database:
        return {"status": "BLOCKED", "blockers": ["workspace_binding_path_conflict"],
                "dispatch_allowed": False}
    elif not database.exists():
        return {"status": "BLOCKED", "blockers": ["research_state_database_unavailable"],
                "dispatch_allowed": False}
    workspace_id = research_state.stable_workspace_id("local", str(root))
    check = research_state.preflight(database, workspace_id=workspace_id)
    if check.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": check.get("blockers", ["research_state_preflight_failed"]),
                "dispatch_allowed": False}
    audit = research_state.audit(database)
    if audit.get("status") not in {"GO", "READY_OFFLINE"}:
        return {"status": "BLOCKED", "blockers": ["research_state_audit_failed"],
                "dispatch_allowed": False}

    objective = contract["interpretation"]["objective"]
    budget = contract["interpretation"]["budget"]["max_external_requests"]
    scope = _host_mandate_scope(contract, source_registry=source_registry, root=root, binding=binding)
    prompt_sha, consent_ref, mandate_id = _prompt_consent_identity(workspace_id,
                                                                   contract["original_mandate"])
    if contract["authorization_ref"] != "sha256:" + prompt_sha:
        return {"status": "BLOCKED", "blockers": ["host_mandate_authorization_reference_mismatch"],
                "dispatch_allowed": False}
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT payload_json,workspace_id FROM rcp_mandates WHERE mandate_id=?",
                         (mandate_id,)).fetchone()
    if row:
        try:
            persisted = json.loads(row[0])
        except (TypeError, ValueError, json.JSONDecodeError):
            return {"status": "BLOCKED", "blockers": ["persisted_host_mandate_invalid"],
                    "dispatch_allowed": False}
        if (row[1] != workspace_id or persisted.get("host_contract") != contract
                or persisted.get("scope") != scope or persisted.get("budget_limit") != budget
                or persisted.get("consent_ref") != consent_ref):
            return {"status": "BLOCKED", "blockers": ["host_mandate_identity_conflict"],
                    "mandate_id": mandate_id, "dispatch_allowed": False}
    continuation = contract["interpretation"]["continuation"]
    if continuation["mode"] == "from_campaign":
        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            parent = db.execute(
                "SELECT c.campaign_id FROM rcp_campaigns c JOIN rcp_mandates m "
                "ON m.mandate_id=c.mandate_id WHERE c.campaign_id=? AND m.workspace_id=?",
                (continuation["parent_campaign_id"], workspace_id),
            ).fetchone()
        if not parent:
            return {"status": "BLOCKED", "blockers": ["continuation_parent_unavailable"],
                    "dispatch_allowed": False}
    registered = research_state.create_mandate(
        database, mandate_id=mandate_id, workspace_id=workspace_id,
        objective_ref=objective, consent_ref=consent_ref, scope=scope,
        budget_limit=budget, actor="research-run-host-llm", host_contract=contract,
    )
    if registered.get("status") not in {"created", "already_registered"}:
        return {"status": "BLOCKED", "blockers": ["host_mandate_registration_failed"],
                "dispatch_allowed": False}
    resumed = _start_campaign_from_persisted_mandate(
        root, database, objective=objective, budget=budget, mandate_id=mandate_id,
        consent_ref=consent_ref, scope=scope,
        parent_campaign_id=(continuation["parent_campaign_id"]
                            if continuation["mode"] == "from_campaign" else None),
        initialize_tracks=False,
    )
    return resumed


def _campaign_has_host_contract(database: Path, campaign_id: str) -> bool:
    """Detect host-bound campaigns before legacy preview or resume can inspect them."""
    if not Path(database).is_file():
        return False
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute(
            "SELECT m.payload_json FROM rcp_campaigns c JOIN rcp_mandates m "
            "ON m.mandate_id=c.mandate_id WHERE c.campaign_id=?", (campaign_id,),
        ).fetchone()
    try:
        return isinstance(json.loads(row[0]).get("host_contract"), dict) if row else False
    except (TypeError, ValueError, json.JSONDecodeError):
        return True


def _continuation_context(database: Path, campaign_id: str, child_context_sha256: str) -> tuple[dict | None, str]:
    """Bind a child evaluation to a read-only snapshot of its predecessor's context."""
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT parent_campaign_id FROM rcp_campaigns WHERE campaign_id=?",
                         (campaign_id,)).fetchone()
    parent_id = row[0] if row else None
    if not parent_id:
        return None, child_context_sha256
    parent_page = _complete_context(Path(database), parent_id)
    if parent_page is None:
        return {"campaign_id": parent_id, "status": "BLOCKED"}, ""
    snapshot = {"campaign_id": parent_id, "context_sha256": parent_page["context_sha256"],
                "tracks": [item for item in parent_page["items"] if item.get("kind") == "track"],
                "actions": [item for item in parent_page["items"] if item.get("kind") == "action"],
                "previous_increment": parent_page.get("previous_increment"),
                "earlier_outcomes": parent_page.get("earlier_outcomes", [])}
    material = json.dumps({"child": child_context_sha256, "parent": snapshot},
                          ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    combined = hashlib.sha256(material.encode("utf-8")).hexdigest()
    return snapshot, combined


def _action_payloads(scope: dict) -> dict:
    """Describe how the host reads text; capability always equals the runner name."""
    described = {
        "local-corpus-research": {"payload": {"goal": "string", "variants": "0..4 strings", "limit": "1..20"},
                                  "returns": "hits with document_id, page_id and text"},
        "local-corpus-read": {"payload": {"document_id": "from a corpus hit", "page_id": "optional",
                                          "offset": "optional page position", "limit": "1..5",
                                          "char_offset": "optional, to continue a long text"},
                              "returns": "page texts of one document, in order"},
        "rcp-public-document-acquire": {"payload": {"source_id": "one of authorized_document_sources",
                                                    "url": "HTTPS URL inside that source policy",
                                                    "title": "string"},
                                        "returns": "registers and indexes the page; costs 1 request. Then read it "
                                                   "with local-corpus-read and propose claims on the same track"},
        "local-claim-propose": {"payload": {"claims": "1..8 of {profile_id, field, value, document_id, page_id, "
                                                      "quote, optional note}; quote copied from that page, "
                                                      "profile_id exactly as in recorded_evidence. For a person, "
                                                      "place or event not recorded, replace profile_id with "
                                                      "new_entity {kind: person|place|event, name as written on "
                                                      "the page}"},
                                "returns": "checked unreviewed claims, not yet stored; the track then waits for "
                                           "human review, so propose after reading"},
        "rcp-public-consult": {"payload": {"source_id": "one of consultation_sources",
                                           "url": "HTTPS URL inside that source policy",
                                           "pdf_terms": "optional, PDF only"},
                               "returns": "page text and further allowed links; costs 1 request. A URL already "
                                          "tried in this campaign returns the recorded result at no cost"},
    }
    described["rcp-source-search"] = {
        "payload": {"source_id": "one of search_sources", "fields": "object with that source's field names"},
        "returns": "candidate links, unreviewed, not evidence and not an identification; costs 1 request. The "
                   "same fields on the same source return the recorded result at no cost"}
    result = {name: value for name, value in described.items() if name in scope.get("allowed_runners", [])}
    if "rcp-source-search" in result:
        registry = Path(__file__).resolve().parents[3] / "memoria-sources/registry/camalanca_fonti.yaml"
        rows = yaml.safe_load(registry.read_text(encoding="utf-8-sig"))["sources"]
        result["rcp-source-search"]["search_sources"] = {
            row["id"]: {key: row["rcp_search"][key] for key in ("fields", "name_fields")}
            for row in rows if row["id"] in scope.get("search_sources", [])}
    if "rcp-public-consult" in result:
        registry = Path(__file__).resolve().parents[3] / "memoria-sources/registry/camalanca_fonti.yaml"
        rows = yaml.safe_load(registry.read_text(encoding="utf-8-sig"))["sources"]
        result["rcp-public-consult"]["consultation_sources"] = {
            row["id"]: {key: row["public_consultation"].get(key, [])
                        for key in ("url_prefixes", "exact_urls")}
            for row in rows if row["id"] in scope.get("consultation_sources", [])}
    return result


def _workspace_evidence_store() -> Path | None:
    workspace_root = resolve_data_root().path.resolve()
    binding = _resolved_workspace_binding(workspace_root)
    reference = binding.get("evidence_store_database") if binding else None
    path = Path(reference).expanduser().resolve() if isinstance(reference, str) else None
    return path if path and path.is_relative_to(workspace_root) and path.is_file() else None


def _recorded_profile_blocker(args) -> str | None:
    """Exact IDs only: an unknown one is refused without suggesting similar ones."""
    if not args.recorded_profile:
        return "recorded_field_requires_recorded_profile" if args.recorded_field else None
    if args.max_request_chars is None:
        return "recorded_profile_requires_max_request_chars"
    # Several profiles share too little room and would lose whole fields: one at a time.
    if len(set(args.recorded_profile)) > 1:
        return "recorded_profile_single_only"
    from .document_analysis.research_import import retrieve_recorded_claims
    path = _workspace_evidence_store()
    recorded = retrieve_recorded_claims(database=path) if path else None
    known = {profile["profile_id"]: {field["field"] for field in profile["fields"]}
             for profile in (recorded or {}).get("profiles", [])}
    if not set(args.recorded_profile) <= set(known):
        return "recorded_profile_unknown"
    return None if set(args.recorded_field) <= known[args.recorded_profile[0]] else "recorded_field_unknown"


def _evaluation_request(database: Path, campaign_id: str, objective: str) -> dict:
    context = build_context_page(database, campaign_id, offset=0, limit=100)
    if context.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": context.get("blockers", ["context_unavailable"]),
                "dispatch_allowed": False}
    tracks = [item for item in context["items"] if item.get("kind") == "track"]
    actions = [item for item in context["items"] if item.get("kind") == "action"]
    mandate = research_state.audit(database, context["mandate_id"])["mandates"][0]
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        mandate_payload = db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id=?",
                                     (context["mandate_id"],)).fetchone()
    persisted_mandate = json.loads(mandate_payload[0]) if mandate_payload else {}
    scope = persisted_mandate.get("scope", {})
    host_contract = persisted_mandate.get("host_contract")
    continuation_context, evaluation_context_sha256 = _continuation_context(
        database, campaign_id, context["context_sha256"],
    )
    if continuation_context and continuation_context.get("status") == "BLOCKED":
        return {"status": "BLOCKED", "blockers": ["continuation_context_unavailable"],
                "dispatch_allowed": False}
    prior_knowledge = recorded_evidence = None
    evidence_path = _workspace_evidence_store()
    if evidence_path:
        from .document_analysis.research_import import retrieve_recorded_claims
        from .document_analysis.research_integration import retrieve_document_context
        recorded_evidence = retrieve_recorded_claims(database=evidence_path)
        retrieved = retrieve_document_context(evidence_path, title_query=objective)
        if retrieved.get("status") == "READY":
            source_document = retrieved["source_document"]
            prior_knowledge = {"source_document_id": retrieved["source_document_id"],
                               "source_id": source_document.get("source_id"),
                               "title": source_document.get("title"),
                               "content_hash": source_document.get("content_hash"),
                               "linked_record_count": retrieved.get("linked_record_count", 0),
                               "linked_records": retrieved.get("linked_records", [])}
    minimal_context = {"objective": objective, "budget_remaining": mandate["budget_remaining"],
                       "tracks": tracks, "previous_increment": context["previous_increment"],
                       "earlier_outcomes": context["earlier_outcomes"],
                       "actions": actions,
                       "authorized_sources": scope.get("allowed_sources", []),
                       "authorized_runners": scope.get("allowed_runners", []),
                       "authorized_document_sources": scope.get("document_acquisition_sources", []),
                       "authorized_queries": scope.get("manual_queries", {}),
                       "action_payloads": _action_payloads(scope),
                       "query_authorization": scope.get("host_query_authorization"),
                       "host_mandate": host_contract,
                       "continuation_context": continuation_context,
                       "prior_knowledge": prior_knowledge,
                       "recorded_evidence": recorded_evidence}
    return {"status": "EVALUATION_REQUIRED", "campaign_id": campaign_id,
            "mandate_id": context["mandate_id"], "context_sha256": evaluation_context_sha256,
            "evaluation_request": {"schema_version": 1,
                                   "task": "select_next_scientific_increment",
                                   "context_sha256": evaluation_context_sha256,
                                   "context": minimal_context,
                                   "response_schema": {"schema_version": 1,
                                                       "base_context_sha256": "exact context_sha256",
                                                       "decision": "continue|suspend|stop", "rationale": "string",
                                                       "suspension_reason_code":
                                                       "human_review_pending|external_blocker|host_uncertainty (required for suspend)",
                                                       "track_proposals": [{"question": "string",
                                                                            "gaps": ["string"],
                                                                            "priority": "integer 0..1000",
                                                                            "rationale": "string",
                                                                            "evidence_refs": ["persisted reference"]}],
                                                       "track_assessments": [{"track_id": "persisted track ID",
                                                                              "disposition": "resolved|exhausted|blocked",
                                                                              "rationale": "string",
                                                                              "resource_refs": ["considered source/query/action"],
                                                                              "evidence_refs": ["persisted reference"]}],
                                                       "actions": [{"track_id": "persisted track ID",
                                                                    "capability": "authorized capability",
                                                                    "runner": "authorized runner",
                                                                    "payload": "native runner payload",
                                                                    "reason": "scientific rationale",
                                                                    "priority": "integer",
                                                                    "expected_gain": "number 0..1"}]}},
            "dispatch_allowed": False}


def _validated_track_proposals(value: object) -> list[dict]:
    if not isinstance(value, list) or len(value) > 8:
        raise ValueError("track_proposals must be a list of at most eight tracks")
    result = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {
                "question", "gaps", "priority", "rationale", "evidence_refs"}:
            raise ValueError("track proposal fields are invalid")
        question, rationale = item.get("question"), item.get("rationale")
        gaps, refs, priority = item.get("gaps"), item.get("evidence_refs"), item.get("priority")
        if (not isinstance(question, str) or not question.strip() or len(question) > 500
                or not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 2000
                or type(priority) is not int or not 0 <= priority <= 1000
                or not isinstance(gaps, list) or not 1 <= len(gaps) <= 8
                or any(not isinstance(value, str) or not value.strip() or len(value) > 250 for value in gaps)
                or len({value.strip() for value in gaps}) != len(gaps)
                or not isinstance(refs, list) or len(refs) > 20
                or any(not isinstance(value, str) or not value.strip() or len(value) > 512 for value in refs)
                or len({value.strip() for value in refs}) != len(refs)):
            raise ValueError("track proposal values are invalid")
        result.append({"question": question.strip(), "gaps": [value.strip() for value in gaps],
                       "priority": priority, "rationale": rationale.strip(),
                       "evidence_refs": [value.strip() for value in refs]})
    return result


def _persist_track_proposals(database: Path, campaign_id: str, objective: str,
                             context_sha256: str, expected_version: int,
                             proposals: list[dict]) -> dict:
    tracks = []
    for proposal in proposals:
        identity = {"campaign_id": campaign_id, "question": proposal["question"],
                    "gaps": proposal["gaps"], "priority": proposal["priority"],
                    "rationale": proposal["rationale"], "evidence_refs": proposal["evidence_refs"]}
        suffix = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False,
                                            separators=(",", ":")).encode("utf-8")).hexdigest()[:24]
        track_id = campaign_id + ":host:" + suffix
        scope = {"objective_ref": objective, "host_rationale": proposal["rationale"],
                 "evidence_refs": proposal["evidence_refs"]}
        tracks.append({"track_id": track_id, "question": proposal["question"], "scope": scope,
                       "gaps": proposal["gaps"], "priority": proposal["priority"],
                       "evidence_refs": proposal["evidence_refs"]})
    state = research_state.resume_campaign(database, campaign_id)
    audit = research_state.audit(database, state["mandate_id"])
    mandate = next(item for item in audit["mandates"] if item["mandate_id"] == state["mandate_id"])
    persisted = research_state.create_tracks_checkpoint(
        database, campaign_id,
        [{key: value for key, value in item.items() if key != "evidence_refs"} for item in tracks],
        {"increment_kind": "host_track_proposals", "base_context_sha256": context_sha256,
         "tracks": [{key: value for key, value in item.items() if key != "scope"} for item in tracks],
         "budget_used": mandate["budget_used"], "budget_remaining": mandate["budget_remaining"],
         "network_used": False, "claim_promotion": False, "canonical_write_allowed": False},
        expected_version=expected_version,
    )
    return {"tracks": [{key: value for key, value in item.items() if key != "scope"}
                        | {"status": persisted["tracks"][index]["status"]}
                        for index, item in enumerate(tracks)],
            "idempotent": not any(item["status"] == "open" for item in persisted["tracks"]),
            "checkpoint_version": persisted["checkpoint_version"]}


def _complete_context(database: Path, campaign_id: str) -> dict | None:
    first = build_context_page(database, campaign_id, offset=0, limit=100)
    if first.get("status") != "READY":
        return None
    items = list(first.get("items", []))
    offset = first.get("next_offset")
    while offset is not None:
        page = build_context_page(database, campaign_id, offset=offset, limit=100)
        if (page.get("status") != "READY"
                or page.get("context_sha256") != first.get("context_sha256")
                or page.get("offset") != offset):
            return None
        items.extend(page.get("items", []))
        offset = page.get("next_offset")
    return {**first, "items": items, "next_offset": None}


def _persisted_track_outcomes(context: dict, track_id: str) -> list[dict]:
    previous = context.get("previous_increment")
    outcomes = previous.get("outcomes") if isinstance(previous, dict) else None
    return [item for item in outcomes if isinstance(item, dict) and item.get("track_id") == track_id]


def _validated_track_assessments(context: dict, value: object) -> list[dict] | None:
    if not isinstance(value, list):
        return None
    tracks = {item["track_id"]: item for item in context.get("items", [])
              if item.get("kind") == "track" and isinstance(item.get("track_id"), str)}
    if not tracks or len(value) != len(tracks):
        return None
    assessments = {}
    terminal_actions = {"SUCCEEDED", "NO_RESULT", "FAILED", "DENIED", "INDETERMINATE", "SKIPPED"}
    active_actions = [item for item in context.get("items", [])
                      if item.get("kind") == "action" and item.get("status") not in terminal_actions]
    if active_actions or context.get("pending_reconciliation"):
        return None
    for item in value:
        if not isinstance(item, dict) or set(item) != {
                "track_id", "disposition", "rationale", "resource_refs", "evidence_refs"}:
            return None
        track_id, disposition = item.get("track_id"), item.get("disposition")
        rationale, resources, evidence = item.get("rationale"), item.get("resource_refs"), item.get("evidence_refs")
        if (track_id not in tracks or track_id in assessments
                or tracks[track_id].get("status") == "awaiting_review"
                or disposition not in {"resolved", "exhausted", "blocked"}
                or not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 2000
                or not isinstance(resources, list) or any(not isinstance(ref, str) or not ref.strip()
                                                          or len(ref) > 512 for ref in resources)
                or not isinstance(evidence, list) or any(not isinstance(ref, str) or not ref.strip()
                                                         or len(ref) > 512 for ref in evidence)
                or disposition in {"resolved", "exhausted"} and not resources):
            return None
        outcomes = _persisted_track_outcomes(context, track_id)
        earlier = [entry for entry in context.get("earlier_outcomes", []) if entry.get("track_id") == track_id]
        outcomes = [*outcomes, *earlier]
        statuses = {outcome_status(outcome) for outcome in outcomes}
        persisted_refs = set()
        action_ids = {action.get("action_id") for action in context.get("items", [])
                      if action.get("kind") == "action" and action.get("track_id") == track_id
                      and isinstance(action.get("action_id"), str)}
        for outcome in outcomes:
            action_id = outcome.get("action_id")
            if isinstance(action_id, str) and action_id in action_ids:
                persisted_refs.add("action:" + action_id)
            persisted_refs.update(outcome_reference_tokens(outcome))
        for entry in earlier:
            persisted_refs.update(entry["refs"])
        if (not resources or any(ref not in persisted_refs for ref in resources)
                or any(ref not in persisted_refs for ref in evidence)):
            return None
        # An action justifies `exhausted` or `blocked` only with its own outcome, not another one's.
        # Likewise `resolved` needs a result returned by an outcome that succeeded, not by a failed one.
        cited: set[str] = set()
        returned: set[str] = set()
        for outcome in outcomes:
            if "action:" + str(outcome.get("action_id")) in resources:
                cited.add(outcome_status(outcome))
            if outcome_status(outcome) in {"SUCCEEDED", "ALREADY_ACQUIRED", "ALREADY_TERMINAL"}:
                returned |= outcome_reference_tokens(outcome) | set(outcome.get("refs", []))
        successful = bool(statuses & {"SUCCEEDED", "ALREADY_ACQUIRED", "ALREADY_TERMINAL"})
        no_result = "NO_RESULT" in cited
        blocked = bool(cited & {"BLOCKED", "FAILED", "DENIED", "INDETERMINATE", "SKIPPED",
                                   "BUDGET_EXHAUSTED"})
        if (disposition == "resolved" and (not successful or not any(
                ref in returned and ref.startswith(("candidate:", "record:", "resource:", "source-document:"))
                for ref in resources))
                or disposition == "exhausted" and not no_result
                or disposition == "blocked" and not blocked):
            return None
        assessments[track_id] = {"track_id": track_id, "disposition": disposition,
                                 "rationale": rationale.strip(), "resource_refs": resources,
                                 "evidence_refs": evidence}
    return [assessments[key] for key in sorted(assessments)]


def _run_prompt(args) -> dict:
    host_contract = None
    host_contract_mode = getattr(args, "host_mandate_json", None) is not None
    if host_contract_mode:
        try:
            host_contract = _host_mandate_contract(_read_json(args.host_mandate_json))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            reason = str(exc) if str(exc).startswith("host_mandate_") else "host_mandate_input_invalid"
            return {"status": "BLOCKED", "blockers": [reason], "dispatch_allowed": False}
        objective = host_contract["interpretation"]["objective"]
        requested_budget = host_contract["interpretation"]["budget"]["max_external_requests"]
        if args.proposals_json:
            return {"status": "BLOCKED", "blockers": ["host_contract_requires_evaluation_response"],
                    "dispatch_allowed": False}
    else:
        objective, requested_budget = _prompt_scope(args.prompt)
    root = resolve_data_root().path.resolve()
    database = _resolved_database(args)
    campaign_id = args.campaign_id
    if (not host_contract_mode and campaign_id
            and _campaign_has_host_contract(Path(database), campaign_id)):
        return {"status": "BLOCKED", "blockers": ["host_campaign_requires_versioned_contract"],
                "dispatch_allowed": False}
    if host_contract_mode and campaign_id:
        workspace_id = research_state.stable_workspace_id("local", str(root))
        _, _, mandate_id = _prompt_consent_identity(workspace_id, host_contract["original_mandate"])
        expected_campaign = "campaign:mandate:" + hashlib.sha256(mandate_id.encode("utf-8")).hexdigest()[:24]
        if campaign_id != expected_campaign:
            return {"status": "BLOCKED", "blockers": ["campaign_not_bound_to_host_mandate"],
                    "dispatch_allowed": False}
    if host_contract_mode and args.preview:
        return {"status": "PREVIEW", "preview": True, "writes": False,
                "evaluation_request": {"schema_version": 1,
                                       "task": "select_initial_scientific_tracks",
                                       "context": {"host_mandate": host_contract,
                                                   "budget_requested": requested_budget,
                                                   "authorized_sources": host_contract["interpretation"]["sources"]},
                                       "dispatch_allowed": False},
                "dispatch_allowed": False}
    if args.preview:
        if campaign_id and Path(database).is_file():
            state = research_state.resume_campaign(database, campaign_id)
            if state.get("status") == "BLOCKED":
                return state
            request = _evaluation_request(database, campaign_id, objective)
            return {**request, "preview": True, "writes": False, "dispatch_allowed": False}
        return {"status": "PREVIEW", "preview": True, "writes": False,
                "evaluation_request": {"task": "select_initial_scientific_tracks",
                                       "context": {"objective": objective,
                                                   "budget_requested": requested_budget},
                                       "dispatch_allowed": False},
                "dispatch_allowed": False}
    if campaign_id and Path(database).is_file():
        with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
            adopted = db.execute("SELECT 1 FROM rcp_legacy_adoptions WHERE campaign_id=?", (campaign_id,)).fetchone()
        if adopted:
            return {"status": "BLOCKED", "blockers": ["legacy_adopted_campaign_not_resumable"],
                    "dispatch_allowed": False}
    if host_contract_mode:
        resumed = _ensure_host_mandate_campaign(
            root, database, contract=host_contract, source_registry=args.source_registry,
        )
        if campaign_id and resumed.get("campaign_id") != campaign_id:
            return {"status": "BLOCKED", "blockers": ["campaign_not_bound_to_host_mandate"],
                    "dispatch_allowed": False}
    else:
        resumed = (research_state.resume_campaign(database, campaign_id) if campaign_id else
                   _ensure_prompt_campaign(root, database, objective=objective,
                                           budget=requested_budget, prompt=args.prompt))
    if resumed.get("status") == "BLOCKED" or resumed.get("blockers"):
        return {"status": "BLOCKED", "blockers": resumed.get("blockers", ["campaign_unavailable"]),
                "dispatch_allowed": False}
    campaign_id = resumed["campaign_id"]
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        adopted = db.execute("SELECT 1 FROM rcp_legacy_adoptions WHERE campaign_id=?", (campaign_id,)).fetchone()
    if adopted:
        return {"status": "BLOCKED", "blockers": ["legacy_adopted_campaign_not_resumable"],
                "dispatch_allowed": False}
    checkpoint = resumed.get("checkpoint")
    persisted_stop = checkpoint.get("payload", {}).get("stop_condition") if isinstance(checkpoint, dict) else None
    if isinstance(persisted_stop, dict):
        return {"status": "STOPPED", "campaign_id": campaign_id,
                "stop_condition": persisted_stop, "stop_reason": persisted_stop.get("reason"),
                "dispatch_allowed": False}
    audit = research_state.audit(database, resumed["mandate_id"])
    mandate = next((item for item in audit.get("mandates", [])
                    if item.get("mandate_id") == resumed["mandate_id"]), None)
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        mandate_row = db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id=?",
                                 (resumed["mandate_id"],)).fetchone()
    saved_payload = json.loads(mandate_row[0]) if mandate_row else {}
    saved_objective = saved_payload.get("objective_ref", "")
    host_mandate_mismatch = (host_contract_mode and
                             saved_payload.get("host_contract") != host_contract)
    legacy_mandate_mismatch = (not host_contract_mode and
                               objective.casefold() not in str(saved_objective).casefold())
    if not mandate or mandate.get("budget_limit") != requested_budget or host_mandate_mismatch \
            or legacy_mandate_mismatch:
        return {"status": "BLOCKED", "blockers": ["prompt_mandate_mismatch"],
                "persisted_budget": mandate.get("budget_limit") if mandate else None,
                "requested_budget": requested_budget, "dispatch_allowed": False}
    if args.proposals_json and args.evaluation_response_json:
        return {"status": "BLOCKED", "blockers": ["multiple_evaluation_responses"],
                "dispatch_allowed": False}
    if not args.proposals_json and not args.evaluation_response_json:
        return _evaluation_request(database, campaign_id, objective)

    response = _read_json(args.evaluation_response_json or args.proposals_json)
    legacy_proposal_file = bool(args.proposals_json and not args.evaluation_response_json)
    if host_contract_mode and (legacy_proposal_file or response.get("schema_version") != 1):
        return {"status": "BLOCKED", "blockers": ["host_evaluation_response_version_invalid"],
                "dispatch_allowed": False}
    if host_contract_mode and (
            not {"schema_version", "base_context_sha256", "decision", "rationale", "actions"}.issubset(response)
            or not set(response).issubset({"schema_version", "base_context_sha256", "decision", "rationale",
                                           "actions", "track_proposals", "track_assessments",
                                           "suspension_reason_code"})):
        return {"status": "BLOCKED", "blockers": ["host_evaluation_response_schema_invalid"],
                "dispatch_allowed": False}
    actions = response.get("actions")
    raw_track_proposals = response.get("track_proposals", [])
    raw_track_assessments = response.get("track_assessments", [])
    decision = response.get("decision", "continue")
    rationale = response.get("rationale", "")
    base_context_sha256 = response.get("base_context_sha256")
    if not isinstance(actions, list) or decision not in {"continue", "suspend", "stop"}:
        return {"status": "BLOCKED", "blockers": ["structured_evaluation_response_invalid"],
                "dispatch_allowed": False}
    if decision in {"suspend", "stop"} and (
            actions or raw_track_proposals or not isinstance(rationale, str) or not rationale.strip()):
        return {"status": "BLOCKED", "blockers": ["motivated_stop_condition_required"],
                "dispatch_allowed": False}
    suspension_reason_code = response.get("suspension_reason_code")
    if host_contract_mode and ((decision == "suspend" and suspension_reason_code not in {
            "human_review_pending", "external_blocker", "host_uncertainty"})
            or (decision != "suspend" and suspension_reason_code is not None)):
        return {"status": "BLOCKED", "blockers": ["suspension_reason_code_invalid"],
                "dispatch_allowed": False, "state_changed": False}
    if decision == "suspend" and suspension_reason_code is None:
        suspension_reason_code = "host_uncertainty"
    if decision != "stop" and raw_track_assessments:
        return {"status": "BLOCKED", "blockers": ["track_assessments_only_allowed_for_stop"],
                "dispatch_allowed": False}
    if decision == "continue" and not actions and not raw_track_proposals and not legacy_proposal_file:
        return {"status": "BLOCKED", "blockers": ["continuation_requires_actions"],
                "dispatch_allowed": False}
    context = build_context_page(database, campaign_id, offset=0, limit=100)
    if context.get("status") != "READY":
        return {"status": "BLOCKED", "blockers": context.get("blockers", ["context_unavailable"]),
                "dispatch_allowed": False, "state_changed": False}
    if decision == "suspend":
        tracks = [item for item in context.get("items", []) if item.get("kind") == "track"]
        has_review = (any(item.get("status") == "awaiting_review" for item in tracks)
                      or bool(context.get("pending_reconciliation")))
        action_states = {str(item.get("status", "")).upper() for item in context.get("items", [])
                         if item.get("kind") == "action"}
        has_external_blocker = bool(action_states & {"BLOCKED", "FAILED", "DENIED", "INDETERMINATE",
                                                     "BUDGET_EXHAUSTED"}) or mandate["budget_remaining"] == 0
        unsupported = ((suspension_reason_code == "human_review_pending" and not has_review)
                       or (suspension_reason_code == "external_blocker" and not has_external_blocker))
        if unsupported:
            blocker = ("human_review_not_persisted" if suspension_reason_code == "human_review_pending"
                       else "external_blocker_not_persisted")
            return {"status": "BLOCKED", "blockers": [blocker], "dispatch_allowed": False,
                    "state_changed": False, "persisted": False,
                    "campaign_id": campaign_id, "mandate_id": resumed["mandate_id"],
                    "context_sha256": context["context_sha256"],
                    "budget_used": mandate["budget_used"], "budget_remaining": mandate["budget_remaining"],
                    "tracks": [{"track_id": item.get("track_id"), "status": item.get("status")}
                               for item in tracks]}
    legacy_empty_noop = (legacy_proposal_file and decision == "continue" and not actions
                         and not raw_track_proposals)
    requires_digest = not legacy_empty_noop
    continuation_context, expected_context_sha256 = _continuation_context(
        database, campaign_id, context.get("context_sha256"),
    )
    if continuation_context and continuation_context.get("status") == "BLOCKED":
        return {"status": "BLOCKED", "blockers": ["continuation_context_unavailable"],
                "dispatch_allowed": False}
    if ((requires_digest and (not isinstance(base_context_sha256, str)
                              or base_context_sha256 != expected_context_sha256))
            or (base_context_sha256 is not None
                and base_context_sha256 != expected_context_sha256)):
        return {"status": "STALE", "blockers": ["context_digest_changed"], "dispatch_allowed": False}
    if decision == "continue" and raw_track_proposals:
        if actions:
            return {"status": "BLOCKED", "blockers": ["track_proposals_require_fresh_context"],
                    "dispatch_allowed": False}
        try:
            track_proposals = _validated_track_proposals(raw_track_proposals)
            if not track_proposals:
                raise ValueError("At least one track proposal is required")
        except ValueError:
            return {"status": "BLOCKED", "blockers": ["track_proposal_invalid"],
                    "dispatch_allowed": False}
        checkpoint_version = context.get("previous_increment", {}).get("checkpoint_version") or 0
        try:
            created = _persist_track_proposals(database, campaign_id, objective,
                                               context["context_sha256"], checkpoint_version,
                                               track_proposals)
        except ValueError as exc:
            if "stale" in str(exc).casefold():
                return {"status": "STALE", "blockers": ["context_digest_changed"],
                        "dispatch_allowed": False}
            raise
        return {**_evaluation_request(database, campaign_id, objective),
                "last_increment": {"status": "TRACKS_PERSISTED", **created,
                                   "budget_used": mandate["budget_used"],
                                   "budget_remaining": mandate["budget_remaining"],
                                   "dispatch_allowed": False}}
    track_assessments = None
    if decision == "stop":
        complete_context = _complete_context(database, campaign_id)
        if complete_context is None or complete_context.get("context_sha256") != context.get("context_sha256"):
            return {"status": "STALE", "blockers": ["context_digest_changed"],
                    "dispatch_allowed": False}
        track_assessments = _validated_track_assessments(complete_context, raw_track_assessments)
        if track_assessments is None:
            tracks = [item for item in context.get("items", []) if item.get("kind") == "track"]
            blocker = ("human_review_pending_requires_suspend" if any(
                item.get("status") == "awaiting_review" for item in tracks)
                else "track_assessment_evidence_unresolved")
            return {"status": "BLOCKED", "blockers": [blocker], "dispatch_allowed": False,
                    "state_changed": False, "persisted": False,
                    "campaign_id": campaign_id, "mandate_id": resumed["mandate_id"],
                    "context_sha256": context["context_sha256"],
                    "budget_used": mandate["budget_used"], "budget_remaining": mandate["budget_remaining"],
                    "tracks": [{"track_id": item.get("track_id"), "status": item.get("status")}
                               for item in tracks]}
    evidence_store = None
    if any(isinstance(item, dict) and item.get("runner") in {
            "local-evidence-document", "local-corpus-research", "local-corpus-read",
            "local-claim-propose", "rcp-public-document-acquire"}
           for item in actions):
        try:
            evidence_store = _bound_evidence_store(root, database)
        except (OSError, ValueError, sqlite3.Error):
            return {"status": "BLOCKED", "blockers": ["workspace_database_binding_invalid"],
                    "dispatch_allowed": False}
    proposal_validation = validate_context_proposal(
        database, campaign_id,
        {"base_context_sha256": context["context_sha256"], "actions": actions},
        evidence_store=evidence_store,
    )
    if proposal_validation.get("status") != "VALIDATED_FOR_REVIEW":
        return proposal_validation
    state = research_state.resume_campaign(database, campaign_id)
    authorization_ref = _persisted_authorization_ref(database, state["mandate_id"])
    repository_root = Path(__file__).resolve().parents[3]
    campaign_module = importlib.import_module(".document_analysis.bibliographic_campaign", package=__package__)
    title_module = importlib.import_module(".document_analysis.bibliographic_title_search", package=__package__)
    document_module = importlib.import_module(".document_analysis.rcp_document_acquisition", package=__package__)
    native_files = [Path(__file__).resolve(), Path(campaign_module.__file__).resolve(),
                    Path(title_module.__file__).resolve(), Path(document_module.__file__).resolve()]
    runtime_verified = (Path(sys.executable).is_file()
                        and all(path.is_relative_to(repository_root) and path.is_file() for path in native_files)
                        and callable(getattr(campaign_module, "run_campaign", None))
                        and callable(getattr(title_module, "run_title_search", None))
                        and callable(getattr(document_module, "acquire_public_document", None)))
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        config_row = db.execute("SELECT payload FROM campaign_mandates WHERE campaign_id=?", (campaign_id,)).fetchone()
    try:
        campaign_memory = json.loads(config_row[0]).get("memory", {}) if config_row else {}
    except (TypeError, ValueError, json.JSONDecodeError):
        campaign_memory = {}
    index_ref = campaign_memory.get("local_corpus_index") if isinstance(campaign_memory, dict) else None
    has_document_acquisition = any(
        isinstance(item, dict) and item.get("runner") == "rcp-public-document-acquire"
        for item in actions
    )
    has_consultation = any(isinstance(item, dict) and item.get("runner") in {"rcp-public-consult", "rcp-source-search"}
                           for item in actions)
    executors = (native_runner_executors(
        root, evidence_store=evidence_store if has_document_acquisition else None,
        campaign_id=campaign_id, authorization_ref=authorization_ref,
        source_registry=args.source_registry,
        index_path=Path(index_ref) if isinstance(index_ref, str) else None,
    ) if has_document_acquisition or has_consultation else native_runner_executors(root))
    stop_condition = ({"kind": "scientific_assessment", "reason": rationale.strip(),
                       "track_assessments": track_assessments} if decision == "stop" else None)
    suspension_condition = (None if decision != "suspend" else {
        "kind": "recoverable_pause",
        "reason_code": suspension_reason_code,
        "reason": ("Human review remains pending." if suspension_reason_code == "human_review_pending"
                   else "A persisted external blocker remains." if suspension_reason_code == "external_blocker"
                   else "Host requested a pause; the host rationale is unverified."),
        "host_rationale": rationale.strip(),
        "reason_verified": suspension_reason_code != "host_uncertainty",
    })
    result = run_campaign_cycle(
        database, campaign_id, actions, source_registry=args.source_registry,
        runtime_verified=runtime_verified, apply=not args.preview, evidence_store=evidence_store,
        authorization_ref=authorization_ref, runner_executors=executors,
        proposal_validation=proposal_validation, stop_condition=stop_condition,
        suspension_condition=suspension_condition,
        expected_checkpoint_version=(context.get("previous_increment", {}).get("checkpoint_version") or 0)
        if decision in {"stop", "suspend"} else None,
    )
    if args.preview:
        return {"status": "PREVIEW", "preview": True, "writes": False,
                "cycle_preview": result, "dispatch_allowed": False}
    if result.get("status") in {"STOPPED", "SUSPENDED", "STALE"}:
        return result
    if legacy_proposal_file:
        return result
    return {**_evaluation_request(database, campaign_id, objective), "last_increment": result}


def _campaign_attempt_for(run_name: str, charged_by_attempt: dict[str, int]) -> str | None:
    if run_name in charged_by_attempt:
        return run_name
    prefix = run_name.removesuffix("-v1")
    candidates = [attempt_id for attempt_id, cost in charged_by_attempt.items()
                  if cost > 0 and attempt_id.startswith(prefix + "-")]
    return candidates[0] if len(candidates) == 1 else None


def _discover_legacy_state(root: Path) -> dict:
    from .document_analysis.campaign_recovery import inspect_campaigns, inspect_title_search, recover_campaign
    from .document_analysis.research_state import stable_workspace_id

    runs = root / "risultati" / "runs"
    campaigns = {}
    campaign_ledgers = {}
    for campaign_id_file in sorted(runs.glob("*/campaign-id.json")):
        ledger = campaign_id_file.parent / "campaign-ledger.sqlite"
        if not ledger.is_file():
            continue
        for campaign in inspect_campaigns(ledger):
            campaigns[campaign["campaign_id"]] = campaign
            campaign_ledgers[campaign["campaign_id"]] = ledger

    linked = []
    for start_file in sorted(runs.glob("*/campaign-start.json")):
        start = _read_json(start_file)
        campaign_id = start.get("campaign_id")
        campaign_config = start.get("config", {})
        cumulative = campaign_config.get("cumulative_budget", {})
        parent_id = campaign_config.get("parent_campaign_id")
        if not isinstance(campaign_id, str) or not isinstance(cumulative, dict):
            continue
        parent = campaigns.get(parent_id)
        child = campaigns.get(campaign_id)
        charged_by_attempt = child.get("requests_by_attempt", {}) if child else {}
        run_root = start_file.parent
        title_ledgers = sorted(run_root.glob("*/title-search.sqlite"))
        audits = [inspect_title_search(path) for path in title_ledgers]
        breakdown = {"title_search": 0,
                     "bnf": 0, "z3950": 0, "sources_consult": 0}
        native_operations = 0
        issues = []

        from .document_analysis.bibliographic_bnf import audit_bnf_run
        from .document_analysis.campaign_recovery import _sbn_proof, _title_proof
        for ledger, audit in zip(title_ledgers, audits, strict=True):
            try:
                report_path = ledger.with_name("title-search-report.json")
                report = _read_json(report_path)
                _title_proof(report_path, report.get("config", {}))
                attempt_id = _campaign_attempt_for(ledger.parent.name, charged_by_attempt)
                if attempt_id is None:
                    issues.append("title_search_campaign_attempt_missing:" + ledger.parent.name)
                    attempt_id = ledger.parent.name
                breakdown["title_search"] += charged_by_attempt.get(attempt_id, 0)
                native_operations += audit.get("requests_consumed", 0)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                issues.append("title_search_receipt_invalid:" + str(exc))
        for report_path in sorted(run_root.glob("*/bnf-report.json")):
            try:
                audit_bnf_run({"run_dir": str(report_path.parent)})
                attempt_id = _campaign_attempt_for(report_path.parent.name, charged_by_attempt)
                if attempt_id is None:
                    issues.append("bnf_campaign_attempt_missing:" + report_path.parent.name)
                    attempt_id = report_path.parent.name
                breakdown["bnf"] += charged_by_attempt.get(attempt_id, 0)
                native_operations += 1
            except (OSError, ValueError, KeyError, TypeError) as exc:
                issues.append("bnf_ledger_invalid:" + str(exc))
        for config_path in sorted(run_root.glob("*/z3950-config.json")):
            try:
                config = _read_json(config_path)
                proofs = _sbn_proof(config_path, config)
                report = _read_json(Path(proofs[1]))
                attempt_id = _campaign_attempt_for(config_path.parent.name, charged_by_attempt)
                if attempt_id is None:
                    issues.append("z3950_campaign_attempt_missing:" + config_path.parent.name)
                    attempt_id = config_path.parent.name
                breakdown["z3950"] += charged_by_attempt.get(attempt_id, 0)
                native_operations += int(report["operation_upper_bound"])
            except (OSError, ValueError, KeyError, TypeError) as exc:
                issues.append("z3950_ledger_invalid:" + str(exc))
        source_ledgers = sorted(run_root.glob("*/*-ledger.json")) + sorted(run_root.glob("*-ledger.json"))
        source_consult_ledgers = [ledger_path for ledger_path in source_ledgers
                                  if not ledger_path.name.startswith(("bnf-", "z3950-"))]
        for ledger_path in source_ledgers:
            if ledger_path.name.startswith(("bnf-", "z3950-")):
                continue
            try:
                ledger_data = _read_json(ledger_path)
                attempts = ledger_data.get("attempts")
                if not isinstance(attempts, list):
                    issues.append("unrecognized_ledger:" + ledger_path.parent.name)
                    continue
                native_operations += sum(
                    max(1, int(item.get("transport_attempts", 1)))
                    for item in attempts if isinstance(item, dict)
                )
                prefix = ledger_path.stem.removesuffix("-ledger")
                matching_attempts = [attempt_id for attempt_id in charged_by_attempt
                                     if attempt_id == prefix or attempt_id.startswith(prefix + "-")]
                if len(matching_attempts) != 1:
                    issues.append("source_campaign_attempt_missing_or_ambiguous:" + ledger_path.name)
                else:
                    breakdown["sources_consult"] += charged_by_attempt[matching_attempts[0]]
            except (OSError, ValueError, KeyError, TypeError) as exc:
                issues.append("source_ledger_invalid:" + str(exc))
        native_receipts = sum(breakdown.values())
        child_used = child.get("requests_consumed") if child else None
        pending_reserved_cost = 0
        if child:
            pending_reserved_cost = sum(
                child.get("requests_by_attempt", {}).get(attempt_id, 0)
                for attempt_id, state in child.get("attempts", {}).items() if state == "reserved"
            )
        total = cumulative.get("total_requests")
        parent_used = cumulative.get("parent_requests_consumed")
        successor_limit = cumulative.get("successor_limit")
        if not parent or parent.get("status") != "INSPECTED":
            issues.append("linked_parent_campaign_unavailable_or_unclean")
        elif parent.get("requests_consumed") != parent_used:
            issues.append("parent_reservation_total_mismatch")
        if type(total) is not int or type(parent_used) is not int or type(successor_limit) is not int:
            issues.append("cumulative_budget_manifest_invalid")
        elif total != parent_used + successor_limit or campaign_config.get("max_requests") != successor_limit:
            issues.append("cumulative_budget_relationship_invalid")
        if any(item.get("status") != "INSPECTED" for item in audits):
            issues.append("title_search_ledger_audit_failed")
        if child is None or child.get("status") != "INSPECTED":
            issues.append("linked_child_campaign_unavailable_or_unclean")
        elif native_receipts + pending_reserved_cost != child_used:
            issues.append("child_reservations_not_reconciled_to_native_ledgers")
        for related_id in (parent_id, campaign_id):
            related_ledger = campaign_ledgers.get(related_id)
            related_root = (run_root if related_id == campaign_id else
                            related_ledger.parent if related_ledger else None)
            if not related_ledger or not related_root:
                issues.append("campaign_recovery_inputs_missing:" + str(related_id))
                continue
            try:
                recovery = recover_campaign(related_ledger, related_id, related_root, apply=False)
                if recovery.get("status") != "GO":
                    issues.extend("campaign_recovery_no_go:" + str(related_id) + ":" + str(item)
                                  for item in recovery.get("issues", []))
                    if not recovery.get("issues"):
                        issues.append("campaign_recovery_no_go:" + str(related_id))
            except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
                issues.append("campaign_recovery_audit_failed:" + str(related_id) + ":" + str(exc))
        remaining = total - parent_used - child_used if type(total) is int and type(parent_used) is int else None
        if remaining is not None and remaining < 0:
            issues.append("cumulative_budget_exceeded")
        linked.append({"campaign_id": campaign_id, "parent_campaign_id": parent_id,
                       "status": "NO-GO" if issues else "INSPECTED",
                       "budget": {"total": total, "parent_consumed": parent_used,
                                  "child_consumed": child_used, "campaign_charges_by_runner": breakdown,
                                  "native_operations": native_operations,
                                  "pending_reserved_cost": pending_reserved_cost, "remaining": remaining,
                                  "successor_limit": successor_limit},
                       "ledger_count": len(title_ledgers) + len(list(run_root.glob("*/bnf-report.json"))) +
                                       len(list(run_root.glob("*/z3950-config.json"))) +
                                       len(source_consult_ledgers), "ledger_breakdown": breakdown,
                       "ledgers": audits,
                       "issues": issues, "execution_allowed": False})
    discovered = list(campaigns.values())
    all_statuses = [item.get("status") for item in discovered] + [item.get("status") for item in linked]
    return {"status": "BLOCKED" if not discovered else
            "NO-GO" if any(status != "INSPECTED" for status in all_statuses) else "INSPECTED",
            "blockers": ["research_state_missing"] if not discovered else [],
            "campaigns": discovered,
            "cumulative_reconciliation": linked,
            "workspace_id": stable_workspace_id("local", str(root.resolve())),
            "source": "workspace_resolver", "execution_allowed": False}


def _resume_discovered_legacy(root: Path, campaign_id: str | None) -> dict:
    from .document_analysis.campaign_recovery import inspect_campaigns, read_campaign_checkpoint

    discovery = _discover_legacy_state(root)
    if discovery.get("status") == "BLOCKED":
        return {**discovery, "dispatch_allowed": False}
    linked = discovery.get("cumulative_reconciliation", [])
    if campaign_id is None:
        candidates = [item.get("campaign_id") for item in linked if item.get("campaign_id")]
        campaign_id = candidates[-1] if candidates else None
    campaigns = {item.get("campaign_id"): item for item in discovery.get("campaigns", [])}
    if campaign_id not in campaigns:
        return {"status": "BLOCKED", "blockers": ["legacy_campaign_missing_or_ambiguous"],
                "dispatch_allowed": False}
    ledger_path = None
    for candidate in (root / "risultati" / "runs").glob("*/campaign-ledger.sqlite"):
        try:
            if any(item.get("campaign_id") == campaign_id for item in inspect_campaigns(candidate)):
                ledger_path = candidate
                break
        except (OSError, ValueError, sqlite3.Error):
            continue
    if ledger_path is None:
        return {"status": "BLOCKED", "blockers": ["legacy_campaign_ledger_missing"],
                "campaign_id": campaign_id, "dispatch_allowed": False}
    snapshot = read_campaign_checkpoint(ledger_path, campaign_id)
    if snapshot.get("status") != "INSPECTED" or not isinstance(snapshot.get("memory_checkpoint"), dict):
        return {"status": "NO-GO", "campaign_id": campaign_id,
                "blockers": ["scientific_checkpoint_missing_or_invalid"],
                "issues": snapshot.get("issues", []), "dispatch_allowed": False}
    pending = [attempt for attempt, status in snapshot.get("attempts", {}).items() if status == "reserved"]
    blockers = [issue for item in linked for issue in item.get("issues", [])]
    return {"status": "NO-GO" if blockers else "RESUMABLE", "blockers": blockers,
            "campaign_id": campaign_id,
            "parent_campaign_id": snapshot.get("parent_campaign_id"),
            "checkpoint": {"digest": snapshot["memory_checkpoint_sha256"],
                           "version_count": snapshot["checkpoint_versions"],
                           "payload": snapshot["memory_checkpoint"]},
            "pending_reconciliation": [{"attempt_id": attempt, "status": "reserved",
                                         "dispatch_allowed": False} for attempt in pending],
            "dispatch_allowed": False}


def _resume_research_context(root: Path, database: Path, resumed: dict) -> dict:
    """Resolve read-only scientific context from the persisted RCP and legacy checkpoint."""
    from .document_analysis import bibliographic_discovery, local_corpus

    root = root.expanduser().resolve()
    database = database.expanduser().resolve()
    binding = _resolved_workspace_binding(root)
    if not binding:
        return {**resumed, "status": "BLOCKED", "blockers": ["workspace_binding_missing"],
                "workspace": {"root": str(root), "binding_status": "missing"},
                "execution_allowed": False, "dispatch_allowed": False}
    evidence_ref = binding.get("evidence_store_database")
    ledger_ref = binding.get("research_state_database")
    if not isinstance(evidence_ref, str) or not isinstance(ledger_ref, str):
        return {**resumed, "status": "BLOCKED", "blockers": ["workspace_binding_database_refs_missing"],
                "workspace": {"root": str(root), "binding_status": "invalid"},
                "execution_allowed": False, "dispatch_allowed": False}
    evidence = Path(evidence_ref).expanduser().resolve()
    bound_ledger = Path(ledger_ref).expanduser().resolve()
    if (not evidence.is_relative_to(root) or not bound_ledger.is_relative_to(root)
            or evidence == bound_ledger or database != bound_ledger):
        return {**resumed, "status": "BLOCKED", "blockers": ["workspace_binding_path_conflict"],
                "workspace": {"root": str(root), "binding_status": "conflict"},
                "execution_allowed": False, "dispatch_allowed": False}
    if not evidence.is_file() or not database.is_file():
        missing = [name for name, path in (("evidence_store_missing", evidence),
                                           ("research_state_missing", database)) if not path.is_file()]
        return {**resumed, "status": "BLOCKED", "blockers": missing,
                "workspace": {"root": str(root), "binding_status": "verified"},
                "execution_allowed": False, "dispatch_allowed": False}
    if not research_state.workspace_binding_matches(
            database, provider="local", workspace_ref=str(root), binding=binding):
        return {**resumed, "status": "BLOCKED", "blockers": ["workspace_binding_ledger_mismatch"],
                "workspace": {"root": str(root), "binding_status": "mismatch"},
                "execution_allowed": False, "dispatch_allowed": False}

    campaign_id = resumed.get("campaign_id")
    checkpoint = resumed.get("checkpoint")
    if not isinstance(campaign_id, str) or not campaign_id or not isinstance(checkpoint, dict):
        return {**resumed, "status": "BLOCKED", "blockers": ["scientific_checkpoint_missing"],
                "execution_allowed": False, "dispatch_allowed": False}
    try:
        audit = research_state.audit(database, resumed.get("mandate_id"))
        config = bibliographic_discovery.campaign_configuration(database, campaign_id)
    except (OSError, ValueError, sqlite3.Error) as exc:
        return {**resumed, "status": "BLOCKED", "blockers": ["legacy_campaign_configuration_unavailable"],
                "detail": str(exc), "execution_allowed": False, "dispatch_allowed": False}
    config_sha = bibliographic_discovery._digest(config)
    payload = checkpoint.get("payload")
    memory_spec = config.get("memory", {})
    checkpoint_tracks = payload.get("tracks") if isinstance(payload, dict) else None
    configured_tracks = memory_spec.get("tracks") if isinstance(memory_spec, dict) else None
    blockers = []
    if not isinstance(checkpoint_tracks, dict) or not isinstance(configured_tracks, dict):
        blockers.append("legacy_track_checkpoint_missing")
        checkpoint_tracks = checkpoint_tracks if isinstance(checkpoint_tracks, dict) else {}
        configured_tracks = configured_tracks if isinstance(configured_tracks, dict) else {}
    if checkpoint_tracks != configured_tracks:
        blockers.append("legacy_track_scope_mismatch")
    if isinstance(payload, dict) and payload.get("config_sha256") not in {None, config_sha}:
        blockers.append("legacy_campaign_configuration_digest_mismatch")
    if isinstance(memory_spec, dict) and memory_spec.get("database"):
        if Path(memory_spec["database"]).expanduser().resolve() != evidence:
            blockers.append("legacy_evidence_store_binding_mismatch")

    declared_index = memory_spec.get("local_corpus_index") if isinstance(memory_spec, dict) else None
    index = Path(declared_index).expanduser() if isinstance(declared_index, str) and declared_index.strip() else root / "derived_indexes" / "ocr-search.sqlite"
    if not index.is_absolute():
        index = root / index
    index = index.resolve()
    corpus = {"path": str(index), "status": "BLOCKED", "source": "campaign_configuration"
              if declared_index else "observed_workspace_default"}
    if not index.is_relative_to(root):
        corpus["blockers"] = ["corpus_index_outside_workspace"]
    elif not index.is_file():
        corpus["blockers"] = ["corpus_index_missing"]
    else:
        try:
            inventory = local_corpus.inventory(index, limit=1, offset=0)
            settings_root = inventory.get("settings", {}).get("root")
            verified_root = Path(settings_root).expanduser().resolve() if isinstance(settings_root, str) and settings_root else None
            if verified_root != root:
                corpus["blockers"] = ["corpus_index_settings_root_mismatch"]
                corpus["settings_root"] = settings_root
            else:
                corpus = {"path": str(index), "status": "VERIFIED", "source": corpus["source"],
                          "settings_root": str(verified_root), "scope": inventory.get("settings", {}).get("scope"),
                          "coverage": {"totals": inventory.get("totals"), "kinds": inventory.get("kinds"),
                                       "quality_or_review": inventory.get("quality_or_review")},
                          "fingerprint": inventory.get("fingerprint")}
        except (OSError, ValueError, sqlite3.Error) as exc:
            corpus["blockers"] = ["corpus_index_inventory_failed"]
            corpus["detail"] = str(exc)
    if corpus.get("status") != "VERIFIED":
        blockers.extend(corpus.get("blockers", []))

    document_discovery = {"status": "BLOCKED", "campaign_id": campaign_id,
                          "hits": [], "hit_count": 0, "network_used": False,
                          "writes": False, "claim_eligible": False}
    if corpus.get("status") == "VERIFIED":
        try:
            document_discovery = local_corpus.recover_research(index, campaign_id, evidence)
        except (OSError, ValueError, sqlite3.Error) as exc:
            document_discovery["blocker"] = "local_corpus_checkpoint_recovery_failed"
            document_discovery["detail"] = str(exc)
            blockers.append("local_corpus_checkpoint_recovery_failed")

    checkpoint_profiles = payload.get("profiles", {}) if isinstance(payload, dict) else {}
    if not isinstance(checkpoint_profiles, dict):
        checkpoint_profiles = {}
        blockers.append("legacy_profile_checkpoint_missing")
    profiles = sorted({profile_id for profile_ids in checkpoint_tracks.values()
                       if isinstance(profile_ids, list) for profile_id in profile_ids
                       if isinstance(profile_id, str) and profile_id})
    unknown_profiles = sorted(set(profiles) - set(checkpoint_profiles))
    if unknown_profiles:
        blockers.append("legacy_profile_provenance_missing")

    profile_context = []
    operations = []
    for profile_id in profiles:
        profile_memory = checkpoint_profiles.get(profile_id, {})
        try:
            retrieval = retrieve_profile_context(evidence, profile_id, offset=0, limit=20)
        except (OSError, ValueError, sqlite3.Error) as exc:
            retrieval = {"status": "BLOCKED", "blockers": ["evidence_retrieval_failed"], "detail": str(exc)}
        records = retrieval.get("result", {}) if retrieval.get("status") == "READY" else {}
        stored = records.get("stored_records", []) if isinstance(records, dict) else []
        profile_context.append({"profile_id": profile_id,
                                "checkpoint_provenance": {"campaign_id": campaign_id,
                                    "checkpoint_sha256": checkpoint.get("digest"),
                                    "view_sha256": profile_memory.get("view_sha256"),
                                    "record_ids": profile_memory.get("record_ids", []),
                                    "record_count": profile_memory.get("record_count")},
                                "evidence_retrieval": {"status": retrieval.get("status"),
                                    "context_sha256": records.get("context_sha256") if isinstance(records, dict) else None,
                                    "record_count": records.get("record_count") if isinstance(records, dict) else None,
                                    "returned_record_ids": [item.get("record_id") for item in stored[:20]]}})
        operations.append({"kind": "evidence_retrieval", "status": "available" if retrieval.get("status") == "READY" else "BLOCKED",
                           "argv": ["memoria", "research", "evidence-context", "--database", str(evidence),
                                    "--profile-id", profile_id, "--limit", "20"],
                           "network": False, "writes": False, "result_status": retrieval.get("status")})

    track_context = []
    for track_id, profile_ids in sorted(checkpoint_tracks.items()):
        if track_id not in configured_tracks or not isinstance(profile_ids, list):
            continue
        track_context.append({"track_id": track_id, "profile_ids": profile_ids,
                              "provenance": {"kind": "legacy_campaign_checkpoint", "campaign_id": campaign_id,
                                             "campaign_config_sha256": config_sha,
                                             "checkpoint_sha256": checkpoint.get("digest")}})
    mandate = next((item for item in audit.get("mandates", [])
                    if item.get("mandate_id") == resumed.get("mandate_id")), None)
    ready_offline = audit.get("status") == "READY_OFFLINE"
    context = {**resumed, "status": "BLOCKED" if blockers or audit.get("status") == "NO-GO" else resumed.get("status"),
               "blockers": list(dict.fromkeys([*resumed.get("blockers", []), *blockers, *audit.get("issues", [])])),
               "workspace": {"provider": "local", "root": str(root), "workspace_id": research_state.stable_workspace_id("local", str(root)),
                             "binding_status": "verified", "research_state_database": str(database),
                             "evidence_store_database": str(evidence)},
               "audit": audit, "mandate": mandate, "campaign_configuration": {"sha256": config_sha,
                    "provenance": {"source": "bibliographic_discovery.campaign_configuration", "ledger": str(database),
                                   "campaign_id": campaign_id},
                    "cumulative_budget": config.get("cumulative_budget")},
               "scientific_context": {"objective": config.get("research_objective"), "campaign_id": campaign_id,
                    "parent_campaign_id": config.get("parent_campaign_id"), "tracks": track_context,
                    "profiles": profile_context, "corpus_index": corpus,
                    "document_discovery": document_discovery,
                    "offline_activity": "allowed_read_only" if not blockers else "blocked_by_integrity_or_resource_check",
                    "network": "not_authorized" if ready_offline else "separately_gated",
                    "writes": "not_allowed_by_resume"},
               "available_operations": operations, "execution_allowed": False,
               "dispatch_allowed": False, "claim_promotion": False, "canonical_write_allowed": False}
    return context


def _run(args) -> int:
    try:
        if args.research_command == "state":
            if args.state_command == "transition":
                result = research_state.transition_legacy_workspace(
                    resolve_data_root().path, actor=args.actor,
                    confirm_quiescent=args.confirm_quiescent,
                )
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 0 if result.get("status") == "IMPORTED_OFFLINE" else 2
            if args.state_command == "audit" and args.database is None:
                root = resolve_data_root().path
                database = _resolved_database(args)
                if not database.is_file():
                    result = _discover_legacy_state(root)
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    return 2 if result.get("status") in {"BLOCKED", "NO-GO"} else 0
            database = _resolved_database(args)
            if args.state_command == "init":
                result = research_state.initialize(database, create=args.create)
            elif args.state_command == "preflight":
                workspace_id = args.workspace_id
                if workspace_id is None and args.database is None:
                    root = resolve_data_root().path
                    if _resolved_workspace_binding(root) is not None:
                        workspace_id = research_state.stable_workspace_id("local", str(root.resolve()))
                result = research_state.preflight(database, workspace_id=workspace_id)
                if (args.database is None and result.get("status") == "BLOCKED"
                        and "research_state_missing" in result.get("blockers", [])):
                    result = _discover_legacy_state(resolve_data_root().path)
            elif args.state_command == "audit":
                result = research_state.audit(database, args.mandate_id)
            elif args.state_command == "resume":
                if database.is_file():
                    result = (research_state.resume_campaign(database, args.campaign_id)
                              if args.campaign_id else research_state.resume_latest_campaign(database))
                    if (args.database is None and args.campaign_id is None
                            and result.get("blockers") == ["research_campaign_missing"]):
                        result = _resume_discovered_legacy(resolve_data_root().path, None)
                    elif args.database is None and args.campaign_id is None and result.get("campaign_id"):
                        result = _resume_research_context(resolve_data_root().path, database, result)
                else:
                    result = _resume_discovered_legacy(resolve_data_root().path, args.campaign_id)
            else:
                result = research_state.adopt_discovered_legacy_campaign(
                    database, actor=args.actor, confirm_quiescent=args.confirm_quiescent,
                )
        elif args.research_command in {"cycle", "run"}:
            if args.research_command == "run":
                # Checked before the cycle: a mistyped ID must not surface after work was dispatched.
                blocker = _recorded_profile_blocker(args)
                result = ({"status": "BLOCKED", "blockers": [blocker], "dispatch_allowed": False}
                          if blocker else _run_prompt(args))
                if args.max_request_chars is None:
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    result = rcp_view.compact_view(result, args.max_request_chars, tuple(args.recorded_profile),
                                                   tuple(args.recorded_field))
                    print(rcp_view.encode(result))
                return 2 if result.get("status") in {"BLOCKED", "NO-GO", "STALE"} else 0
            apply_cycle = args.research_command == "run" or args.apply
            database = _resolved_database(args) if args.research_command == "run" else args.database
            campaign_id = args.campaign_id
            if args.research_command == "run":
                objective, requested_budget = _prompt_scope(args.prompt)
                if campaign_id:
                    resumed = research_state.resume_campaign(database, campaign_id)
                else:
                    root = resolve_data_root().path.resolve()
                    workspace_id = research_state.stable_workspace_id("local", str(root))
                    _, consent_ref, mandate_id = _prompt_consent_identity(workspace_id, args.prompt)
                    resumed = _start_campaign_from_persisted_mandate(
                        root, database, objective=objective, budget=requested_budget,
                        mandate_id=mandate_id, consent_ref=consent_ref,
                        scope=_prompt_consent_scope(
                            objective, args.prompt, root=root, binding=_resolved_workspace_binding(root),
                        ),
                    )
                if resumed.get("status") == "BLOCKED" or resumed.get("blockers"):
                    result = {"status": "BLOCKED", "blockers": resumed.get("blockers", ["campaign_unavailable"]),
                              "dispatch_allowed": False}
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    return 2
                campaign_id = resumed["campaign_id"]
                audit = research_state.audit(database, resumed["mandate_id"])
                mandate = next((item for item in audit.get("mandates", [])
                                if item.get("mandate_id") == resumed["mandate_id"]), None)
                with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
                    row = db.execute("SELECT payload_json FROM rcp_mandates WHERE mandate_id=?",
                                     (resumed["mandate_id"],)).fetchone()
                saved_objective = json.loads(row[0]).get("objective_ref", "") if row else ""
                if (not mandate or mandate.get("budget_limit") != requested_budget
                        or objective.casefold() not in str(saved_objective).casefold()):
                    result = {"status": "BLOCKED", "blockers": ["prompt_mandate_mismatch"],
                              "persisted_budget": mandate.get("budget_limit") if mandate else None,
                              "requested_budget": requested_budget, "dispatch_allowed": False}
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    return 2
            proposals = json.loads(args.proposals_json.read_text(encoding="utf-8"))
            proposal_validation = None
            if args.research_command == "run":
                actions = proposals.get("actions") if isinstance(proposals, dict) else None
                base_context_sha256 = proposals.get("base_context_sha256") if isinstance(proposals, dict) else None
                if not isinstance(actions, list):
                    raise ValueError("Context-bound action proposal envelope is required")
                with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as db:
                    available_tracks = [row[0] for row in db.execute(
                        "SELECT track_id FROM rcp_tracks WHERE campaign_id=? ORDER BY priority DESC,track_id",
                        (campaign_id,),
                    )]
                if len(available_tracks) == 1:
                    actions = [({**action, "track_id": available_tracks[0]}
                                if isinstance(action, dict) and not action.get("track_id") else action)
                               for action in actions]
                context = build_context_page(database, campaign_id, offset=0, limit=100)
                if context.get("status") != "READY":
                    result = {"status": "BLOCKED", "blockers": context.get("blockers", ["context_unavailable"]),
                              "dispatch_allowed": False}
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    return 2
                if actions and (not isinstance(base_context_sha256, str) or not base_context_sha256):
                    result = {"status": "BLOCKED", "blockers": ["proposal_context_digest_required"],
                              "dispatch_allowed": False}
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    return 2
                proposal_validation = validate_context_proposal(
                    database, campaign_id,
                    {"base_context_sha256": base_context_sha256 or context["context_sha256"],
                     "actions": actions},
                )
                if proposal_validation.get("status") != "VALIDATED_FOR_REVIEW":
                    print(json.dumps(proposal_validation, ensure_ascii=False, indent=2))
                    return 2
                proposals = actions
            evidence_store = None
            if isinstance(proposals, list) and any(
                    isinstance(item, dict) and item.get("runner") in {
                        "local-evidence-document", "local-corpus-research", "local-corpus-read", "local-claim-propose",
                        "rcp-public-document-acquire"}
                    for item in proposals):
                root = resolve_data_root().path.resolve()
                binding = _resolved_workspace_binding(root)
                if not binding:
                    raise ValueError("Verified workspace binding required for local document retrieval")
                ledger_ref = binding.get("research_state_database")
                evidence_ref = binding.get("evidence_store_database")
                if not isinstance(ledger_ref, str) or not isinstance(evidence_ref, str):
                    raise ValueError("Workspace binding must identify separate RCP and Evidence Store databases")
                bound_ledger = Path(ledger_ref).expanduser().resolve()
                evidence_store = Path(evidence_ref).expanduser().resolve()
                requested_ledger = Path(database).expanduser().resolve()
                if (not bound_ledger.is_relative_to(root) or not evidence_store.is_relative_to(root)
                        or bound_ledger == evidence_store or requested_ledger != bound_ledger):
                    raise ValueError("Workspace database paths are incoherent or outside the verified binding")
                if not bound_ledger.is_file() or not evidence_store.is_file():
                    raise ValueError("Bound RCP ledger and Evidence Store must both be available")
                if not research_state.workspace_binding_matches(
                        bound_ledger, provider="local", workspace_ref=str(root), binding=binding):
                    raise ValueError("Workspace binding does not match the RCP ledger registration")
            state = research_state.resume_campaign(database, campaign_id)
            authorization_ref = _persisted_authorization_ref(database, state["mandate_id"])
            repository_root = Path(__file__).resolve().parents[3]
            campaign_module = importlib.import_module(".document_analysis.bibliographic_campaign", package=__package__)
            title_module = importlib.import_module(".document_analysis.bibliographic_title_search", package=__package__)
            native_files = [Path(__file__).resolve(), Path(campaign_module.__file__).resolve(),
                            Path(title_module.__file__).resolve()]
            runtime_verified = (Path(sys.executable).is_file()
                                and all(path.is_relative_to(repository_root) and path.is_file() for path in native_files)
                                and callable(getattr(campaign_module, "run_campaign", None))
                                and callable(getattr(title_module, "run_title_search", None)))
            # The legacy `research cycle` interface remains local-only. Network
            # dispatch belongs exclusively to the prompt-driven `research run` path.
            executors = None
            result = run_campaign_cycle(database, campaign_id, proposals,
                                        source_registry=args.source_registry, runtime_verified=runtime_verified,
                                        apply=apply_cycle, evidence_store=evidence_store,
                                        authorization_ref=authorization_ref, runner_executors=executors,
                                        proposal_validation=proposal_validation)
        elif args.research_command == "dispatch-bnf":
            if args.recover:
                if not args.database or not args.campaign_id or not args.run_dir or args.authorization_manifest:
                    raise ValueError("Read-only recovery requires only --database, --campaign-id and --run-dir")
                result = research_bnf_dispatch.recover(args.database, args.campaign_id, args.run_dir,
                                                       args.source_registry)
            else:
                if args.database or args.campaign_id or args.run_dir or not args.authorization_manifest:
                    raise ValueError("Future dispatch requires a persisted authorization manifest; path overrides are rejected")
                data_root = resolve_data_root(explicit_data_root=str(args.data_root or "")).path
                if args.prepare:
                    result = research_bnf_dispatch.prepare(args.authorization_manifest, data_root,
                                                           args.source_registry)
                else:
                    runner = importlib.import_module(
                        ".document_analysis.bibliographic_bnf", package=__package__)
                    repository_root = Path(__file__).resolve().parents[3]
                    runtime_verified = (Path(sys.executable).is_file()
                                        and Path(runner.__file__).resolve().is_relative_to(repository_root)
                                        and callable(getattr(runner, "run_bnf_search", None)))
                    result = research_bnf_dispatch.apply(args.authorization_manifest, data_root,
                        args.source_registry, runtime_verified=runtime_verified)
        elif args.research_command == "track-review":
            database = _resolved_database(args)
            try:
                evidence_store = _bound_evidence_store(resolve_data_root().path, database)
            except (OSError, ValueError, sqlite3.Error):
                result = {"status": "BLOCKED", "blockers": ["workspace_database_binding_invalid"],
                          "dispatch_allowed": False}
            else:
                from .document_analysis.research_track_review import review_track
                result = review_track(database, evidence_store, args.campaign_id, args.track_id, apply=args.apply)
        elif args.research_command == "track-claims":
            database = _resolved_database(args)
            root = resolve_data_root().path.resolve()
            try:
                evidence_store = _bound_evidence_store(root, database)
            except (OSError, ValueError, sqlite3.Error):
                result = {"status": "BLOCKED", "blockers": ["workspace_database_binding_invalid"],
                          "dispatch_allowed": False}
            else:
                from .document_analysis.rcp_claim_proposals import track_claims
                result = track_claims(database, evidence_store, root / "derived_indexes" / "ocr-search.sqlite",
                                      root, args.campaign_id, args.track_id, apply=args.apply,
                                      expected_payload_hash=args.expected_payload_hash)
        elif args.research_command == "context":
            result = build_context_page(args.database, args.campaign_id, offset=args.offset, limit=args.limit)
        elif args.research_command == "proposal-check":
            proposal = _read_json(args.input)
            actions = proposal.get("actions", [])
            evidence_store = None
            if any(isinstance(item, dict) and item.get("runner") in {
                    "local-evidence-document", "local-corpus-research", "local-corpus-read", "local-claim-propose",
                        "rcp-public-document-acquire"}
                   for item in actions):
                root = resolve_data_root().path.resolve()
                evidence_store = _bound_evidence_store(root, args.database)
            result = validate_context_proposal(
                args.database, args.campaign_id, proposal, evidence_store=evidence_store,
            )
        elif args.research_command == "resource-check":
            result = resolve_registered_resource(args.source_registry, args.source_id, args.url)
        else:
            database = _resolved_database(args, evidence=True)
            result = (retrieve_document_context(database, args.source_document_id)
                      if args.source_document_id else
                      retrieve_document_context(database, title_query=args.document_title)
                      if args.document_title else
                      retrieve_profile_context(database, args.profile_id, offset=args.offset, limit=args.limit))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result.get("status") in {"BLOCKED", "NO-GO", "STALE"} else 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc), "execution_allowed": False}), file=sys.stderr)
        return 2
