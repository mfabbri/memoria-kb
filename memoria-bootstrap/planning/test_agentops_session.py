import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "sessions", ROOT / "memoria-engine/code/caduti_fonti_report/memoria_ops_session.py")
sessions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sessions)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        self.state = Path(self.tmp.name) / "state"
        self.state.mkdir()
        self.git("init")
        for doc in sessions.DOCUMENTS:
            p = self.root / doc
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("before\n" + sessions.START + "\n" + sessions.END + "\nafter\n", encoding="utf-8")
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "fixture")
        self.doc = sessions.DOCUMENTS[0]
        self.content = {"outcome": "test", "next_action": "review", "entries": [],
                        "updates": {self.doc: "status"}}

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True).stdout

    def start(self):
        return sessions.start(self.root, self.state, [self.doc])["id"]

    def test_close_and_repeat(self):
        sid = self.start()
        index = self.git("ls-files", "--stage")
        result = sessions.close(self.root, self.state, sid, self.content)
        self.assertEqual(result["status"], "closed")
        self.assertIn("status", (self.root / self.doc).read_text())
        self.assertEqual(index, self.git("ls-files", "--stage"))
        self.assertEqual(result, sessions.close(self.root, self.state, sid, self.content))
        with self.assertRaises(ValueError):
            sessions.close(self.root, self.state, sid, {**self.content, "outcome": "different"})

    def test_dirty_document_preserved(self):
        p = self.root / self.doc
        p.write_bytes(p.read_bytes() + b"preexisting")
        original = p.read_bytes()
        sid = self.start()
        result = sessions.close(self.root, self.state, sid, self.content)
        self.assertEqual(result["status"], "unconsolidated")
        self.assertEqual(p.read_bytes(), original)
        self.assertEqual(result, sessions.close(self.root, self.state, sid, self.content))

    def test_explicitly_authorized_technical_roadmap_and_ocr_playbook_update(self):
        additions = (
            "memoria-bootstrap/docs/roadmap/02-technical-roadmap.md",
            "memoria-bootstrap/docs/playbooks/codex-document-analysis-core.md",
            "memoria-bootstrap/docs/playbooks/online-source-research-review.md",
        )
        for doc in additions:
            with self.subTest(document=doc):
                sid = sessions.start(self.root, self.state, [doc])["id"]
                content = {**self.content, "updates": {doc: "explicitly authorized status"}}
                result = sessions.close(self.root, self.state, sid, content)
                self.assertEqual(result["status"], "closed")
                self.assertIn("explicitly authorized status", (self.root / doc).read_text(encoding="utf-8"))

    def test_new_allowlist_targets_still_reject_preexisting_changes(self):
        doc = "memoria-bootstrap/docs/roadmap/02-technical-roadmap.md"
        path = self.root / doc
        path.write_text(path.read_text(encoding="utf-8") + "preexisting\n", encoding="utf-8")
        original = path.read_bytes()
        sid = sessions.start(self.root, self.state, [doc])["id"]
        content = {**self.content, "updates": {doc: "must not overwrite"}}
        result = sessions.close(self.root, self.state, sid, content)
        self.assertEqual(result["status"], "unconsolidated")
        self.assertIn("pre-existing or concurrent changes", result["error"])
        self.assertEqual(path.read_bytes(), original)

    def test_allowlist_is_exact_and_start_does_not_authorize_other_documents(self):
        allowed = {
            "memoria-bootstrap/docs/current-next-increment.md",
            "memoria-bootstrap/docs/roadmap/03-research-delivery-roadmap.md",
            "memoria-bootstrap/docs/roadmap/02-technical-roadmap.md",
            "memoria-bootstrap/docs/playbooks/codex-document-analysis-core.md",
            "memoria-bootstrap/docs/playbooks/online-source-research-review.md",
        }
        self.assertEqual(set(sessions.DOCUMENTS), allowed)
        with self.assertRaisesRegex(ValueError, "Invalid document authorization"):
            sessions.start(self.root, self.state, ["memoria-bootstrap/docs/roadmap/00-roadmap-master.md"])
        with self.assertRaisesRegex(ValueError, "Invalid document authorization"):
            sessions.start(self.root, self.state,
                           ["memoria-bootstrap/docs/playbooks/online-source-research-review-copy.md"])
        self.assertFalse((self.state / "sessions").exists())

    def test_index_drift_preserved(self):
        sid = self.start()
        p = self.root / "other"
        p.write_text("staged")
        self.git("add", "other")
        index = self.git("ls-files", "--stage")
        result = sessions.close(self.root, self.state, sid, self.content)
        self.assertEqual(result["status"], "unconsolidated")
        self.assertEqual(index, self.git("ls-files", "--stage"))

    def test_preexisting_staged_and_untracked_preserved(self):
        staged = self.root / "staged"
        untracked = self.root / "untracked"
        staged.write_bytes(b"staged content")
        untracked.write_bytes(b"untracked content")
        self.git("add", "staged")
        index = self.git("ls-files", "--stage")
        sid = self.start()
        self.assertEqual(sessions.close(self.root, self.state, sid, self.content)["status"], "closed")
        self.assertEqual(index, self.git("ls-files", "--stage"))
        self.assertEqual(staged.read_bytes(), b"staged content")
        self.assertEqual(untracked.read_bytes(), b"untracked content")

    def test_failed_publish_rolls_back_own_write(self):
        sid = sessions.start(self.root, self.state, list(sessions.DOCUMENTS))["id"]
        second = self.root / sessions.DOCUMENTS[1]
        first = self.root / self.doc
        original = first.read_bytes()
        atomic = sessions.atomic
        def fail_second(path, data):
            if path == second:
                raise OSError("simulated failure")
            atomic(path, data)
        content = {**self.content, "updates": {p: "new status" for p in sessions.DOCUMENTS}}
        with patch.object(sessions, "atomic", side_effect=fail_second):
            result = sessions.close(self.root, self.state, sid, content)
        self.assertEqual(result["status"], "unconsolidated")
        self.assertEqual(first.read_bytes(), original)
        self.assertTrue(result["proposal"])

    def test_explicit_checkpoint_reopens_failed_close(self):
        sid = self.start()
        invalid = {**self.content, "updates": {"AGENTS.md": "unsafe"}}
        self.assertEqual(sessions.close(self.root, self.state, sid, invalid)["status"], "unconsolidated")
        safe = {**self.content, "updates": {}}
        state = sessions.checkpoint(self.root, self.state, sid, safe)
        self.assertEqual(state["status"], "active")
        self.assertTrue(state["previous_close_attempts"])
        self.assertEqual(sessions.close(self.root, self.state, sid, safe)["status"], "closed")

    def test_checkpoint_drift(self):
        sid = self.start()
        sessions.checkpoint(self.root, self.state, sid, self.content)
        (self.root / self.doc).write_text("changed")
        result = sessions.close(self.root, self.state, sid, self.content)
        self.assertEqual(result["status"], "unconsolidated")
        self.assertEqual((self.root / self.doc).read_text(), "changed")

    def test_unauthorized_target(self):
        sid = self.start()
        content = {**self.content, "updates": {"AGENTS.md": "unsafe"}}
        self.assertEqual(sessions.close(self.root, self.state, sid, content)["status"], "unconsolidated")

    def test_external_state_only(self):
        with self.assertRaises(ValueError):
            sessions.state_directory(self.root, self.root / "state")

    def test_symlink_rejected(self):
        p = self.root / self.doc
        p.unlink()
        try:
            p.symlink_to(self.root / sessions.DOCUMENTS[1])
        except OSError:
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            sessions.safe_document(self.root, self.doc)


if __name__ == "__main__":
    unittest.main()
