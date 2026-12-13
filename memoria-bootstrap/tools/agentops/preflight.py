#!/usr/bin/env python3
"""Read-only local preflight; no prompts, credentials, network or data-root scan."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys


def probe(cmd, root):
    try:
        result = subprocess.run(cmd, cwd=root, capture_output=True, text=True,
                                timeout=10, check=False)
        return result.returncode, result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None, ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    root = parser.parse_args().repo_root.resolve()
    code, top = probe(["git", "rev-parse", "--show-toplevel"], root)
    valid = code == 0 and Path(top).resolve() == root and (root / "AGENTS.md").is_file()
    if not valid:
        print(json.dumps({"status": "blocked", "reason": "not repository root"}))
        return 2
    c, status = probe(["git", "status", "--porcelain", "--untracked-files=normal"], root)
    cv, version = probe(["codex", "--version"], root)
    print(json.dumps({"status": "ok" if c == 0 else "partial",
                      "python": sys.version.split()[0],
                      "git_dirty_entries": len(status.splitlines()) if c == 0 else None,
                      "codex_version": version[:120] if cv == 0 else None,
                      "memoria_on_path": bool(shutil.which("memoria")),
                      "workspace_venv": (root / "memoria-engine/.venv").is_dir(),
                      "config_present": (root / ".codex/config.toml").is_file(),
                      "model_availability": "manual /model",
                      "data_root": "not inspected"}, indent=2))
    return 0 if c == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
