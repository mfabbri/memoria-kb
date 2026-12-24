from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import unittest
import uuid
from contextlib import closing, redirect_stdout
from dataclasses import asdict
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

from caduti_fonti_report.document_analysis.online_source_acquisition import (
    acquire_online_source_document,
    acquisition_summary,
)
from caduti_fonti_report.document_analysis.online_source_registration import (
    register_acquired_online_source_document,
    register_online_source_document,
)
from caduti_fonti_report.document_analysis.source_document_enrichment import enrich_source_document_from_capture
from caduti_fonti_report.memoria_cli import main
from caduti_fonti_report.models import SourceDocument
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class OnlineSourceRegistrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1] / ".tmp-tests" / ("online-registration-" + uuid.uuid4().hex)
        self.root.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.database = self.root / "evidence.sqlite"
        SQLiteEvidenceStore(self.database).init_schema()
        self.registry = self.root / "sources.yml"
        self.registry.write_text("enabled_sources:\n  - memorie_locali\n", encoding="utf-8")
        self.args = {"database_path": self.database, "source_id": "memorie_locali",
            "document_id": "doc:online:1", "title": "Purocielo source page",
            "url": "https://example.org/purocielo", "access_date": "2026-11-07",
            "sources_registry": self.registry, "timestamp": "2026-11-07T21:00:00Z"}

    def _captured_report(self, *, include_image: bool = False) -> tuple[Path, list[dict]]:
        documents = [SourceDocument(
            document_id=f"memorie_locali:detail:{index}", source_id="memorie_locali",
            title="Same name", url=f"https://example.org/detail/{index}",
            access_date="2026-11-28", raw_text=(f"Same name detail {index} with source evidence.\n"
                                                  "Second line of the detail."),
        ) for index in (1, 2)]
        if include_image:
            documents[1].metadata["partigiani_italia_image_urls_json"] = json.dumps([
                {"url": "https://example.org/image/2a.jpg", "alt": "Same name scan recto"},
                {"url": "https://example.org/image/2b.jpg", "alt": "Same name scan verso"},
            ])
        acquired = [acquire_online_source_document(
            document=document, root_dir=self.root / "acquired", profile_slug="same-name",
            profile_id="person:synthetic:same-name",
            image_fetcher=lambda _url: (b"\xff\xd8fixture\xff\xd9", "image/jpeg"),
        ) for document in documents]
        report = {
            "input_mode": "person_profiles_jsonld",
            "source_selection": {"selected_source_ids": ["memorie_locali"]},
            "acquired_documents_summary": acquisition_summary(acquired),
            "profiles": [{"profile_id": "person:synthetic:same-name", "results": [
                {"profile_id": "person:synthetic:same-name", "documents": [asdict(document)],
                 "acquired_documents": [item],
                 "claims": ([{"claim_id": "claim:synthetic:detail:2", "subject_id": "person:synthetic:same-name",
                             "field": "person.name", "value": "Same name", "normalized_value": "same name",
                             "source_document_id": document.document_id, "source_url": document.url,
                             "quote": "Same name detail 2", "extraction_method": "synthetic_fixture",
                             "confidence": 0.8, "review_status": "unreviewed",
                             "created_at": "2026-11-28T21:00:00Z"}] if document.document_id.endswith(":2") else [])}
                for document, item in zip(documents, acquired, strict=True)
            ]}],
        }
        path = self.root / "report.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return path, acquired

    def test_captured_text_preview_apply_retry_and_tamper_via_launcher(self) -> None:
        report, acquired = self._captured_report()
        launcher = Path(sys.executable).with_name("memoria.exe")
        self.assertTrue(launcher.is_file())
        command = [str(launcher), "documents", "register-online-source",
                   "--database", str(self.database), "--sources-registry", str(self.registry),
                   "--source-report", str(report), "--profile-id", "person:synthetic:same-name",
                   "--document-id", "memorie_locali:detail:2"]
        preview = subprocess.run(command, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(preview.stdout)["status"], "would_register")
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 0)
        applied = subprocess.run([*command, "--apply"], capture_output=True, text=True, check=True)
        payload = json.loads(applied.stdout)
        self.assertEqual(payload["status"], "registered")
        self.assertEqual(payload["source_document"]["document_id"], "memorie_locali:detail:2")
        self.assertEqual(payload["source_document"]["content_hash"], acquired[1]["content_hash"])
        self.assertEqual(payload["source_document"]["metadata"]["source_report_sha256"],
                         hashlib.sha256(report.read_bytes()).hexdigest())
        retry = subprocess.run([*command, "--apply"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(retry.stdout)["status"], "already_registered")
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT document_id FROM source_documents").fetchall()[0][0],
                             "memorie_locali:detail:2")
        text_path = Path(acquired[0]["file"])
        text_path.write_bytes(text_path.read_bytes() + b" ")
        failed = subprocess.run([*command[:-1], "memorie_locali:detail:1", "--apply"], capture_output=True, text=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("serialization", failed.stderr)
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 1)

    def test_captured_registration_rejects_manual_collision_and_sidecar_change(self) -> None:
        report, acquired = self._captured_report()
        selected = {"database_path": self.database, "source_report": report,
                    "profile_id": "person:synthetic:same-name", "document_id": "memorie_locali:detail:1",
                    "sources_registry": self.registry, "timestamp": "2026-11-28T21:00:00Z"}
        register_online_source_document(
            database_path=self.database, source_id="memorie_locali", document_id="memorie_locali:detail:1",
            title="Same name", url="https://example.org/detail/1", access_date="2026-11-28",
            sources_registry=self.registry, timestamp="2026-11-28T21:00:00Z", apply=True,
        )
        with self.assertRaisesRegex(ValueError, "refusing overwrite"):
            register_acquired_online_source_document(**selected, apply=True)
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT local_path FROM source_documents").fetchone()[0], "")
        sidecar = Path(acquired[1]["sidecar"])
        sidecar.write_bytes(sidecar.read_bytes().replace(b"online_detail_document", b"wrong_document_type"))
        with self.assertRaisesRegex(ValueError, "sidecar"):
            register_acquired_online_source_document(**{**selected, "document_id": "memorie_locali:detail:2"})
        sidecar.write_bytes(b"metadata: [unterminated")
        with self.assertRaisesRegex(ValueError, "invalid YAML"):
            register_acquired_online_source_document(**{**selected, "document_id": "memorie_locali:detail:2"})

    def test_excerpt_enrichment_preserves_identity_associations_and_history(self) -> None:
        report, acquired = self._captured_report()
        selected_id = "memorie_locali:detail:2"
        register_online_source_document(
            database_path=self.database, source_id="memorie_locali", document_id=selected_id,
            title="Same name", url="https://example.org/detail/2", access_date="2026-11-28",
            sources_registry=self.registry, timestamp="2026-11-28T21:00:00Z", apply=True)
        with closing(SQLiteEvidenceStore(self.database).connect()) as db, db:
            db.execute("INSERT INTO evidence_import_batches VALUES (?,?,?,?,?,?,?)", (
                "association-batch", "association-run", "2026-11-28T21:00:00Z", "fixture", 1,
                "association-hash", json.dumps({"@type": "EvidenceImportBatch"})))
            db.execute("INSERT INTO evidence_records VALUES (?,?,?,?,?,?,?,?,?)", (
                "association:existing", "association-batch", "association-run",
                "source_research_association", None, selected_id, "unreviewed", "association-hash",
                json.dumps({"@type": "SourceDocumentResearchAssociation", "source_document_id": selected_id,
                            "scope_id": "research:fixture", "review_status": "unreviewed"})))
        args = {"database_path": self.database, "source_report": report,
                "profile_id": "person:synthetic:same-name", "document_id": selected_id,
                "sources_registry": self.registry}
        before = self.database.read_bytes()
        preview = enrich_source_document_from_capture(**args)
        self.assertEqual(preview["status"], "would_enrich")
        self.assertEqual(before, self.database.read_bytes())
        applied = enrich_source_document_from_capture(**args, apply=True,
            expected_preview_sha256=preview["preview_sha256"])
        self.assertEqual(applied["status"], "enriched")
        document = applied["source_document"]
        self.assertEqual(document["document_id"], selected_id)
        self.assertEqual(document["local_path"], acquired[1]["file"])
        self.assertEqual(document["content_hash"], acquired[1]["content_hash"])
        self.assertFalse(document["metadata"]["claim_eligible"])
        self.assertEqual(document["metadata"]["capture_status"], "complete")
        self.assertEqual(enrich_source_document_from_capture(**args, apply=True,
            expected_preview_sha256=preview["preview_sha256"])["status"], "already_enriched")
        with closing(SQLiteEvidenceStore(self.database).connect()) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM source_documents WHERE document_id=?", (selected_id,)).fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM evidence_records WHERE record_id='association:existing'").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM evidence_records WHERE record_kind='source_document_acquisition'").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM search_runs WHERE run_id LIKE 'source-acquisition-enrichment:%'").fetchone()[0], 1)

    def test_excerpt_enrichment_rejects_identity_and_capture_conflicts(self) -> None:
        report, _ = self._captured_report()
        selected_id = "memorie_locali:detail:2"
        register_online_source_document(
            database_path=self.database, source_id="memorie_locali", document_id=selected_id,
            title="Different title", url="https://example.org/detail/2", access_date="2026-11-28",
            sources_registry=self.registry, timestamp="2026-11-28T21:00:00Z", apply=True)
        with self.assertRaisesRegex(ValueError, "title differs"):
            enrich_source_document_from_capture(database_path=self.database, source_report=report,
                profile_id="person:synthetic:same-name", document_id=selected_id, apply=True,
                expected_preview_sha256="0" * 64)
        with closing(SQLiteEvidenceStore(self.database).connect()) as db:
            self.assertEqual(db.execute("SELECT local_path FROM source_documents WHERE document_id=?", (selected_id,)).fetchone()[0], "")

    def test_excerpt_enrichment_cli_preview_and_apply(self) -> None:
        report, _ = self._captured_report()
        selected_id = "memorie_locali:detail:2"
        register_online_source_document(
            database_path=self.database, source_id="memorie_locali", document_id=selected_id,
            title="Same name", url="https://example.org/detail/2", access_date="2026-11-28",
            sources_registry=self.registry, timestamp="2026-11-28T21:00:00Z", apply=True)
        command = ["documents", "enrich-source", "--database", str(self.database),
                   "--source-report", str(report), "--profile-id", "person:synthetic:same-name",
                   "--document-id", selected_id, "--sources-registry", str(self.registry)]
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main(command), 0)
        preview = json.loads(output.getvalue())
        self.assertEqual(preview["status"], "would_enrich")
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main([*command, "--apply", "--expected-preview-sha256",
                                   preview["preview_sha256"]]), 0)
        self.assertEqual(json.loads(output.getvalue())["status"], "enriched")

    def test_selected_image_requires_parent_and_keeps_non_claim_eligible_link(self) -> None:
        report, acquired = self._captured_report(include_image=True)
        launcher = Path(sys.executable).with_name("memoria.exe")
        base = [str(launcher), "documents", "register-online-source",
                "--database", str(self.database), "--sources-registry", str(self.registry),
                "--source-report", str(report), "--profile-id", "person:synthetic:same-name"]
        image_id = acquired[1]["related_documents"][0]["source_document_id"]
        image_command = [*base, "--document-id", image_id, "--image"]
        missing_parent = subprocess.run([*image_command, "--apply"], capture_output=True, text=True)
        self.assertNotEqual(missing_parent.returncode, 0)
        self.assertIn("parent", missing_parent.stderr)
        subprocess.run([*base, "--document-id", "memorie_locali:detail:2", "--apply"],
                       capture_output=True, text=True, check=True)
        preview = subprocess.run(image_command, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(preview.stdout)["status"], "would_register")
        applied = subprocess.run([*image_command, "--apply"], capture_output=True, text=True, check=True)
        document = json.loads(applied.stdout)["source_document"]
        self.assertEqual(document["document_id"], image_id)
        self.assertFalse(document["metadata"]["claim_eligible"])
        self.assertEqual(document["metadata"]["parent_source_document_id"], "memorie_locali:detail:2")
        retry = subprocess.run([*image_command, "--apply"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(retry.stdout)["status"], "already_registered")

    def test_family_registers_parent_and_images_atomically_from_launcher(self) -> None:
        report, acquired = self._captured_report(include_image=True)
        launcher = Path(sys.executable).with_name("memoria.exe")
        command = [str(launcher), "documents", "register-online-source",
                   "--database", str(self.database), "--sources-registry", str(self.registry),
                   "--source-report", str(report), "--profile-id", "person:synthetic:same-name",
                   "--document-id", "memorie_locali:detail:2", "--include-related-images"]
        preview = subprocess.run(command, capture_output=True, text=True, check=True)
        self.assertEqual(len(json.loads(preview.stdout)["source_documents"]), 3)
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 0)
        image_path = Path(acquired[1]["related_documents"][1]["file"])
        original = image_path.read_bytes()
        image_path.write_bytes(original + b"tampered")
        failed = subprocess.run([*command, "--apply"], capture_output=True, text=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("SHA-256", failed.stderr)
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 0)
        image_path.write_bytes(original)
        applied = subprocess.run([*command, "--apply"], capture_output=True, text=True, check=True)
        payload = json.loads(applied.stdout)
        self.assertEqual(payload["status"], "registered")
        self.assertEqual(len(payload["source_documents"]), 3)
        self.assertEqual([item["metadata"]["claim_eligible"] for item in payload["source_documents"]],
                         [True, False, False])
        retry = subprocess.run([*command, "--apply"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(retry.stdout)["status"], "already_registered")

    def test_enriched_parent_remains_compatible_with_t90_image_capture(self) -> None:
        report, acquired = self._captured_report(include_image=True)
        selected_id = "memorie_locali:detail:2"
        register_online_source_document(database_path=self.database, source_id="memorie_locali",
            document_id=selected_id, title="Same name", url="https://example.org/detail/2",
            access_date="2026-11-28", sources_registry=self.registry,
            timestamp="2026-11-28T21:00:00Z", apply=True)
        args = {"database_path": self.database, "source_report": report,
                "profile_id": "person:synthetic:same-name", "document_id": selected_id,
                "sources_registry": self.registry}
        preview = enrich_source_document_from_capture(**args)
        enrich_source_document_from_capture(**args, apply=True,
            expected_preview_sha256=preview["preview_sha256"])
        image_id = acquired[1]["related_documents"][0]["source_document_id"]
        from caduti_fonti_report.document_analysis.online_source_registration import (
            register_acquired_online_source_document,
        )
        result = register_acquired_online_source_document(database_path=self.database, source_report=report,
            profile_id="person:synthetic:same-name", document_id=image_id, sources_registry=self.registry,
            timestamp="2026-11-28T21:00:00Z", image=True)
        self.assertEqual(result["status"], "would_register")
        from caduti_fonti_report.document_analysis.online_source_registration import (
            register_acquired_online_source_family,
        )
        family = register_acquired_online_source_family(database_path=self.database, source_report=report,
            profile_id="person:synthetic:same-name", document_id=selected_id, sources_registry=self.registry,
            timestamp="2026-11-28T21:00:00Z", apply=True)
        self.assertEqual(family["status"], "registered")
        self.assertFalse(family["source_documents"][0]["metadata"]["claim_eligible"])
        launcher = Path(sys.executable).with_name("memoria.exe")
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 3)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM search_runs").fetchone()[0], 4)
        claims_dir = self.root / "claims"
        subprocess.run([str(launcher), "review", "claims-build", "--report-json", str(report),
                        "--profile-id", "person:synthetic:same-name", "--source-document-id",
                        "memorie_locali:detail:2", "--output-dir", str(claims_dir)],
                       capture_output=True, text=True, check=True)
        extracted = subprocess.run([str(launcher), "documents", "text-extract", "--metadata-json",
                                    acquired[1]["sidecar"], "--raw-root", str(self.root), "--output-dir",
                                    str(self.root / "processed-text")],
                                   capture_output=True, text=True, check=True)
        text_path = json.loads(extracted.stdout)["documents"][0]["text_path"]
        quote_dir = self.root / "quote-check"
        subprocess.run([str(launcher), "review", "evidence-verify", "--claims-json",
                        str(claims_dir / "candidate_evidence_claims.json"), "--processed-text", text_path,
                        "--output-dir", str(quote_dir)], capture_output=True, text=True, check=True)
        quote = json.loads((quote_dir / "quote-verification.json").read_text(encoding="utf-8"))
        self.assertEqual(quote["status_counts"], {"exact_match": 1})
        preview_dir = self.root / "claims-preview"
        subprocess.run([str(launcher), "review", "claims-preview", "--claims-json",
                        str(claims_dir / "candidate_evidence_claims.json"), "--source-documents-db",
                        str(self.database), "--quote-verification", str(quote_dir / "quote-verification.json"),
                        "--output-dir", str(preview_dir)],
                       capture_output=True, text=True, check=True)
        review = json.loads((preview_dir / "candidate_claim_review_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(review["source_documents_catalog"]["resolved_document_ids"],
                         ["memorie_locali:detail:2"])

    def test_family_collision_rolls_back_every_new_document(self) -> None:
        report, acquired = self._captured_report(include_image=True)
        child_id = acquired[1]["related_documents"][1]["source_document_id"]
        register_online_source_document(
            database_path=self.database, source_id="memorie_locali", document_id=child_id,
            title="Conflicting manual excerpt", url="https://example.org/other",
            access_date="2026-11-28", sources_registry=self.registry,
            timestamp="2026-11-28T21:00:00Z", apply=True,
        )
        command = [str(Path(sys.executable).with_name("memoria.exe")), "documents", "register-online-source",
                   "--database", str(self.database), "--sources-registry", str(self.registry),
                   "--source-report", str(report), "--profile-id", "person:synthetic:same-name",
                   "--document-id", "memorie_locali:detail:2", "--include-related-images", "--apply"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refusing overwrite", result.stderr)
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT document_id FROM source_documents").fetchall()[0][0], child_id)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 1)

    def test_preview_is_read_only_and_registry_bound(self) -> None:
        report = register_online_source_document(**self.args)
        self.assertEqual(report["status"], "would_register")
        self.assertFalse(report["apply"])
        self.assertFalse(report["source_document"]["local_path"])
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM search_runs").fetchone()[0], 0)

    def test_apply_is_additive_and_identical_retry_is_idempotent(self) -> None:
        report = register_online_source_document(**self.args, apply=True)
        self.assertEqual(report["status"], "registered")
        retry = register_online_source_document(**self.args, apply=True)
        self.assertEqual(retry["status"], "already_registered")
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM source_documents").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM search_runs").fetchone()[0], 1)

    def test_existing_id_with_different_metadata_is_never_overwritten(self) -> None:
        register_online_source_document(**self.args, apply=True)
        changed = {**self.args, "title": "Different title"}
        with self.assertRaisesRegex(ValueError, "refusing overwrite"):
            register_online_source_document(**changed, apply=True)
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute("SELECT title FROM source_documents WHERE document_id='doc:online:1'").fetchone()[0],
                             "Purocielo source page")

    def test_title_correction_requires_exact_compare_and_swap_value(self) -> None:
        register_online_source_document(**self.args, apply=True)
        changed = {**self.args, "title": "Correct title"}
        with self.assertRaisesRegex(ValueError, "expected-existing-title"):
            register_online_source_document(**changed, apply=True)
        preview = register_online_source_document(
            **changed, expected_existing_title="Purocielo source page")
        self.assertEqual(preview["status"], "would_correct_title")
        result = register_online_source_document(
            **changed, expected_existing_title="Purocielo source page", apply=True)
        self.assertEqual(result["status"], "title_corrected")
        with closing(SQLiteEvidenceStore(self.database).connect()) as connection:
            self.assertEqual(connection.execute(
                "SELECT title FROM source_documents WHERE document_id='doc:online:1'").fetchone()[0],
                "Correct title")
            payload = connection.execute(
                "SELECT payload_json FROM source_documents WHERE document_id='doc:online:1'").fetchone()[0]
            self.assertEqual(__import__("json").loads(payload)["title"], "Correct title")

    def test_unenabled_source_and_non_https_url_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "not enabled"):
            register_online_source_document(**{**self.args, "source_id": "unknown"})
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            register_online_source_document(**{**self.args, "url": "http://example.org/purocielo"})

    def test_root_cli_preview_apply_and_repeat_use_no_json_input(self) -> None:
        command = ["documents", "register-online-source", "--database", str(self.database),
                   "--source-id", "memorie_locali", "--document-id", "doc:online:1",
                   "--title", "Purocielo source page", "--url", "https://example.org/purocielo",
                   "--access-date", "2026-11-07", "--sources-registry", str(self.registry)]
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main(command), 0)
        self.assertIn("would_register", output.getvalue())
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main([*command, "--apply"]), 0)
        self.assertIn("registered", output.getvalue())
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main([*command, "--apply"]), 0)
        self.assertIn("already_registered", output.getvalue())


if __name__ == "__main__":
    unittest.main()
