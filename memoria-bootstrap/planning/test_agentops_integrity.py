import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("integrity", HERE / "agentops_integrity.py")
integrity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(integrity)


class IntegrityTests(unittest.TestCase):
    def test_base_detects_joint_removal(self):
        # All Git writes are confined to this synthetic temporary repository.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True)
            git("init")
            for name in ("memoria-bootstrap/planning/agentops-capabilities.json",
                         "memoria-bootstrap/planning/agentops_integrity.py",
                         ".codex/agents/mmr-architect.toml"):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes((HERE / "agentops-capabilities.json").read_bytes()
                              if name.endswith(".json") else b"original")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-m", "fixture")
            base = git("rev-parse", "HEAD").stdout.decode().strip()
            self.assertEqual(integrity.check(root, base)["review_required"], [])
            (root / ".codex/agents/mmr-architect.toml").unlink()
            (root / "memoria-bootstrap/planning/agentops_integrity.py").write_text("pass")
            changes = integrity.check(root, base)["review_required"]
            self.assertIn(".codex/agents/mmr-architect.toml", changes)
            self.assertIn("memoria-bootstrap/planning/agentops_integrity.py", changes)

    def test_missing_base_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(subprocess.CalledProcessError):
                integrity.check(Path(tmp), "missing")


if __name__ == "__main__":
    unittest.main()
