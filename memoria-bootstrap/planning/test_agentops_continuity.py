import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "memoria-engine/code"))
from caduti_fonti_report import memoria_ops_session as sessions
from caduti_fonti_report import memoria_cli_ops as ops


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        self.state = Path(self.tmp.name) / "state"
        import subprocess
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        for doc in sessions.DOCUMENTS:
            path = self.root / doc
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# R2\n\n" + sessions.START + "\n" + sessions.END, encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=Fixture",
                        "-c", "user.email=fixture@example.invalid", "commit", "-q",
                        "--allow-empty", "-m", "fixture"], check=True)
        self.summary = {"outcome": "fixture", "next_action": "review",
                        "entries": [{"class": "evidence", "text": "observed",
                                     "provenance": "fixture"}], "updates": {}}

    def resume(self):
        return sessions.continue_session(self.root, self.state, sessions.DOCUMENTS[0], "focus")

    def test_active_and_no_checkpoint(self):
        state, source = self.resume()
        self.assertEqual(source, "roadmap")
        self.assertEqual(state["task"], "focus")
        again, source = self.resume()
        self.assertEqual((again["id"], source), (state["id"], "existing"))

    def test_closed_link_and_idempotence(self):
        state, _ = self.resume()
        sid = state["id"]
        first = sessions.checkpoint(self.root, self.state, sid, self.summary)
        self.assertEqual(first, sessions.checkpoint(self.root, self.state, sid, self.summary))
        closed = sessions.close(self.root, self.state, sid, self.summary)
        self.assertEqual(closed, sessions.close(self.root, self.state, sid, self.summary))
        self.assertEqual(closed, sessions.checkpoint(self.root, self.state, sid, self.summary))
        path = sessions.session_path(self.state, sid)
        historical = path.read_bytes()
        linked, source = self.resume()
        self.assertEqual(source, "linked")
        self.assertNotEqual(linked["id"], sid)
        self.assertEqual(linked["parent"]["summary"], self.summary)
        self.assertEqual(linked["parent"]["checkpoint_digest"], first["checkpoints"][0]["digest"])
        self.assertEqual(linked["allowed_documents"], [])
        self.assertEqual(path.read_bytes(), historical)
        with self.assertRaises(ValueError):
            sessions.checkpoint(self.root, self.state, sid, {**self.summary, "outcome": "changed"})

    def test_ambiguous_live_sessions(self):
        sessions.start(self.root, self.state, [])
        sessions.start(self.root, self.state, [])
        with self.assertRaises(ValueError):
            self.resume()

    def test_virtualized_state_is_not_empty_state(self):
        with patch.dict(os.environ, {"LOCALAPPDATA": "C:/sandbox/#!sandbox.test"}):
            with self.assertRaises(ValueError):
                sessions.state_directory(self.root)

    def test_selection_gates(self):
        work = {"project_status": "fixture", "current_focus": "human", "tasks": [
            {"id": "human", "state": "external", "gate": "human", "action": "review"},
            {"id": "blocked", "state": "executable", "gate": "open", "authorization": "user",
             "depends_on": ["human"], "action": "blocked"},
            {"id": "suspended", "state": "suspended", "gate": "open", "authorization": "old", "action": "ocr"},
            {"id": "no-consent", "state": "executable", "gate": "open", "action": "unapproved"},
            {"id": "independent", "state": "executable", "gate": "open", "authorization": "user",
             "action": "functional fixture task"}]}
        path = self.root / sessions.DOCUMENTS[1]
        def write():
            path.write_text("<!-- memoria-ops:work:start -->\n```json\n" + json.dumps(work)
                            + "\n```\n<!-- memoria-ops:work:end -->", encoding="utf-8")
        write()
        self.assertEqual(ops.roadmap(self.root)["candidate"]["id"], "independent")
        work["tasks"][-1]["gate"] = "closed"
        write()
        self.assertIsNone(ops.roadmap(self.root)["candidate"])


if __name__ == "__main__":
    unittest.main()
