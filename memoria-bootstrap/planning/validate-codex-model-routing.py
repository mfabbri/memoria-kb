"""Validate native config and historical planner; no routing or writes."""
import json
from pathlib import Path
import tomllib
import jsonschema

ROOT = Path(__file__).resolve().parents[2]

def main():
    cfg = tomllib.loads((ROOT / ".codex/config.toml").read_text(encoding="utf-8"))
    if (cfg.get("model"), cfg.get("model_reasoning_effort")) != ("gpt-6-luna", "low"):
        raise ValueError("Native default must be Luna/low")
    if cfg.get("agents", {}).get("enabled") is not False:
        raise ValueError("Native subagents must be disabled")
    if (cfg.get("sandbox_mode"), cfg.get("approval_policy")) != ("workspace-write", "on-request"):
        raise ValueError("Sandbox or approval policy changed")
    p = ROOT / "memoria-bootstrap/planning"
    schema = json.loads((p / "current-work.schema.json").read_text(encoding="utf-8"))
    work = json.loads((p / "current-work.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(work)
    print("OK: native default and historical planner schema; no automatic routing")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
