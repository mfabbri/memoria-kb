"""Fail-closed preview and authorization gate for bounded source campaigns."""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path


def _read(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def campaign_preview(path: Path) -> dict:
    plan = _read(path)
    sources = plan.get("sources")
    if not isinstance(sources, list):
        raise ValueError("plan sources must be a list")
    queries = [q for source in sources for q in source.get("queries", [])]
    if len(queries) != 7 or len(sources) != 3:
        raise ValueError("R2b contract requires exactly 7 queries and 3 sources")
    return {
        "valid": True,
        "plan_sha256": _digest(path),
        "network_authorized": False,
        "execution_ready": False,
        "query_count": len(queries),
        "source_count": len(sources),
        "budget": {"http_attempts_total": 60, "response_bytes_total": 10485760,
                   "wall_seconds": 1800, "candidates_total": 10, "retries": 0},
        "routes": [
            {"source_id": row["source_id"], "status": status, "reason": reason}
            for row, status, reason in (
                (sources[0], "blocked", "query territoriale richiede verifica diritti e enforcement runtime"),
                (sources[1], "blocked", "form e option values non verificati; nessun controllo richieste dimostrato"),
                (sources[2], "blocked", "Playwright non dimostra enforcement HTTP/byte/deadline trasversale"),
            )
        ],
        "blockers": ["approval specifica assente", "diritti/accesso non verificati",
                     "nessuna route delle tre dimostra i limiti trasversali prima dell'invio"],
        "claim_or_source_document_created": False,
    }


def campaign_run(plan_path: Path, approval_path: Path, run_dir: Path) -> dict:
    """Validate the complete binding before any network or run-directory write.

    R2b routes currently cannot satisfy the runtime enforcement gate, so even a
    structurally valid authorization cannot start this campaign.
    """
    plan = _read(plan_path)
    approval = _read(approval_path)
    expected = {
        "plan_sha256": _digest(plan_path),
        "source_ids": sorted(s["source_id"] for s in plan["sources"]),
        "query_ids": sorted(q["id"] for s in plan["sources"] for q in s["queries"]),
        "operations": ["discovery_only"],
        "budget": plan["budget"],
    }
    for key, value in expected.items():
        if approval.get(key) != value:
            raise ValueError(f"approval binding mismatch: {key}")
    if not approval.get("reviewer"):
        raise ValueError("approval reviewer required")
    expiry = datetime.fromisoformat(str(approval.get("expires_at", "")).replace("Z", "+00:00"))
    if expiry.tzinfo is None or expiry <= datetime.now(UTC):
        raise ValueError("approval missing, invalid or expired")
    if approval.get("access_and_rights") != "verified" or approval.get("network_authorized") is not True:
        raise ValueError("source access/rights and explicit network authorization are required")
    root = Path(__file__).resolve().parents[3]
    resolved = run_dir.resolve()
    if resolved == root or root in resolved.parents:
        raise ValueError("run-dir must be outside the repository")
    # Do not create the run dir, ledger, or make requests until the transport gate
    # is implemented and independently demonstrated for every selected route.
    raise ValueError("blocked before network: R2b routes lack verified pre-dispatch HTTP/byte/deadline enforcement")
