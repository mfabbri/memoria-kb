"""Local capability checks and optional comparison to a trusted Git base."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PROTECTED = (
    ".codex/", ".agents/", "AGENTS.md", "MANIFEST.md", ".github/",
    "memoria-bootstrap/planning/", "memoria-bootstrap/tools/agentops/",
    "memoria-engine/code/caduti_fonti_report/memoria_cli_ops.py",
    "memoria-engine/code/caduti_fonti_report/memoria_cli_ops_group.py",
    "memoria-engine/code/caduti_fonti_report/memoria_ops_session.py",
    "memoria-engine/code/caduti_fonti_report/memoria_cli.py",
    "memoria-engine/tests/test_agentops*",
    "memoria-engine/code/caduti_fonti_report/agentops",
    "memoria-start.ps1", "memoria.ps1",
)


def git(root, *args):
    return subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def protected(path):
    return any(path.startswith(p[:-1]) if p.endswith("*") else path.startswith(p) if p.endswith("/") else path == p or
               (p.endswith("agentops") and path.startswith(p + "/")) for p in PROTECTED)


def changed_controls(root, base):
    # Resolve first so option-like revisions cannot become Git arguments.
    commit = git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
    paths = git(root, "diff", "--no-renames", "--name-only", "-z", commit, "--").decode(
        "utf-8", "surrogateescape").split("\0")
    paths += git(root, "diff", "--cached", "--no-renames", "--name-only", "-z", commit, "--").decode(
        "utf-8", "surrogateescape").split("\0")
    paths += git(root, "ls-files", "--others", "--exclude-standard", "-z").decode(
        "utf-8", "surrogateescape").split("\0")
    return sorted({p for p in paths if p and protected(p)})


def check(root=ROOT, base=None):
    contract_path = "memoria-bootstrap/planning/agentops-capabilities.json"
    if base:
        commit = git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
        contract = json.loads(git(root, "show", f"{commit}:{contract_path}"))
        changes = changed_controls(root, commit)
    else:
        spec = importlib.util.spec_from_file_location(
            "routing", root / "memoria-bootstrap/planning/validate-codex-model-routing.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.validate_roles(root)
        contract = json.loads((root / contract_path).read_text(encoding="utf-8"))
        changes = []
    ids = [c["id"] for c in contract["capabilities"]]
    required = {"native-roles", "runtime-receipts", "protected-close", "product-cli-independence",
                "capability-governance", "deterministic-operations", "budget-telemetry", "archival-review-gates"}
    if len(ids) != len(set(ids)) or not required.issubset(ids):
        raise ValueError("Missing or duplicate capability")
    return {"schema_version": 1, "local": "base_compared" if base else "valid", "base": base,
            "review_required": changes, "external_enforcement": "unverified"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--base")
    args = parser.parse_args(argv)
    try:
        result = check(args.root.resolve(), args.base)
        print(json.dumps(result, indent=2))
        return 2 if result["review_required"] else 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"schema_version": 1, "error": str(exc)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
