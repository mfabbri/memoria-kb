"""CLI registration for local document discovery."""

import json
import sqlite3
import sys
from pathlib import Path

from .document_analysis import local_corpus


def register_corpus_group(subparsers):
    parser = subparsers.add_parser("corpus", help="Inventario e discovery OCR locale derivata.")
    commands = parser.add_subparsers(dest="corpus_command", required=True)
    build = commands.add_parser("index", help="Aggiorna indice derivato dai risultati esistenti.")
    build.add_argument("--root", type=Path, required=True, help="Data root operativo.")
    build.add_argument("--index", type=Path, required=True, help="SQLite derivato fuori dalle directory scandite.")
    build.add_argument("--rebuild", action="store_true")
    build.add_argument("--processed-only", action="store_true", help="Inventario parziale su nuovo indice.")
    build.set_defaults(handler=_run)
    inv = commands.add_parser("inventory", help="Inventario paginato dall’indice derivato.")
    inv.add_argument("--index", type=Path, required=True)
    inv.add_argument("--limit", type=int, default=20)
    inv.add_argument("--offset", type=int, default=0)
    inv.add_argument("--document", help="Filtro opzionale per identità documentale.")
    inv.add_argument("--contains", default="", help="Conteggi per percorsi contenenti il testo indicato.")
    inv.set_defaults(handler=_run)
    copy = commands.add_parser("clone", help="Copia l'indice derivato in un nuovo file.")
    copy.add_argument("--source", type=Path, required=True)
    copy.add_argument("--index", type=Path, required=True)
    copy.set_defaults(handler=_run)
    locate = commands.add_parser("locate", help="Aggiorna le posizioni degli originali per verifica hash.")
    locate.add_argument("--index", type=Path, required=True)
    locate.set_defaults(handler=_run)
    for name in ("search", "research"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--index", type=Path, required=True)
        cmd.add_argument("--query", action="append", required=True, help="Ripetibile per varianti lessicali.")
        if name == "search":
            cmd.add_argument("--document", help="Filtro opzionale per ID.")
            cmd.add_argument("--limit", type=int, default=20)
        else:
            cmd.add_argument("--database", type=Path, required=True, help="Evidence Store in sola lettura.")
            cmd.add_argument("--campaign", default="", help="Registra checkpoint nel solo indice derivato.")
        cmd.set_defaults(handler=_run)


def _run(args):
    try:
        if args.corpus_command == "index":
            result = local_corpus.update(
                args.root, args.index, rebuild=args.rebuild, processed_only=args.processed_only
            )
        elif args.corpus_command == "inventory":
            result = local_corpus.inventory(args.index, args.limit, args.offset, args.document, args.contains)
        elif args.corpus_command == "clone":
            result = local_corpus.clone(args.source, args.index)
        elif args.corpus_command == "locate":
            result = local_corpus.locate(args.index)
        elif args.corpus_command == "search":
            result = local_corpus.search(args.index, args.query, limit=args.limit, document=args.document)
        else:
            result = local_corpus.research(args.index, args.query[0], args.query[1:], args.database, args.campaign)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"Errore corpus: {exc}", file=sys.stderr)
        return 1
