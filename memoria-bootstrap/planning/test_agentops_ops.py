import argparse
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "memoria-engine/code"))
from caduti_fonti_report import memoria_cli_ops as ops


class OperationsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.args = argparse.Namespace(role="mmr_architect", action="invoke", task="Review scope",
                                       artifact="review", stop="answer delivered", test="read-only",
                                       authorization="user request", reason="architecture trade-off",
                                       read=["AGENTS.md"], write=[], tier="standard")

    def test_handoff_receipt_is_not_runtime_proof(self):
        request = ops.agent_request(ROOT, self.directory, self.args)
        self.assertEqual(request["invocation"], "pending")
        self.assertEqual(request["runtime"], "not_verified")
        evidence = self.directory / "receipt.json"
        evidence.write_text(json.dumps({"request_id": request["request_id"], "adapter": "host_handoff",
                                        "outcome": "completed", "tool_reference": "host-call-1"}))
        result = ops.receipt(ROOT, self.directory, request["request_id"], evidence)
        self.assertEqual(result["evidence"], "partial")
        self.assertEqual(result["runtime"], "not_verified")

    def test_scope_and_budget(self):
        self.args.write = ["AGENTS.md"]
        with self.assertRaises(ValueError):
            ops.agent_request(ROOT, self.directory, self.args)
        self.args.write = []
        self.args.tier = "economy"
        with self.assertRaises(ValueError):
            ops.agent_request(ROOT, self.directory, self.args)

    def test_pending_budget(self):
        ops.agent_request(ROOT, self.directory, self.args)
        with self.assertRaises(ValueError):
            ops.agent_request(ROOT, self.directory, self.args)

    def test_receipt_must_match(self):
        request = ops.agent_request(ROOT, self.directory, self.args)
        evidence = self.directory / "receipt.json"
        evidence.write_text(json.dumps({"request_id": "wrong", "adapter": "host_handoff",
                                        "outcome": "completed", "tool_reference": "host-call-1"}))
        with self.assertRaises(ValueError):
            ops.receipt(ROOT, self.directory, request["request_id"], evidence)

    def test_usage_requires_exact_run(self):
        log = self.directory / "run.jsonl"
        events = [
            {"type": "session_meta", "payload": {"id": "run-1"}},
            {"type": "turn_context", "payload": {"model": "gpt-6-luna", "effort": "low"}},
            {"type": "event_msg", "payload": {"type": "token_count", "info": {
                "total_token_usage": {"input_tokens": 100, "cached_input_tokens": 20,
                                      "output_tokens": 10, "total_tokens": 110}}}},
        ]
        log.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
        args = argparse.Namespace(root=ROOT, ops_command="usage", run_id="run-1", log=log, tier="standard")
        result, code = ops.execute(args)
        self.assertEqual(code, 0)
        self.assertEqual(result["models"]["status"], "observed")
        self.assertEqual(result["budget"]["enforcement"], "cooperative")
        args.run_id = "other"
        with self.assertRaises(ValueError):
            ops.execute(args)

    def test_parser_registers_without_invoking_host(self):
        from caduti_fonti_report.memoria_cli_ops_group import register_ops_group
        parser = argparse.ArgumentParser()
        register_ops_group(parser.add_subparsers(required=True))
        args = parser.parse_args(["ops", "--json", "doctor"])
        self.assertEqual(args.ops_command, "doctor")


if __name__ == "__main__":
    unittest.main()
