import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.memoria_cli import main

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "memoria-bootstrap/planning/r2b-campaign-plan.json"


class ResearchCampaignCliTests(unittest.TestCase):
    def test_preview_cli_is_pure_json_offline_and_reports_routes(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["sources", "campaign-preview", "--input", str(PLAN)])
        result = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertFalse(result["network_authorized"])
        self.assertFalse(result["execution_ready"])
        self.assertEqual((result["query_count"], result["source_count"]), (7, 3))
        self.assertEqual({row["status"] for row in result["routes"]}, {"blocked"})

    def test_run_without_approval_fails_before_network_or_run_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            approval = tmp / "approval.json"
            approval.write_text("{}", encoding="utf-8")
            run_dir = tmp / "run"
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["sources", "campaign-run", "--input", str(PLAN),
                             "--authorization", str(approval), "--run-dir", str(run_dir)])
            result = json.loads(output.getvalue())
            self.assertEqual(code, 2)
            self.assertEqual(result["requests_sent"], 0)
            self.assertFalse(run_dir.exists())

    def test_plan_contract_mutation_rejected_by_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            altered = Path(tmp) / "plan.json"
            plan = json.loads(PLAN.read_text(encoding="utf-8"))
            plan["sources"].pop()
            altered.write_text(json.dumps(plan), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["sources", "campaign-preview", "--input", str(altered)])
            self.assertEqual(code, 2)
            self.assertFalse(json.loads(output.getvalue())["valid"])


if __name__ == "__main__":
    unittest.main()
