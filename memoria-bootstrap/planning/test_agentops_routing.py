"""Offline behavioral checks for the six-role configuration contract."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("routing_validator", HERE / "validate-codex-model-routing.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for relative in (
            Path(".codex/config.toml"),
            Path("memoria-bootstrap/planning/agentops-capabilities.json"),
            *(Path(".codex/agents") / (name.replace("_", "-") + ".toml")
              for name in validator.ROLE_NAMES),
        ):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)

    def mutate(self, relative, old, new):
        path = self.root / relative
        content = path.read_text(encoding="utf-8")
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, 1), encoding="utf-8")

    def test_valid(self):
        validator.validate_roles(self.root)

    def test_disabled(self):
        self.mutate(".codex/config.toml", "enabled = true", "enabled = false")
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)

    def test_registration_swap(self):
        self.mutate(".codex/config.toml", "agents/mmr-scanner.toml", "agents/mmr-architect.toml")
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)

    def test_missing_profile(self):
        (self.root / ".codex/agents/mmr-scanner.toml").unlink()
        with self.assertRaises(FileNotFoundError):
            validator.validate_roles(self.root)

    def test_model_drift(self):
        self.mutate(".codex/agents/mmr-scanner.toml", "gpt-6-luna", "gpt-6.2-sol")
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)

    def test_effort_drift(self):
        self.mutate(".codex/agents/mmr-architect.toml", '"medium"', '"low"')
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)

    def test_sandbox_drift(self):
        self.mutate(".codex/config.toml", '"workspace-write"', '"danger-full-access"')
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)

    def test_approval_drift(self):
        self.mutate(".codex/config.toml", '"on-request"', '"never"')
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)

    def test_contract_cannot_drop_role(self):
        path = self.root / "memoria-bootstrap/planning/agentops-capabilities.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["roles"]["mmr_architect"]
        path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)

    def test_concurrency_drift(self):
        self.mutate(".codex/config.toml", "max_concurrent_threads_per_session = 2",
                    "max_concurrent_threads_per_session = 3")
        with self.assertRaises(ValueError):
            validator.validate_roles(self.root)


if __name__ == "__main__":
    unittest.main()
