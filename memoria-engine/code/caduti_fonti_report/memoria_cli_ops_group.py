"""Register the ops parser without loading lifecycle or runtime components."""

from pathlib import Path

def register_ops_group(subparsers):
    ops = subparsers.add_parser("ops", help="Operazioni locali AgentOps V2.7")
    ops.add_argument("--root", type=Path, help="Checkout esplicita")
    ops.add_argument("--json", action="store_true", help="Output strutturato")
    commands = ops.add_subparsers(dest="ops_command", required=True)
    for name in ("status", "doctor"):
        p = commands.add_parser(name)
        if name == "doctor":
            p.add_argument("--runtime", action="store_true")
    agents = commands.add_parser("agents").add_subparsers(dest="action", required=True)
    agents.add_parser("list")
    for name in ("plan", "invoke"):
        p = agents.add_parser(name)
        p.add_argument("role")
        for flag in ("task", "artifact", "stop", "test", "authorization", "reason"):
            p.add_argument("--" + flag, required=True)
        p.add_argument("--read", action="append", default=[])
        p.add_argument("--write", action="append", default=[])
        p.add_argument("--tier", choices=("economy", "standard", "expert"), default="standard")
    p = agents.add_parser("receipt")
    p.add_argument("request_id")
    p.add_argument("--evidence", type=Path, required=True)
    roadmap = commands.add_parser("roadmap").add_subparsers(dest="action", required=True)
    for name in ("status", "next"):
        roadmap.add_parser(name)
    integrity = commands.add_parser("integrity").add_subparsers(dest="action", required=True)
    integrity.add_parser("check").add_argument("--base")
    usage = commands.add_parser("usage")
    usage.add_argument("--run-id")
    usage.add_argument("--log", type=Path, help="Log locale esplicito, associato al run ID")
    usage.add_argument("--tier", choices=("economy", "standard", "expert"))
    lifecycle = commands.add_parser("session").add_subparsers(dest="action", required=True)
    p = lifecycle.add_parser("start")
    p.add_argument("--allow-document", action="append", default=[], help="Documento autorizzato esplicitamente")
    p.add_argument("--task")
    p.add_argument("--reason")
    p.add_argument("--tier", choices=("economy", "standard", "expert"), default="economy")
    for name in ("status", "resume", "checkpoint", "close"):
        p = lifecycle.add_parser(name)
        if name == "resume":
            p.add_argument("session_id", nargs="?")
        else:
            p.add_argument("session_id")
        if name in ("checkpoint", "close"):
            p.add_argument("--summary", required=True, help="JSON file oppure - per stdin")
    ops.set_defaults(handler=ops_handler)



def ops_handler(args):
    from .memoria_cli_ops import run
    return run(args)
