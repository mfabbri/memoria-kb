"""Local session checkpoints. Git index and product data are never modified."""
import contextlib
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import uuid

DOCUMENTS = (
    "memoria-bootstrap/docs/current-next-increment.md",
    "memoria-bootstrap/docs/roadmap/03-research-delivery-roadmap.md",
    "memoria-bootstrap/docs/roadmap/02-technical-roadmap.md",
    "memoria-bootstrap/docs/playbooks/codex-document-analysis-core.md",
    "memoria-bootstrap/docs/playbooks/online-source-research-review.md",
)
START = "<!-- memoria-ops:status:start -->"
END = "<!-- memoria-ops:status:end -->"
ID = re.compile(r"[a-f0-9]{32}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def repository(root):
    actual = Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel")).strip()).resolve()
    if actual != root or not (root / "memoria-bootstrap/docs/current-next-increment.md").is_file():
        raise ValueError("Invalid project root")
    return root


def state_directory(root, override=None):
    if not override and "#!sandbox." in (os.environ.get("LOCALAPPDATA") or "").lower():
        raise ValueError("Local application state is sandbox-virtualized; use authorized access to the operational state")
    default = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/state") / "MeMoRiA/agentops"
    base = Path(override or default).expanduser().resolve()
    if base == root or root in base.parents:
        raise ValueError("State must be outside the repository")
    return base / digest(os.fsencode(str(root)))[:24]


def safe_document(root, relative):
    if relative not in DOCUMENTS:
        raise ValueError("Document outside allowlist")
    path = root / relative
    for part in (path, *path.parents):
        if part == root:
            break
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Reparse point or symlink in document path")
    if not path.is_file() or root not in path.resolve().parents:
        raise ValueError("Invalid document path")
    return path


def snapshot(root):
    status = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=normal",
                 "--", ".", *(":(exclude)" + p for p in DOCUMENTS))
    entries = git(root, "ls-files", "--stage", "-z")
    return {"head": git(root, "rev-parse", "HEAD").decode().strip(),
            "status_digest": digest(status), "index_digest": digest(entries),
            "documents": {p: digest(safe_document(root, p).read_bytes()) for p in DOCUMENTS}}


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        if path.exists():
            os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def save(path, value):
    atomic(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


@contextlib.contextmanager
def locked(directory):
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / "write.lock"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError("Session locked; inspect interrupted writer before removing lock") from exc
    try:
        yield
    finally:
        lock.rmdir()


def session_path(directory, session_id):
    if not isinstance(session_id, str) or not ID.fullmatch(session_id):
        raise ValueError("Invalid session ID")
    return directory / "sessions" / (session_id + ".json")


def load(directory, session_id, root):
    value = json.loads(session_path(directory, session_id).read_text(encoding="utf-8"))
    if value["version"] != 1 or value["repository"] != digest(os.fsencode(str(root))):
        raise ValueError("Session belongs to another repository")
    return value


def start(root, directory, allowed, task=None, reason=None, tier="economy"):
    if any(p not in DOCUMENTS for p in allowed):
        raise ValueError("Invalid document authorization")
    with locked(directory):
        return create(root, directory, allowed, task, reason, tier)


def create(root, directory, allowed, task=None, reason=None, tier="economy", parent=None):
    sid = uuid.uuid4().hex
    state = {"version": 1, "id": sid, "repository": digest(os.fsencode(str(root))),
                 "status": "active", "start": snapshot(root), "allowed_documents": sorted(set(allowed)),
                 "checkpoints": [], "objective": DOCUMENTS[0], "task": task,
                 "reason": reason, "tier": tier}
    if parent:
        state["parent"] = parent
    save(session_path(directory, sid), state)
    return state


def reusable(state, current):
    """A live session can still be closed only on the HEAD and index it started from."""
    return (current["head"], current["index_digest"]) == (
        state["start"]["head"], state["start"]["index_digest"])


def blocked_sessions(root, directory, objective):
    """Live sessions left behind by a later HEAD or index; read-only report."""
    current = snapshot(root)
    blocked = []
    for path in sorted((directory / "sessions").glob("*.json")):
        state = load(directory, path.stem, root)
        if state["status"] == "closed" or state.get("objective") != objective or reusable(state, current):
            continue
        last = state["checkpoints"][-1]["summary"] if state.get("checkpoints") else {}
        blocked.append({"id": state["id"], "status": state["status"], "error": state.get("error"),
                        "next_action": last.get("next_action")})
    return blocked


def continue_session(root, directory, objective, next_action):
    """Select a session atomically; closed records remain immutable."""
    with locked(directory):
        records = []
        for path in (directory / "sessions").glob("*.json"):
            state = load(directory, path.stem, root)
            records.append((state, path.stat().st_mtime_ns))
        current = snapshot(root)
        live = [s for s, _ in records if s["status"] != "closed" and s.get("objective") == objective
                and reusable(s, current)]
        if len(live) > 1:
            raise ValueError("Multiple live sessions; specify session ID")
        if live:
            return live[0], "existing"
        closed = [(s, stamp) for s, stamp in records
                  if s["status"] == "closed" and s.get("objective") == objective and s.get("checkpoints")]
        parent = None
        if closed:
            def closed_time(pair):
                state, stamp = pair
                return (datetime.fromisoformat(state["closed_at"]).timestamp()
                        if state.get("closed_at") else stamp / 1_000_000_000, state["id"])
            previous, _ = max(closed, key=closed_time)
            checkpoints = previous.get("checkpoints", [])
            if checkpoints:
                last = checkpoints[-1]
                parent = {"id": previous["id"], "checkpoint_digest": last["digest"],
                          "summary": last["summary"]}
        state = create(root, directory, [], task=next_action or objective,
                       reason="Ripresa dalla roadmap", tier="standard", parent=parent)
        return state, "linked" if parent else "roadmap"


def summary(value):
    if not isinstance(value, dict) or set(value) != {"outcome", "next_action", "entries", "updates"}:
        raise ValueError("Summary requires outcome, next_action, entries and updates")
    if not all(isinstance(value[k], str) and value[k].strip() for k in ("outcome", "next_action")):
        raise ValueError("Outcome and next action required")
    if not isinstance(value["entries"], list) or not isinstance(value["updates"], dict):
        raise ValueError("Invalid summary")
    classes = {"approved_decision", "evidence", "anomaly", "hypothesis", "proposal", "task"}
    for entry in value["entries"]:
        if (not isinstance(entry, dict) or set(entry) != {"class", "text", "provenance"}
                or entry["class"] not in classes
                or not all(isinstance(entry[k], str) and entry[k].strip() for k in entry)):
            raise ValueError("Each entry requires class, text and provenance")
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in value["updates"].items()):
        raise ValueError("Invalid document updates")
    return value


