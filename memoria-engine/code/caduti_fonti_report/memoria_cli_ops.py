"""Project operations exposed through the existing memoria entry point."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone
import uuid

from . import memoria_ops_session as sessions


def root_for(explicit):
    if explicit:
        return sessions.repository(explicit.resolve())
    cwd = Path.cwd().resolve()
    for path in (cwd, *cwd.parents):
        if (path / "memoria-bootstrap/docs/current-next-increment.md").is_file():
            return sessions.repository(path)
    raise ValueError("Checkout non trovata; usare --root")


def read_summary(value):
    return json.loads(sys.stdin.read() if value == "-" else Path(value).read_text(encoding="utf-8"))


def load_tool(root, filename):
    path = root / "memoria-bootstrap/tools/agentops" / filename
    spec = importlib.util.spec_from_file_location("memoria_local_tool", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def roles(root):
    return json.loads((root / "memoria-bootstrap/planning/agentops-capabilities.json").read_text(
        encoding="utf-8"))["roles"]


def fingerprint(root):
    paths = [root / ".codex/config.toml", root / "memoria-bootstrap/planning/agentops-capabilities.json"]
    paths.extend(root / ".codex/agents" / r["file"] for r in roles(root).values())
    return sessions.digest(b"".join(p.read_bytes() for p in paths))


def integrity(root, base=None):
    cmd = [sys.executable, "-B", str(root / "memoria-bootstrap/planning/agentops_integrity.py"),
           "--root", str(root)]
    if base:
        cmd += ["--base", base]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    try:
        return json.loads(result.stdout), result.returncode
    except ValueError:
        raise ValueError("Integrity checker failed") from None


def agent_request(root, directory, args):
    _, code = integrity(root)
    if code:
        raise ValueError("Invalid local capability configuration")
    contract = roles(root)
    if args.role not in contract:
        raise ValueError("Unknown agent role")
    limits, fraction = load_tool(root, "budget.py").get_limits(args.tier)
    if limits["workers"] < 1:
        raise ValueError("Tier does not permit a worker")
    if not all(getattr(args, field).strip() for field in
               ("task", "artifact", "stop", "test", "authorization", "reason")):
        raise ValueError("Incomplete task envelope")
    if any(Path(p).is_absolute() or ".." in Path(p).parts or
           root not in (root / p).resolve().parents for p in args.read + args.write):
        raise ValueError("Scope paths must be repository-relative")
    if args.role in ("mmr_scanner", "mmr_docs_reviewer", "mmr_test_reviewer", "mmr_architect") and args.write:
        raise ValueError("Read-only role cannot request writes")
    if args.role == "mmr_docs_editor" and any(
            Path(p).suffix.lower() not in (".md", ".txt") or
            not (root / "memoria-bootstrap/docs") in (root / p).resolve().parents for p in args.write):
        raise ValueError("Document editor scope excludes protected configuration")
    role = contract[args.role]
    request = {"schema_version": 1, "role": args.role, "model": role["model"], "effort": role["effort"],
               "objective": args.task, "read_set": args.read, "write_set": args.write,
               "expected_artifact": args.artifact, "stop": args.stop, "test": args.test,
               "authorization": args.authorization, "tier": args.tier, "reason": args.reason,
               "limits": limits, "warning_fraction": fraction, "recursive": False,
               "adapter": "host_handoff", "configuration_fingerprint": fingerprint(root),
               "runtime": "not_verified", "invocation": "planned", "evidence": "unavailable"}
    if args.action == "invoke":
        request.update(request_id=uuid.uuid4().hex, invocation="pending")
        with sessions.locked(directory):
            folder = directory / "requests"
            pending = 0
            for path in folder.glob("*.json"):
                previous = json.loads(path.read_text(encoding="utf-8"))
                if (previous.get("objective") == args.task and previous.get("invocation") == "pending"
                        and not previous.get("receipt")):
                    pending += 1
            if pending >= limits["workers"]:
                raise ValueError("Task worker allowance reached; resolve pending handoff")
            sessions.save(directory / "requests" / (request["request_id"] + ".json"), request)
    return request


def receipt(root, directory, request_id, evidence):
    if not sessions.ID.fullmatch(request_id):
        raise ValueError("Invalid request ID")
    value = json.loads(evidence.read_text(encoding="utf-8"))
    if (not isinstance(value, dict) or value.get("request_id") != request_id
            or value.get("outcome") not in ("completed", "failed", "blocked")
            or value.get("adapter") != "host_handoff"
            or not isinstance(value.get("tool_reference"), str)
            or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}", value["tool_reference"])):
        raise ValueError("Invalid or uncorrelated host receipt")
    with sessions.locked(directory):
        path = directory / "requests" / (request_id + ".json")
        request = json.loads(path.read_text(encoding="utf-8"))
        if request["configuration_fingerprint"] != fingerprint(root):
            raise ValueError("Configuration changed since request")
        observed = {k: value.get(k) for k in ("request_id", "outcome", "adapter", "tool_reference")}
        for field in ("model", "effort"):
            item = value.get(field)
            if item is not None and (not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}", item)):
                raise ValueError("Invalid observed model metadata")
            observed[field] = item
        if request.get("receipt") and request["receipt"] != observed:
            raise ValueError("Conflicting receipt")
        request.update(receipt=observed, invocation="pending", evidence="partial",
                       runtime="not_verified", recorded_at=datetime.now(timezone.utc).isoformat())
        sessions.save(path, request)
    return request


def roadmap(root, detail=False):
    with (root / sessions.DOCUMENTS[0]).open(encoding="utf-8-sig") as stream:
        text = stream.read()
    # Only the first section is current; the following ones are history.
    text = re.split(r"\n(?=# )", text, maxsplit=1)[0]
    matches = list(re.finditer(r"(?:\*\*)?Prossimo passo:(?:\*\*)?\s*(.*?)(?=\n(?:\s*\n|#{1,6}\s)|\Z)", text, re.S))
    match = matches[-1] if matches else None
    heading = text.splitlines()[0] if text else ""
    objective = re.search(r"\bR\d+(?:/R\d+)*", heading)
    result = {"objective": objective.group() if objective else heading.lstrip("# ").strip(),
            "source": sessions.DOCUMENTS[0],
            "focus_next_action": " ".join(match.group(1).split()) if match else None,
            "priority_source": sessions.DOCUMENTS[1], "automatic_selection": False}
    road = (root / sessions.DOCUMENTS[1]).read_text(encoding="utf-8-sig")
    match = re.search(r"<!-- memoria-ops:work:start -->\s*```json\s*(.*?)\s*```\s*<!-- memoria-ops:work:end -->", road, re.S)
    if not match:
        raise ValueError("Roadmap work register missing")
    work = json.loads(match.group(1))
    tasks = work["tasks"]
    ids = {t["id"] for t in tasks}
    if len(ids) != len(tasks) or any(t["state"] not in
            ("completed", "executable", "external", "suspended", "verification")
            or not isinstance(t.get("action"), str) or not t["action"].strip()
            or not set(t.get("depends_on", [])).issubset(ids) for t in tasks):
        raise ValueError("Invalid roadmap work register")
    completed = {t["id"] for t in tasks if t["state"] == "completed"}
    eligible = [t for t in tasks if t["state"] == "executable"
                and t.get("authorization") and t.get("gate") == "open"
                and set(t.get("depends_on", [])).issubset(completed)]
    result.update(project_status=work["project_status"],
                  current_focus=work["current_focus"],
                  completed=sorted(completed),
                  executable=[t["id"] for t in eligible],
                  external=[t["id"] for t in tasks if t["state"] == "external"],
                  suspended=[t["id"] for t in tasks if t["state"] == "suspended"],
                  residual_verifications=[t["id"] for t in tasks if t["state"] == "verification"],
                  candidate=eligible[0] if eligible else None,
                  next_action=eligible[0]["action"] if eligible else None)
    if detail:
        result["work"] = tasks
    return result


def execute(args):
    root = root_for(args.root)
    command = args.ops_command
    if command == "integrity":
        return integrity(root, args.base)
    if command == "doctor":
        result, code = integrity(root)
        return {"configuration": result, "preflight": {
                    "git_head": sessions.git(root, "rev-parse", "HEAD").decode().strip(),
                    "launcher_present": (root / "memoria.ps1").is_file(),
                    "python": ".".join(map(str, sys.version_info[:3]))},
                "runtime": "not_verified",
                "runtime_reason": "Host tool non accessibile dal processo CLI" if args.runtime else "non richiesto"}, code
    if command == "roadmap":
        return roadmap(root, detail=args.action == "status"), 0
    directory = (sessions.state_directory(root, os.environ.get("MEMORIA_OPS_STATE_ROOT"))
                 if command in ("status", "agents", "session") else None)
    if command == "status":
        result, code = integrity(root)
        active = []
        folder = directory / "sessions"
        if folder.is_dir():
            for path in sorted(folder.glob("*.json")):
                state = sessions.load(directory, path.stem, root)
                if state["status"] != "closed":
                    last = state["checkpoints"][-1] if state["checkpoints"] else None
                    active.append({"id": state["id"], "status": state["status"],
                                   "checkpoint": last["digest"] if last else None})
        return {"roadmap": roadmap(root), "integrity": result, "sessions": active,
                "runtime_gate": "not_verified_by_cli"}, code
    if command == "agents":
        if args.action == "list":
            _, code = integrity(root)
            if code:
                raise ValueError("Invalid local capability configuration")
            last = {}
            for path in sorted((directory / "requests").glob("*.json"), key=lambda p: p.stat().st_mtime_ns):
                request = json.loads(path.read_text(encoding="utf-8"))
                last[request["role"]] = {"invocation": request["invocation"], "evidence": request["evidence"],
                                         "reported_outcome": (request.get("receipt") or {}).get("outcome"),
                                         "configuration_current": request["configuration_fingerprint"] == fingerprint(root)}
            return {"roles": [{"role": name, **role, "runtime": "not_verified", "last": last.get(name)}
                              for name, role in roles(root).items()]}, 0
        if args.action == "receipt":
            return receipt(root, directory, args.request_id, args.evidence), 0
        return agent_request(root, directory, args), 0
    if command == "usage":
        if not args.run_id or not args.log:
            return {"status": "unavailable", "reason": "Richiesti run ID e log espliciti"}, 2
        budget = load_tool(root, "budget.py")
        meta = budget.metadata(args.log)
        if not meta or meta["id"] != args.run_id:
            raise ValueError("Log does not match run ID")
        result = load_tool(root, "usage.py").read_usage(args.log)
        result["models"] = load_tool(root, "observed.py").observe(args.log)
        if args.tier and result.get("usage"):
            usage = result["usage"]
            metrics = dict(usage)
            if usage.get("input_tokens") is not None and usage.get("cached_input_tokens") is not None:
                metrics["uncached_input_tokens"] = usage["input_tokens"] - usage["cached_input_tokens"]
            limits, fraction = budget.get_limits(args.tier)
            result["budget"] = {"tier": args.tier, "hits": budget.evaluate(metrics, limits, fraction),
                                "enforcement": "cooperative", "coverage": "observed counters only"}
        return result, 0 if result["status"] == "observed" else 2
    if command == "session":
        if args.action == "start":
            return sessions.start(root, directory, args.allow_document, args.task, args.reason, args.tier), 0
        if args.action == "checkpoint":
            return sessions.checkpoint(root, directory, args.session_id, read_summary(args.summary)), 0
        if args.action == "close":
            state = sessions.close(root, directory, args.session_id, read_summary(args.summary))
            return state, 0 if state["status"] == "closed" else 2
        if args.action == "resume" and not args.session_id:
            road = roadmap(root)
            state, selection = sessions.continue_session(
                root, directory, sessions.DOCUMENTS[0], road["next_action"] or road["focus_next_action"])
        else:
            state = sessions.load(directory, args.session_id, root)
            selection = "explicit"
        if args.action == "resume":
            # The current document wins over an older checkpoint, kept as context.
            road = roadmap(root)
            return {"next_action": road["next_action"] or road["focus_next_action"],
                    "blocked_sessions": sessions.blocked_sessions(root, directory, state["objective"]),
                    "id": state["id"], "status": state["status"], "objective": state["objective"],
                    "task": state.get("task"), "tier": state["tier"],
                    "selection": selection, "parent": state.get("parent"),
                    "latest_checkpoint": state["checkpoints"][-1]["summary"] if state["checkpoints"] else None,
                    "proposal": state.get("proposal"), "error": state.get("error")}, 0
        return state, 0
    raise ValueError("Unknown operation")


def run(args):
    try:
        result, code = execute(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        result, code = {"error": str(exc)}, 2
    except KeyboardInterrupt:
        return 130
    payload = {"schema_version": 1, **result}
    print(json.dumps(payload, ensure_ascii=False, indent=None if args.json else 2))
    return code
