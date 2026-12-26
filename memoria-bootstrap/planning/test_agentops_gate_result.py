import unittest

from agentops_gate_result import classify_result


BASE = "a" * 40


def result(paths=None):
    return {
        "schema_version": 1,
        "local": "base_compared",
        "base": BASE,
        "review_required": [] if paths is None else paths,
        "external_enforcement": "unverified",
    }


class AgentOpsGateResultTests(unittest.TestCase):
    def test_no_protected_changes_is_pass(self):
        self.assertEqual(classify_result(result(), 0, BASE), "PASS")

    def test_protected_changes_are_review_required(self):
        self.assertEqual(
            classify_result(result(["AGENTS.md", "memoria-bootstrap/planning/agentops-operations.md"]), 2, BASE),
            "REVIEW_REQUIRED",
        )

    def test_checker_error_json_is_fail(self):
        payload = {"schema_version": 1, "error": "missing base"}
        with self.assertRaises(ValueError):
            classify_result(payload, 2, BASE)

    def test_malformed_contracts_are_fail(self):
        invalid = (
            (None, 0, BASE),
            ({**result(), "schema_version": 2}, 0, BASE),
            ({**result(), "base": "b" * 40}, 0, BASE),
            ({**result(), "review_required": "AGENTS.md"}, 2, BASE),
            ({**result(), "review_required": [""]}, 2, BASE),
            ({**result(), "review_required": ["AGENTS.md", "AGENTS.md"]}, 2, BASE),
        )
        for payload, code, base in invalid:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    classify_result(payload, code, base)

    def test_inconsistent_exit_codes_are_fail(self):
        for payload, code in ((result(), 2), (result(["AGENTS.md"]), 0), (result(), 1)):
            with self.subTest(code=code, paths=payload["review_required"]):
                with self.assertRaises(ValueError):
                    classify_result(payload, code, BASE)


if __name__ == "__main__":
    unittest.main()