"""CLI registration for Research Control Plane state and safe integration views."""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

from .document_analysis import research_state
from .document_analysis.research_integration import (
    build_context_page,
    resolve_registered_resource,
    retrieve_profile_context,
    validate_context_proposal,
)
from .document_analysis.research_orchestrator import run_campaign_cycle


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
    preflight.add_argument("--database", type=Path, required=True)
    preflight.add_argument("--workspace-id")
    preflight.set_defaults(handler=_run)
    audit = state_commands.add_parser("audit", help="Audit read-only di budget, revisioni e checkpoint.")
    audit.add_argument("--database", type=Path, required=True)
    audit.add_argument("--mandate-id")
    audit.set_defaults(handler=_run)
    resume = state_commands.add_parser("resume", help="Riprendi da checkpoint senza replay di dispatch.")
    resume.add_argument("--database", type=Path, required=True)
    resume.add_argument("--campaign-id", required=True)
    resume.set_defaults(handler=_run)

    cycle = commands.add_parser("cycle", help="Preview o applicazione locale di un ciclo deterministico.")
    cycle.add_argument("--database", type=Path, required=True)
    cycle.add_argument("--campaign-id", required=True)
    cycle.add_argument("--proposals-json", type=Path, required=True)
    cycle.add_argument("--source-registry", type=Path, required=True)
    cycle.add_argument("--apply", action="store_true", help="Persisti le azioni locali e il checkpoint.")
    cycle.set_defaults(handler=_run)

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
    evidence.add_argument("--database", type=Path, required=True, help="Evidence Store già esistente, in sola lettura.")
    evidence.add_argument("--profile-id", required=True)
    evidence.add_argument("--offset", type=int, default=0)
    evidence.add_argument("--limit", type=int, default=20)
    evidence.set_defaults(handler=_run)


def _read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value


def _run(args) -> int:
    try:
        if args.research_command == "state":
            if args.state_command == "init":
                result = research_state.initialize(args.database, create=args.create)
            elif args.state_command == "preflight":
                result = research_state.preflight(args.database, workspace_id=args.workspace_id)
            elif args.state_command == "audit":
                result = research_state.audit(args.database, args.mandate_id)
            else:
                result = research_state.resume_campaign(args.database, args.campaign_id)
        elif args.research_command == "cycle":
            proposals = json.loads(args.proposals_json.read_text(encoding="utf-8"))
            result = run_campaign_cycle(args.database, args.campaign_id, proposals,
                                        source_registry=args.source_registry, apply=args.apply)
        elif args.research_command == "context":
            result = build_context_page(args.database, args.campaign_id, offset=args.offset, limit=args.limit)
        elif args.research_command == "proposal-check":
            result = validate_context_proposal(args.database, args.campaign_id, _read_json(args.input))
        elif args.research_command == "resource-check":
            result = resolve_registered_resource(args.source_registry, args.source_id, args.url)
        else:
            result = retrieve_profile_context(args.database, args.profile_id, offset=args.offset, limit=args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result.get("status") in {"BLOCKED", "NO-GO", "STALE"} else 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc), "execution_allowed": False}), file=sys.stderr)
        return 2