def checkpoint(root, directory, sid, content):
    content = summary(content)
    with locked(directory):
        state = load(directory, sid, root)
        key = digest(json.dumps(content, sort_keys=True).encode())
        if state["status"] == "closed":
            if state.get("close_digest") == key:
                return state
            raise ValueError("Closed session is immutable")
        if state["status"] == "unconsolidated":
            state.setdefault("previous_close_attempts", []).append({
                k: state.get(k) for k in ("close_digest", "proposal", "error")
            })
            for key in ("close_digest", "proposal", "error"):
                state.pop(key, None)
            state["status"] = "active"
        if state["status"] != "active":
            raise ValueError("Session is not active")
        current = snapshot(root)
        previous = state["checkpoints"][-1] if state["checkpoints"] else {}
        if previous.get("digest") != key or previous.get("snapshot") != current:
            state["checkpoints"].append({"digest": key, "summary": content, "snapshot": current})
        save(session_path(directory, sid), state)
    return state


def close(root, directory, sid, content):
    content = summary(content)
    key = digest(json.dumps(content, sort_keys=True).encode())
    with locked(directory):
        path = session_path(directory, sid)
        state = load(directory, sid, root)
        if state.get("close_digest"):
            if state["close_digest"] != key:
                raise ValueError("Close ID reused with different summary")
            return state
        # Persist the proposal before any validation or document writes.
        state.update(status="unconsolidated", close_digest=key, proposal=content)
        save(path, state)
        originals, written = {}, []
        try:
            before = snapshot(root)
            expected = state["checkpoints"][-1]["snapshot"] if state["checkpoints"] else state["start"]
            if before != expected:
                raise ValueError("Working tree changed since last checkpoint")
            if (before["head"], before["index_digest"]) != (
                    state["start"]["head"], state["start"]["index_digest"]):
                raise ValueError("HEAD or index changed since start")
            updates = content["updates"]
            if not set(updates).issubset(state["allowed_documents"]):
                raise ValueError("Document update lacks explicit start authorization")
            prepared = {}
            for relative, replacement in updates.items():
                target = safe_document(root, relative)
                raw = target.read_bytes()
                if digest(raw) != state["start"]["documents"][relative]:
                    raise ValueError("Document changed since start: " + relative)
                # Never overwrite a document already dirty at start.
                if git(root, "status", "--porcelain=v1", "--", relative).strip():
                    raise ValueError("Document has pre-existing or concurrent changes: " + relative)
                text = raw.decode("utf-8")
                if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
                    raise ValueError("Missing or invalid managed status block: " + relative)
                if START in replacement or END in replacement:
                    raise ValueError("Reserved marker in replacement")
                a, b = text.index(START) + len(START), text.index(END)
                newline = "\r\n" if "\r\n" in text else "\n"
                new = text[:a] + newline + replacement.replace("\r\n", "\n").replace("\n", newline).strip() + newline + text[b:]
                originals[relative] = raw
                prepared[relative] = new.encode("utf-8")
            backup = directory / "backups" / sid
            for relative, raw in originals.items():
                atomic(backup / (digest(relative.encode()) + ".bak"), raw)
            for relative, data in prepared.items():
                target = safe_document(root, relative)
                if target.read_bytes() != originals[relative] or snapshot(root) != before:
                    raise ValueError("Concurrent change before publication")
                atomic(target, data)
                written.append(relative)
                before["documents"][relative] = digest(data)
            after = snapshot(root)
            if after != before:
                raise ValueError("Concurrent change during publication")
            state.update(status="closed", end=after, closed_at=datetime.now(timezone.utc).isoformat())
            state.pop("error", None)
            save(path, state)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            for relative in reversed(written):
                try:
                    target = safe_document(root, relative)
                    if target.read_bytes() == prepared[relative]:
                        atomic(target, originals[relative])
                except (OSError, ValueError):
                    pass
            state["error"] = str(exc)
            save(path, state)
        return state
