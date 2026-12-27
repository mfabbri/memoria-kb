import hashlib
import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from caduti_fonti_report.document_analysis.bibliographic_discovery import (
    _digest,
    campaign_checkpoint,
    dispatch_digest,
    finish_cli_dispatch,
    reserve_campaign_cost,
)
from caduti_fonti_report.document_analysis.campaign_recovery import inspect_campaign, recover_campaign
from caduti_fonti_report.memoria_cli import build_parser


def fixture(base):
    root = base / "run"
    root.mkdir()
    ledger = root / "ledger.sqlite"
    payloads = {a: {"items": [{"source_id": "fixture", "url": "https://example.org/" + a}],
                    "max_requests": 1, "allow_browser": False, "authorization": "offline fixture"}
                for a in ("a", "b")}
    config = {"max_requests": 4, "approved_attempts": ["a", "b"], "dispatches": {
        a: {"runner": "sources-consult", "payload_sha256": dispatch_digest(p), "max_cost": 1,
            "track_id": "fixture"} for a, p in payloads.items()}}
    for a in payloads:
        campaign_checkpoint(ledger, "c", config, a, max_attempts=4)
        (root / (a + "-plan.json")).write_text(json.dumps(payloads[a]), encoding="utf-8")
    snapshot = {"campaign_id": "c", "config_sha256": _digest(config), "tracks": {}, "profiles": {}}
    with closing(sqlite3.connect(ledger)) as db:
        db.execute("CREATE TABLE campaign_dispatches (campaign_id TEXT, attempt_id TEXT, payload TEXT)")
        db.execute("CREATE TABLE campaign_memory (campaign_id TEXT, digest TEXT, payload TEXT)")
        db.execute("INSERT INTO campaign_memory VALUES (?,?,?)", ("c", _digest(snapshot), json.dumps(snapshot)))
        db.execute("CREATE TABLE campaign_memory_versions (campaign_id TEXT, digest TEXT, payload TEXT)")
        db.execute("INSERT INTO campaign_memory_versions VALUES (?,?,?)", ("c", _digest(snapshot), json.dumps(snapshot)))
        db.commit()
    return root, ledger, payloads


def report(root, payload):
    item = payload["items"][0]
    content = "fixture document"
    sha = hashlib.sha256(content.encode()).hexdigest()
    attempt = {**item, "channel": "http", "status": "success", "content_sha256": sha}
    native = root / "native.json"
    native.write_text(json.dumps({"plan_sha256": _digest(payload), "attempts": [attempt]}), encoding="utf-8")
    (root / "result.json").write_text(json.dumps({"status": "completed", "ledger": str(native),
        "results": [{**attempt, "content": content}]}), encoding="utf-8")


