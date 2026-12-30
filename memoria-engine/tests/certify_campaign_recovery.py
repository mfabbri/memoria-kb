"""Independent subprocess certification using disposable, offline ledgers."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

from tests.test_campaign_recovery import fixture


WORKER = r"""
import json, os, sys
from pathlib import Path
from tests.test_campaign_recovery import report
from caduti_fonti_report.document_analysis.bibliographic_discovery import reserve_campaign_cost, finish_cli_dispatch
from argparse import Namespace
root, ledger, phase = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
payload = json.loads((root / 'a-plan.json').read_text())
assert reserve_campaign_cost(ledger, 'c', 'a', 'sources-consult', payload, 1)['status'] == 'reserved'
if phase == 'reserved': os._exit(71)
(root / 'executed.marker').write_text('offline simulated execution')
if phase == 'executed': os._exit(72)
report(root, payload)
if phase == 'report': os._exit(73)
import sqlite3
with sqlite3.connect(ledger) as db:
    db.execute("CREATE TRIGGER fail_update BEFORE UPDATE ON attempts BEGIN SELECT RAISE(FAIL,'injected'); END")
try:
    finish_cli_dispatch(Namespace(campaign_ledger=ledger,campaign_id='c',campaign_attempt='a'),'completed')
except ValueError:
    os._exit(74)
raise RuntimeError('fault injection did not fire')
"""


def main():
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(Path(__file__).resolve().parent),
                                        str(Path(__file__).resolve().parents[1] / "code"),
                                        env.get("PYTHONPATH", "")])
    results = []
    for phase, exit_code, expected in (("reserved", 71, "indeterminate"), ("executed", 72, "indeterminate"),
                                       ("report", 73, "completed"), ("update", 74, "completed")):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root, ledger, _ = fixture(base)
            worker = subprocess.run([sys.executable, "-c", WORKER, str(root), str(ledger), phase], env=env)
            assert worker.returncode == exit_code, (phase, worker.returncode)
            if phase == "update":
                with closing(sqlite3.connect(ledger)) as db:
                    db.execute("DROP TRIGGER fail_update")
                    db.commit()
            cli = [sys.executable, "-m", "caduti_fonti_report.memoria_cli", "bibliography", "campaign-recover",
                   "--database", str(ledger), "--campaign-id", "c", "--run-root", str(root)]
            preview = subprocess.run(cli, env=env, capture_output=True, text=True, check=True)
            assert json.loads(preview.stdout)["decisions"]["a"]["decision"] == expected
            apply = subprocess.run(cli + ["--apply", "--confirm-quiescent", "--backup-dir", str(base / "backup")],
                                   env=env, capture_output=True, text=True, check=True)
            assert json.loads(apply.stdout)["applied"]
            again = subprocess.run(cli + ["--apply", "--confirm-quiescent", "--backup-dir", str(base / "unused")],
                                   env=env, capture_output=True, text=True, check=True)
            assert not json.loads(again.stdout)["applied"]
            with closing(sqlite3.connect(ledger)) as db:
                assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                assert db.execute("SELECT status FROM attempts WHERE attempt_id='a'").fetchone()[0] == expected
                assert db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 1
                assert db.execute("SELECT COUNT(*) FROM dispatch_keys").fetchone()[0] == 1
                assert db.execute("SELECT COUNT(*) FROM campaign_recovery_events").fetchone()[0] == 1
            with closing(sqlite3.connect(base / "backup" / "ledger.sqlite")) as db:
                assert db.execute("SELECT status FROM attempts WHERE attempt_id='a'").fetchone()[0] == "reserved"
            results.append({"phase": phase, "status": expected, "budget": "1/4", "idempotent": True})
    print(json.dumps({"certification": "PASS", "cases": results}, indent=2))


if __name__ == "__main__":
    main()
