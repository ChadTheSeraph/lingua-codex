"""Unit and integration tests for the Markdown-to-GCS documentation sync pipeline."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from docs_sync import (
    FrontmatterError,
    GcloudCliBackend,
    GcsSdkBackend,
    extract_frontmatter,
    load_json_schema,
    run_sync_pipeline,
    validate_markdown_file,
)
from docs_sync.pipeline import get_git_commit_sha
from sync_docs import _cmd_init_hooks

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "language_spec.schema.json"
CONFIG_PATH = REPO_ROOT / "sync_config.json"


VALID_SPEC_MD = """---
spec_id: LCX-SPEC-002
title: "Test Morphology Specification"
version: 1.2.3
status: draft
language: lingua-codex
category: morphology
owners:
  - Magister
  - Probator
last_updated: 2026-11-24
sync_target: specs/lcx-spec-002-morphology.md
checksum_policy: sha256
pronunciation_standard: classical-hard-c
audit_rule_enforced: true
tags: [morphology, declension]
---

# Test Morphology Specification

## 1. Scope & Purpose

Defines morphology test rules.

## 2. Normative Specification

All nouns inflect across five declensions.

## 3. Syntax & Examples

```lcx
Probator codicem probat.
NOTE: The tester verifies the code. Indicative marks completion.
```

## 4. Compatibility & Constraints

Compatible with LCX-SPEC-001.

## 5. Changelog