class RecoveryTests(unittest.TestCase):
    def test_interruption_after_reservation_is_indeterminate_and_never_replayed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, ledger, p = fixture(Path(tmp))
            self.assertEqual(reserve_campaign_cost(ledger, "c", "a", "sources-consult", p["a"], 1)["status"], "reserved")
            self.assertEqual(reserve_campaign_cost(ledger, "c", "b", "sources-consult", p["b"], 1,
                                                   require_reconciled=True)["status"], "recovery_required")
            result = recover_campaign(ledger, "c", root, backup_dir=Path(tmp) / "backup", apply=True, confirm_quiescent=True)
            self.assertEqual(result["changes"], {"a": "indeterminate"})
            self.assertEqual(inspect_campaign(ledger, "c")["requests_consumed"], 1)
            self.assertEqual(reserve_campaign_cost(ledger, "c", "a", "sources-consult", p["a"], 1)["status"], "already_reserved")
            self.assertFalse(recover_campaign(ledger, "c", root, backup_dir=Path(tmp) / "backup",
                                              apply=True, confirm_quiescent=True)["applied"])

    def test_report_and_failed_finalization_recover_idempotently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, ledger, p = fixture(Path(tmp))
            reserve_campaign_cost(ledger, "c", "a", "sources-consult", p["a"], 1)
            report(root, p["a"])
            with closing(sqlite3.connect(ledger)) as db:
                db.execute("CREATE TRIGGER fail_update BEFORE UPDATE ON attempts BEGIN SELECT RAISE(FAIL,'injected'); END")
                db.commit()
            from argparse import Namespace
            with self.assertRaises(ValueError):
                finish_cli_dispatch(Namespace(campaign_ledger=ledger, campaign_id="c", campaign_attempt="a"), "completed")
            with closing(sqlite3.connect(ledger)) as db:
                db.execute("DROP TRIGGER fail_update")
                db.commit()
            backup = Path(tmp) / "backup"
            result = recover_campaign(ledger, "c", root, backup_dir=backup, apply=True, confirm_quiescent=True)
            self.assertEqual(result["changes"], {"a": "completed"})
            self.assertTrue((backup / "manifest.json").is_file())
            self.assertEqual(inspect_campaign(backup / "ledger.sqlite", "c")["attempts"]["a"], "reserved")
            self.assertFalse(recover_campaign(ledger, "c", root, backup_dir=backup,
                                              apply=True, confirm_quiescent=True)["applied"])
            self.assertEqual(inspect_campaign(ledger, "c")["requests_remaining"], 3)

    def test_tampered_report_and_missing_consent_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, ledger, p = fixture(Path(tmp))
            reserve_campaign_cost(ledger, "c", "a", "sources-consult", p["a"], 1)
            report(root, p["a"])
            with self.assertRaises(ValueError):
                recover_campaign(ledger, "c", root, backup_dir=Path(tmp) / "backup", apply=True)
            (root / "native.json").write_text(json.dumps({"plan_sha256": _digest(p["a"]), "attempts": []}))
            with self.assertRaises(ValueError):
                recover_campaign(ledger, "c", root, backup_dir=Path(tmp) / "backup", apply=True, confirm_quiescent=True)
            self.assertEqual(inspect_campaign(ledger, "c")["attempts"]["a"], "reserved")
            self.assertFalse((Path(tmp) / "backup").exists())

    def test_cli_audit_is_read_only_and_corruption_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, ledger, _ = fixture(Path(tmp))
            before = ledger.read_bytes()
            cmd = [sys.executable, "-m", "caduti_fonti_report.memoria_cli", "bibliography", "campaign-audit",
                   "--database", str(ledger), "--campaign-id", "c"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertEqual(json.loads(result.stdout)["integrity"], ["ok"])
            self.assertEqual(before, ledger.read_bytes())
            broken = Path(tmp) / "broken.sqlite"
            broken.write_bytes(b"not a sqlite database")
            cmd[cmd.index(str(ledger))] = str(broken)
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["status"], "NO-GO")
            self.assertEqual(broken.read_bytes(), b"not a sqlite database")

    def test_cli_campaign_audit_aggregates_failures_and_empty_results_as_no_go(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, ledger, _ = fixture(Path(tmp))
            args = build_parser().parse_args(["bibliography", "campaign-audit", "--database", str(ledger)])
            with patch("caduti_fonti_report.document_analysis.campaign_recovery.inspect_campaigns",
                       return_value=[{"campaign_id": "c", "status": "NO-GO"}]):
                output = io.StringIO()
                with redirect_stdout(output):
                    result = args.handler(args)
            self.assertEqual(result, 2)
            self.assertEqual(json.loads(output.getvalue())["status"], "NO-GO")
            with patch("caduti_fonti_report.document_analysis.campaign_recovery.inspect_campaigns",
                       return_value=[]):
                output = io.StringIO()
                with redirect_stdout(output):
                    result = args.handler(args)
            self.assertEqual(result, 2)
            self.assertEqual(json.loads(output.getvalue())["status"], "NO-GO")

    def test_checkpoint_tampering_blocks_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, ledger, p = fixture(Path(tmp))
            reserve_campaign_cost(ledger, "c", "a", "sources-consult", p["a"], 1)
            with closing(sqlite3.connect(ledger)) as db:
                db.execute("UPDATE campaign_memory_versions SET payload='{}'")
                db.commit()
            self.assertEqual(inspect_campaign(ledger, "c")["status"], "NO-GO")
            result = recover_campaign(ledger, "c", root, backup_dir=Path(tmp) / "backup",
                                      apply=True, confirm_quiescent=True)
            self.assertEqual(result["status"], "NO-GO")
            self.assertFalse((Path(tmp) / "backup").exists())

    def test_partial_debit_blocks_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, ledger, p = fixture(Path(tmp))
            reserve_campaign_cost(ledger, "c", "a", "sources-consult", p["a"], 1)
            with closing(sqlite3.connect(ledger)) as db:
                db.execute("DELETE FROM requests")
                db.commit()
            self.assertEqual(inspect_campaign(ledger, "c")["status"], "NO-GO")


if __name__ == "__main__":
    unittest.main()
