import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from caduti_fonti_report.document_analysis.semantic_bundle import event_identity, place_identity_to_place
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class SemanticBundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = self.root / "fixture.sqlite"
        SQLiteEvidenceStore(self.db).init_schema()
        self.launcher = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")

    def write(self, name, obj):
        path = self.root / name
        path.write_text(json.dumps(obj), encoding="utf-8")
        return path

    def cli(self, *args, ok=True):
        output = self.root / (str(uuid.uuid4()) + ".json")
        result = subprocess.run([str(self.launcher), "consolidate", *map(str, args), "--output-json", str(output)],
                                capture_output=True, text=True, encoding="utf-8")
        if not ok:
            self.assertNotEqual(result.returncode, 0)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(output.read_text(encoding="utf-8"))

    def manifest(self, paths):
        return self.write("manifest.json", {"@type": "SemanticResearchBundleManifest", "artifacts": [
            {"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]})

    def test_distinct_processes(self):
        paths = [
            self.write("updates.json", {"@type": "CandidateProfileUpdateSet", "candidate_updates": [
                {"@type": "CandidateProfileUpdate", "@id": "update:1", "profile_id": "person:1",
                 "source_document_ids": ["doc:missing"], "review_status": "pending"}]}),
            self.write("relations.json", {"@type": "CandidateEntityRelationshipSet", "candidate_relationships": [
                {"@type": "CandidateEntityRelationship", "@id": "relation:1", "subject_entity_id": "doc:missing",
                 "target_entity_id": "person:1", "review_status": "unreviewed"}]}),
            self.write("patch.json", {"@type": "ProfilePatchPreviewBatch", "preview_only": True, "profile_patches": [
                {"@type": "ProfilePatch", "profile_id": "person:1", "preview_only": True}]})]
        manifest = self.manifest(paths)
        args = ("research-import", "--database", self.db, "--semantic-manifest", manifest, "--run-id", "fixture")
        before = self.db.read_bytes()
        preview = self.cli(*args)
        self.assertEqual(before, self.db.read_bytes())
        self.assertEqual(preview["unresolved_document_ids"], ["doc:missing"])
        self.cli(*args, "--apply", ok=False)
        self.assertEqual(before, self.db.read_bytes())
        digest = preview["batch"]["payload_hash"]
        applied = self.cli(*args, "--apply", "--expected-payload-hash", digest)
        self.assertEqual(applied["inserted_record_count"], 7)
        repeat = self.cli(*args, "--apply", "--expected-payload-hash", digest)
        self.assertEqual(repeat["inserted_record_count"], 0)
        view = self.cli("research-retrieve", "--database", self.db, "--profile-id", "person:1")
        self.assertEqual(len(view["candidate_profile_updates"]), 1)
        self.assertEqual(len(view["candidate_entity_relationships"]), 1)
        self.assertEqual(len(view["profile_patch_artifacts"]), 1)
        archived = [r["payload"] for r in view["stored_records"] if r["record_kind"] == "workflow_artifact"]
        self.assertTrue(any(base64.b64decode(r["original_base64"]) == paths[0].read_bytes() for r in archived))
        paths[0].write_text("{}", encoding="utf-8")
        self.cli(*args, ok=False)

    def test_identity_mapping(self):
        original = {"@type": "PlaceResearchIdentity", "@id": "place:1", "place_id": "place:1",
                    "preferred_label": "Locality", "review_status": "unreviewed", "provenance": "fixture",
                    "geometry_precision": "unknown"}
        mapped = place_identity_to_place(original)
        self.assertEqual(mapped["research_identity"], original)
        self.assertEqual(mapped["review_status"], "unreviewed")
        with self.assertRaises(ValueError):
            place_identity_to_place({**original, "place_id": "place:2"})
        self.assertEqual(event_identity({"@type": "HistoricalEvent", "@id": "event:1"}), "event:1")
        with self.assertRaises(ValueError):
            event_identity({"@type": "HistoricalEvent", "@id": "event:1", "event_id": "event:2"})

    @unittest.skipUnless(os.environ.get("SEMANTIC_REAL_MANIFEST"), "Real artifacts explicitly supplied")
    def test_supplied_artifacts_in_isolated_store(self):
        manifest = os.environ["SEMANTIC_REAL_MANIFEST"]
        index = os.environ["SEMANTIC_REAL_INDEX"]
        profiles = json.loads(os.environ["SEMANTIC_REAL_PROFILES"])
        args = ("research-import", "--database", self.db, "--semantic-manifest", manifest, "--run-id", "isolated-real")
        preview = self.cli(*args)
        self.assertEqual(preview["record_kind_counts"]["candidate_profile_update"], 29)
        self.assertEqual(preview["record_kind_counts"]["candidate_entity_relationship"], 12)
        self.assertEqual(preview["record_kind_counts"]["profile_patch_artifact"], 2)
        sha = preview["batch"]["payload_hash"]
        self.cli(*args, "--apply", "--expected-payload-hash", sha)
        self.assertEqual(self.cli(*args, "--apply", "--expected-payload-hash", sha)["inserted_record_count"], 0)
        views = [self.cli("research-retrieve", "--database", self.db, "--profile-id", p,
                          "--profiles-index", index) for p in profiles]
        self.assertTrue(all(v["canonical_profile"] for v in views))
        self.assertEqual(sum(len(v["candidate_profile_updates"]) for v in views), 29)
        self.assertEqual(sum(len(v["profile_patch_artifacts"]) for v in views), 2)
        self.assertEqual(len({r["@id"] for v in views for r in v["candidate_entity_relationships"]}), 12)