- 1.2.3: Initial draft.
"""


class TestFrontmatterParser(unittest.TestCase):
    def test_extract_valid_frontmatter(self) -> None:
        parsed = extract_frontmatter(VALID_SPEC_MD)
        self.assertIsNotNone(parsed.frontmatter)
        assert parsed.frontmatter is not None
        self.assertEqual(parsed.frontmatter["spec_id"], "LCX-SPEC-002")
        self.assertEqual(parsed.frontmatter["version"], "1.2.3")
        self.assertEqual(parsed.frontmatter["owners"], ["Magister", "Probator"])
        self.assertEqual(parsed.frontmatter["tags"], ["morphology", "declension"])
        self.assertTrue(parsed.frontmatter["audit_rule_enforced"])

    def test_missing_frontmatter_returns_none(self) -> None:
        parsed = extract_frontmatter("# Just a heading\n\nBody text.\n")
        self.assertIsNone(parsed.frontmatter)
        self.assertEqual(parsed.body_start_line, 1)

    def test_unclosed_frontmatter_raises(self) -> None:
        with self.assertRaises(FrontmatterError):
            extract_frontmatter("---\nspec_id: LCX-SPEC-001\n# missing end\n")


class TestStrictSchemaValidator(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = load_json_schema(SCHEMA_PATH)

    def test_repo_canonical_spec_passes(self) -> None:
        spec_file = REPO_ROOT / "docs" / "specs" / "LCX-SPEC-001-core-grammar.md"
        res = validate_markdown_file(spec_file, self.schema, strict_schema=True)
        self.assertTrue(res.is_valid, f"Unexpected issues: {res.issues}")

    def test_rejects_extra_property_and_bad_enum(self) -> None:
        bad_md = VALID_SPEC_MD.replace("status: draft", "status: unknown_state\nextra_field: forbidden")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.md"
            p.write_text(bad_md, encoding="utf-8")
            res = validate_markdown_file(p, self.schema, strict_schema=True)
            self.assertFalse(res.is_valid)
            codes = {i.code for i in res.issues}
            self.assertTrue(
                "SCHEMA_ENUM" in codes or "SCHEMA_VIOLATION" in codes,
                f"Expected enum violation, got {res.issues}",
            )
            self.assertTrue(
                "SCHEMA_ADDITIONAL_PROPERTY" in codes or "SCHEMA_VIOLATION" in codes,
                f"Expected additionalProperties violation, got {res.issues}",
            )

    def test_rejects_h1_mismatch_missing_section_and_missing_note(self) -> None:
        broken_md = (
            VALID_SPEC_MD
            .replace("# Test Morphology Specification", "# Wrong Title")
            .replace("## 5. Changelog", "## 5. Notes")
            .replace("NOTE: The tester verifies the code. Indicative marks completion.\n", "")
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "broken_struct.md"
            p.write_text(broken_md, encoding="utf-8")
            res = validate_markdown_file(p, self.schema, strict_schema=True)
            self.assertFalse(res.is_valid)
            codes = {i.code for i in res.issues}
            self.assertIn("MD_H1_MISMATCH", codes)
            self.assertIn("MD_MISSING_SECTION", codes)
            self.assertIn("LCX_MISSING_NOTE", codes)


class TestSyncPipelineAndBackends(unittest.TestCase):
    def _create_temp_workspace(self, tmp_dir: Path) -> tuple[Path, Path]:
        (tmp_dir / "schemas").mkdir()
        (tmp_dir / "docs" / "specs").mkdir(parents=True)
        (tmp_dir / "schemas" / "language_spec.schema.json").write_text(
            SCHEMA_PATH.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (tmp_dir / "docs" / "specs" / "LCX-SPEC-002.md").write_text(
            VALID_SPEC_MD,
            encoding="utf-8",
        )
        cfg = {
            "version": "1.0.0",
            "gcs": {
                "bucket": "test-lingua-bucket",
                "prefix": "docs/test",
                "backend": "sdk",
                "content_type": "text/markdown; charset=utf-8",
                "cache_control": "public, max-age=60",
            },
            "schema_path": "schemas/language_spec.schema.json",
            "manifest_path": ".docs-sync/manifest.json",
            "sources": [
                {
                    "name": "language-specs",
                    "glob": "docs/specs/**/*.md",
                    "strict_schema": True,
                    "remote_subdir": "specs",
                }
            ],
        }
        cfg_path = tmp_dir / "sync_config.json"
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        return tmp_dir, cfg_path

    def test_incremental_sync_lifecycle_with_mock_sdk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, cfg_path = self._create_temp_workspace(Path(tmp))

            # Build mocked google-cloud-storage client
            mock_blob = MagicMock()
            mock_blob.generation = "1001"
            mock_bucket = MagicMock()
            mock_bucket.blob.return_value = mock_blob
            mock_client = MagicMock()
            mock_client.bucket.return_value = mock_bucket
            backend = GcsSdkBackend(client=mock_client)

            # 1. First run -> CREATE
            rep1 = run_sync_pipeline(root, cfg_path, backend_instance=backend, dry_run=False)
            self.assertTrue(rep1.validation_passed)
            self.assertTrue(rep1.manifest_updated)
            self.assertEqual([e.action for e in rep1.diff_entries], ["CREATE"])
            mock_blob.upload_from_filename.assert_called_once()
            self.assertEqual(
                rep1.diff_entries[0].gcs_uri,
                "gs://test-lingua-bucket/docs/test/specs/lcx-spec-002-morphology.md",
            )

            # 2. Second run unchanged -> SKIP
            rep2 = run_sync_pipeline(root, cfg_path, backend_instance=backend, dry_run=False)
            self.assertEqual([e.action for e in rep2.diff_entries], ["SKIP"])
            self.assertFalse(rep2.manifest_updated)
            self.assertEqual(mock_blob.upload_from_filename.call_count, 1)

            # 3. Modify file -> UPDATE
            spec_path = root / "docs" / "specs" / "LCX-SPEC-002.md"
            spec_path.write_text(VALID_SPEC_MD + "\n<!-- revised -->\n", encoding="utf-8")
            rep3 = run_sync_pipeline(root, cfg_path, backend_instance=backend, dry_run=False)
            self.assertEqual([e.action for e in rep3.diff_entries], ["UPDATE"])
            self.assertTrue(rep3.manifest_updated)
            self.assertEqual(mock_blob.upload_from_filename.call_count, 2)

            # 4. Delete local file with delete_orphans=True -> DELETE
            spec_path.unlink()
            rep4 = run_sync_pipeline(
                root,
                cfg_path,
                backend_instance=backend,
                dry_run=False,
                delete_orphans=True,
            )
            self.assertEqual([e.action for e in rep4.diff_entries], ["DELETE"])
            mock_blob.delete.assert_called_once()

    def test_validation_failure_blocks_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, cfg_path = self._create_temp_workspace(Path(tmp))
            (root / "docs" / "specs" / "LCX-SPEC-002.md").write_text(
                "# Missing Frontmatter\n",
                encoding="utf-8",
            )
            rep = run_sync_pipeline(root, cfg_path, dry_run=True)
            self.assertFalse(rep.validation_passed)
            self.assertEqual(rep.backend, "blocked-by-validation")
            self.assertEqual(rep.executed_operations, [])

    def test_gcloud_cli_backend_invocation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, cfg_path = self._create_temp_workspace(Path(tmp))
            backend = GcloudCliBackend(gcloud_bin="/usr/bin/gcloud")
            fake_proc = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
            with patch("docs_sync.gcs_client.subprocess.run", return_value=fake_proc) as mock_run:
                rep = run_sync_pipeline(root, cfg_path, backend_instance=backend, dry_run=False)
                self.assertTrue(rep.validation_passed)
                self.assertEqual(len(rep.executed_operations), 1)
                called_cmd = mock_run.call_args[0][0]
                self.assertEqual(called_cmd[:3], ["/usr/bin/gcloud", "storage", "cp"])
                self.assertTrue(any(arg.startswith("--content-type=") for arg in called_cmd))
                self.assertTrue(any(arg.startswith("--custom-metadata=") for arg in called_cmd))


class TestSyncCliSubprocess(unittest.TestCase):
    def test_cli_validate_and_dry_run_sync_json(self) -> None:
        proc_val = subprocess.run(
            [sys.executable, str(REPO_ROOT / "sync_docs.py"), "validate", "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_val.returncode, 0, proc_val.stderr + proc_val.stdout)
        val_data = json.loads(proc_val.stdout)
        self.assertTrue(val_data["valid"])
        self.assertGreaterEqual(val_data["checked"], 1)

        proc_sync = subprocess.run(
            [sys.executable, str(REPO_ROOT / "sync_docs.py"), "sync", "--dry-run", "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_sync.returncode, 0, proc_sync.stderr + proc_sync.stdout)
        sync_data = json.loads(proc_sync.stdout)
        self.assertTrue(sync_data["dry_run"])
        self.assertTrue(sync_data["validation_passed"])
        self.assertEqual(sync_data["backend"], "dry-run")
        self.assertGreaterEqual(sync_data["summary"]["CREATE"], 1)

    def test_init_hooks_and_git_commit_sha(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            subprocess.run(
                ["git", "init"],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                check=True,
            )

            rc = _cmd_init_hooks(tmp_path)
            self.assertEqual(rc, 0)

            hooks_proc = subprocess.run(
                ["git", "config", "--get", "core.hooksPath"],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(hooks_proc.stdout.strip(), ".githooks")

            subprocess.run(
                ["git", "config", "user.name", "Probator"],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                check=True,
            )
            subprocess.run(
                ["git", "config", "user.email", "probator@lingua-codex.local"],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                check=True,
            )
            (tmp_path / "dummy.txt").write_text("Probator git test\n", encoding="utf-8")
            subprocess.run(
                ["git", "add", "dummy.txt"],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                check=True,
            )
            subprocess.run(
                ["git", "-c", "commit.gpgsign=false", "commit", "--no-verify", "-m", "Initial dummy commit"],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                check=True,
            )

            sha = get_git_commit_sha(tmp_path)
            self.assertNotEqual(sha, "untracked")
            self.assertGreaterEqual(len(sha), 7)
            self.assertRegex(sha, r"^[0-9a-f]{7,}$")


if __name__ == "__main__":
    unittest.main()
