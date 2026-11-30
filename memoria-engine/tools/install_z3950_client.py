"""Install the pinned PyZ3950 client with its Python 3.13 CCL lexer fix."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
SOURCE = ROOT / ".tmp-tests" / "pyz3950_source"
REPOSITORY = "https://github.com/asl2/PyZ3950.git"
COMMIT = "dd9267189d53231d772b43bd2e4b8bb6a10e36bc"
REWRITES = (
    ("r'(?i)ATTRSET'", "r'(?i:ATTRSET)'"),
    ('"(?i)" + quals + r"|(\\([0-9]+,[0-9]+\\))"',
     '"(?i:" + quals + r"|(\\([0-9]+,[0-9]+\\)))"'),
    ("r'(?i)(AND)|(OR)|(NOT)'", "r'(?i:(AND)|(OR)|(NOT))'"),
)


def _run(*args: str, cwd: Path | None = None) -> None:
    subprocess.run(args, cwd=cwd, check=True)


def _source() -> Path:
    if not SOURCE.exists():
        SOURCE.parent.mkdir(parents=True, exist_ok=True)
        git = ["git"]
        if os.name == "nt":
            git += ["-c", "http.sslBackend=schannel"]
        _run(*git, "clone", REPOSITORY, str(SOURCE))
        _run("git", "checkout", "--detach", COMMIT, cwd=SOURCE)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SOURCE, text=True).strip()
    if commit != COMMIT:
        raise ValueError(f"Unexpected PyZ3950 revision: {commit}")
    return SOURCE


def _patch(source: Path) -> None:
    target = source / "PyZ3950" / "ccl.py"
    content = target.read_text(encoding="utf-8")
    for before, after in REWRITES:
        if content.count(before) == 1:
            content = content.replace(before, after)
        elif content.count(after) != 1:
            raise ValueError(f"Unexpected PyZ3950 lexer source near {before}")
    target.write_text(content, encoding="utf-8", newline="")


def _check() -> dict:
    code = ("import json; from PyZ3950 import zoom; "
            "q=zoom.Query('CCL','ti=Resistenza'); "
            "print(json.dumps({'client':'PyZ3950','ccl_query':q.typ,'available':True}))")
    result = subprocess.run([str(VENV_PYTHON), "-c", code], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the installed client without network access.")
    args = parser.parse_args()
    if not VENV_PYTHON.is_file():
        raise ValueError(f"Repo venv missing: {VENV_PYTHON}")
    if not args.check:
        source = _source()
        _patch(source)
        _run(str(VENV_PYTHON), "-m", "pip", "install", "ply==3.11")
        _run(str(VENV_PYTHON), "-m", "pip", "install", "--no-deps", "--force-reinstall", str(source))
    print(json.dumps({**_check(), "repository": REPOSITORY, "commit": COMMIT,
                      "python": str(VENV_PYTHON)}, indent=2))


if __name__ == "__main__":
    main()
