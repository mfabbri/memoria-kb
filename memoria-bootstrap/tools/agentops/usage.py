#!/usr/bin/env python3
"""Report last cumulative Codex token snapshot per supplied local JSONL file."""
import argparse
import json
from pathlib import Path

FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens",
          "reasoning_output_tokens", "total_tokens")


def read_usage(path):
    last = None
    malformed = 0
    snapshots = 0
    decreasing = False
    try:
        with path.open(encoding="utf-8-sig", errors="strict") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict) or event.get("type") != "event_msg":
                        continue
                    payload = event.get("payload")
                    if not isinstance(payload, dict) or payload.get("type") != "token_count":
                        continue
                    info = payload.get("info")
                    usage = info.get("total_token_usage") if isinstance(info, dict) else None
                    if not isinstance(usage, dict):
                        continue
                    current = {k: usage.get(k) if type(usage.get(k)) is int and usage[k] >= 0
                               else None for k in FIELDS}
                    if all(v is None for v in current.values()):
                        continue
                    if last and any(last[k] is not None and current[k] is not None
                                    and current[k] < last[k] for k in FIELDS):
                        decreasing = True
                    last = current
                    snapshots += 1
                except (ValueError, TypeError):
                    malformed += 1
    except (OSError, UnicodeError):
        return {"status": "unavailable", "reason": "unreadable"}
    return {"status": "partial" if last and (malformed or decreasing) else
            ("observed" if last else "unavailable"), "snapshots": snapshots,
            "malformed_lines": malformed, "counter_decrease": decreasing,
            "usage": last, "cost": "unavailable"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    files = parser.parse_args().files
    seen = set()
    results = []
    for path in files:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        results.append({"file_index": len(results) + 1, **read_usage(resolved)})
    print(json.dumps({"sessions": results, "aggregation": "none; avoid overlapping sessions"}, indent=2))
    return 0 if all(r["status"] == "observed" for r in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
