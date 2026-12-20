"""Validate the local V2.7 role contract and historical planner schema offline."""
import json
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[2]
PLANNING = Path("memoria-bootstrap/planning")
ROLE_NAMES = (
    "mmr_scanner", "mmr_docs_reviewer", "mmr_docs_editor",
    "mmr_implementer", "mmr_test_reviewer", "mmr_architect",
)


def validate_roles(root):
    contract = json.loads((root / PLANNING / "agentops-capabilities.json").read_text(encoding="utf-8"))
    roles = contract["roles"]
    if set(roles) != set(ROLE_NAMES):
        raise ValueError("Capability contract must contain all six roles")
    config = tomllib.loads((root / ".codex/config.toml").read_text(encoding="utf-8"))
    if (config.get("model"), config.get("model_reasoning_effort")) != ("gpt-6-luna", "low"):
        raise ValueError("Native default must be Luna/low")
    if (config.get("sandbox_mode"), config.get("approval_policy")) != ("workspace-write", "on-request"):
        raise ValueError("Sandbox or approval policy changed")
    agents = config.get("agents", {})
    if agents.get("enabled") is not True or agents.get("max_concurrent_threads_per_session") != 2:
        raise ValueError("Agents must be enabled with concurrency limit 2")
    registered = {name for name, value in agents.items() if isinstance(value, dict)}
    if registered != set(ROLE_NAMES):
        raise ValueError("Native registrations differ from the six-role contract")
    for name in ROLE_NAMES:
        role = roles[name]
        filename = name.replace("_", "-") + ".toml"
        registration = agents[name]
        if role["file"] != filename or registration.get("config_file") != f"agents/{filename}":
            raise ValueError(f"{name}: incorrect profile registration")
        path = root / ".codex/agents" / filename
        if path.is_symlink() or path.resolve().parent != (root / ".codex/agents").resolve():
            raise ValueError(f"{name}: profile outside expected directory")
        profile = tomllib.loads(path.read_text(encoding="utf-8"))
        if not registration.get("description") or not profile.get("developer_instructions"):
            raise ValueError(f"{name}: missing instructions or registration description")
        if (profile.get("name"), profile.get("model"), profile.get("model_reasoning_effort")) != (
            name, role["model"], role["effort"]
        ):
            raise ValueError(f"{name}: profile differs from capability contract")


def validate_planner(root):
    import jsonschema

    p = root / PLANNING
    schema = json.loads((p / "current-work.schema.json").read_text(encoding="utf-8"))
    work = json.loads((p / "current-work.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(work)


def main():
    validate_roles(ROOT)
    validate_planner(ROOT)
    print("OK: V2.7 native configuration and historical planner schema; runtime not verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
