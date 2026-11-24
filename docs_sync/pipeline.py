"""End-to-end local Markdown-to-GCS synchronization pipeline.

Stages:
1. Discover Markdown files from `sync_config.json`.
2. Validate strict language specifications against `schemas/language_spec.schema.json`
   and required Markdown heading structure (hard gate: blocks sync on error).
3. Compute SHA-256 digests and diff against `.docs-sync/manifest.json`.
4. Upload CREATE/UPDATE objects (and optionally delete orphans with `--delete`)
   to Google Cloud Storage via `sdk`, `gcloud`, or `dry-run` backend.
5. Persist updated local sync manifest on live runs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import datetime as _dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

from .gcs_client import GcsBackend, SyncObject, resolve_gcs_backend
from .schema_validator import (
    DEFAULT_REQUIRED_HEADINGS,
    FileValidationResult,
    load_json_schema,
    validate_markdown_file,
)


@dataclass(frozen=True)
class DiscoveredDoc:
    """A Markdown source discovered from pipeline configuration."""

    local_path: Path
    relative_path: str
    source_name: str
    strict_schema: bool
    remote_subdir: str


@dataclass(frozen=True)
class DiffEntry:
    """Planned synchronization action for a single document."""

    action: str  # "CREATE" | "UPDATE" | "SKIP" | "DELETE"
    relative_path: str
    gcs_uri: str
    sha256: str | None = None
    previous_sha256: str | None = None
    sync_object: SyncObject | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "relative_path": self.relative_path,
            "gcs_uri": self.gcs_uri,
            "sha256": self.sha256,
            "previous_sha256": self.previous_sha256,
        }


@dataclass
class SyncReport:
    """Structured result of a pipeline run."""

    dry_run: bool
    backend: str
    bucket: str
    prefix: str
    validation_passed: bool
    validation_results: list[FileValidationResult] = field(default_factory=list)
    diff_entries: list[DiffEntry] = field(default_factory=list)
    executed_operations: list[dict[str, Any]] = field(default_factory=list)
    manifest_updated: bool = False

    def to_dict(self) -> dict[str, Any]:
        counts = {"CREATE": 0, "UPDATE": 0, "SKIP": 0, "DELETE": 0}
        for entry in self.diff_entries:
            counts[entry.action] = counts.get(entry.action, 0) + 1
        return {
            "dry_run": self.dry_run,
            "backend": self.backend,
            "bucket": self.bucket,
            "prefix": self.prefix,
            "validation_passed": self.validation_passed,
            "summary": counts,
            "validation": [r.to_dict() for r in self.validation_results],
            "plan": [e.to_dict() for e in self.diff_entries],
            "executed": self.executed_operations,
            "manifest_updated": self.manifest_updated,
        }


def load_config(config_path: Path) -> dict[str, Any]:
    """Load `sync_config.json` from disk."""
    with config_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 checksum of a file."""
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def get_git_commit_sha(repo_root: Path) -> str:
    """Return current HEAD commit SHA if Git is installed and repo initialized."""
    git_bin = shutil.which("git")
    if not git_bin:
        return "untracked"
    proc = subprocess.run(
        [git_bin, "rev-parse", "--short", "HEAD"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    return "untracked"


def discover_documents(
    repo_root: Path,
    config: dict[str, Any],
    explicit_paths: list[Path] | None = None,
) -> list[DiscoveredDoc]:
    """Discover Markdown documents to validate and sync."""
    docs: list[DiscoveredDoc] = []
    seen: set[Path] = set()

    if explicit_paths:
        for raw_path in explicit_paths:
            resolved = (repo_root / raw_path).resolve() if not raw_path.is_absolute() else raw_path.resolve()
            candidates = sorted(resolved.rglob("*.md")) if resolved.is_dir() else [resolved]
            for path in candidates:
                if path in seen:
                    continue
                seen.add(path)
                try:
                    rel = path.relative_to(repo_root.resolve()).as_posix()
                except ValueError:
                    rel = path.name
                is_spec = rel.startswith("docs/specs/") or "spec" in path.name.lower()
                docs.append(
                    DiscoveredDoc(
                        local_path=path,
                        relative_path=rel,
                        source_name="explicit",
                        strict_schema=is_spec,
                        remote_subdir="specs" if is_spec else "misc",
                    )
                )
        return docs

    for source in config.get("sources", []):
        name = source.get("name", "unnamed")
        strict = bool(source.get("strict_schema", False))
        remote_subdir = source.get("remote_subdir", "").strip("/")

        matched: list[Path] = []
        if "glob" in source:
            matched.extend(sorted(repo_root.glob(source["glob"])))
        for file_rel in source.get("files", []):
            candidate = repo_root / file_rel
            if candidate.is_file():
                matched.append(candidate)

        for path in matched:
            resolved = path.resolve()
            if resolved in seen or not resolved.is_file():
                continue
            seen.add(resolved)
            rel = resolved.relative_to(repo_root.resolve()).as_posix()
            docs.append(
                DiscoveredDoc(
                    local_path=resolved,
                    relative_path=rel,
                    source_name=name,
                    strict_schema=strict,
                    remote_subdir=remote_subdir,
                )
            )

    return docs


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    """Load the local sync manifest if it exists."""
    if not manifest_path.is_file():
        return {"version": "1.0.0", "updated_at": None, "files": {}}
    with manifest_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    """Write the local sync manifest atomically."""
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = manifest_path.with_suffix(".tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
        fh.write("\n")
    tmp_path.replace(manifest_path)


def _compute_object_name(
    prefix: str,
    doc: DiscoveredDoc,
    frontmatter: dict[str, Any] | None,
) -> str:
    clean_prefix = prefix.strip("/")
    # Strict specs may declare an explicit relative `sync_target` in frontmatter
    if frontmatter and isinstance(frontmatter.get("sync_target"), str):
        target_rel = frontmatter["sync_target"].strip("/")
        return f"{clean_prefix}/{target_rel}" if clean_prefix else target_rel

    subdir = doc.remote_subdir.strip("/")
    filename = doc.local_path.name
    parts = [p for p in (clean_prefix, subdir, filename) if p]
    return "/".join(parts)


def validate_documents(
    repo_root: Path,
    config: dict[str, Any],
    explicit_paths: list[Path] | None = None,
) -> tuple[list[DiscoveredDoc], list[FileValidationResult]]:
    """Discover and validate Markdown documents against the strict schema."""
    schema_path = repo_root / config.get("schema_path", "schemas/language_spec.schema.json")
    schema = load_json_schema(schema_path)
    required_headings = tuple(config.get("required_headings", DEFAULT_REQUIRED_HEADINGS))

    docs = discover_documents(repo_root, config, explicit_paths=explicit_paths)
    results: list[FileValidationResult] = []
    for doc in docs:
        res = validate_markdown_file(
            doc.local_path,
            schema,
            strict_schema=doc.strict_schema,
            required_headings=required_headings,
        )
        results.append(res)
    return docs, results


def compute_sync_plan(
    repo_root: Path,
    config: dict[str, Any],
    docs: list[DiscoveredDoc],
    validation_results: list[FileValidationResult],
    *,
    bucket: str,
    prefix: str,
    force: bool = False,
    delete_orphans: bool = False,
) -> list[DiffEntry]:
    """Compare local Markdown files against the local manifest to build a sync plan."""
    manifest_path = repo_root / config.get("manifest_path", ".docs-sync/manifest.json")
    manifest = load_manifest(manifest_path)
    tracked_files: dict[str, Any] = manifest.get("files", {})

    gcs_cfg = config.get("gcs", {})
    content_type = gcs_cfg.get("content_type", "text/markdown; charset=utf-8")
    cache_control = gcs_cfg.get("cache_control", "public, max-age=300")
    git_commit = get_git_commit_sha(repo_root)

    entries: list[DiffEntry] = []
    active_rel_paths: set[str] = set()

    for doc, val_res in zip(docs, validation_results):
        active_rel_paths.add(doc.relative_path)
        digest = sha256_file(doc.local_path)
        object_name = _compute_object_name(prefix, doc, val_res.frontmatter)
        gcs_uri = f"gs://{bucket}/{object_name}"

        metadata: dict[str, str] = {
            "sha256": digest,
            "source_path": doc.relative_path,
            "git_commit": git_commit,
        }
        if val_res.frontmatter:
            if val_res.frontmatter.get("spec_id"):
                metadata["spec_id"] = str(val_res.frontmatter["spec_id"])
            if val_res.frontmatter.get("version"):
                metadata["spec_version"] = str(val_res.frontmatter["version"])
            if val_res.frontmatter.get("status"):
                metadata["spec_status"] = str(val_res.frontmatter["status"])

        sync_obj = SyncObject(
            local_path=doc.local_path,
            relative_path=doc.relative_path,
            bucket=bucket,
            object_name=object_name,
            sha256=digest,
            size_bytes=doc.local_path.stat().st_size,
            content_type=content_type,
            cache_control=cache_control,
            metadata=metadata,
        )

        prev = tracked_files.get(doc.relative_path)
        prev_sha = prev.get("sha256") if isinstance(prev, dict) else None
        prev_uri = prev.get("gcs_uri") if isinstance(prev, dict) else None

        if prev is None:
            action = "CREATE"
        elif force or prev_sha != digest or prev_uri != gcs_uri:
            action = "UPDATE"
        else:
            action = "SKIP"

        entries.append(
            DiffEntry(
                action=action,
                relative_path=doc.relative_path,
                gcs_uri=gcs_uri,
                sha256=digest,
                previous_sha256=prev_sha,
                sync_object=sync_obj,
            )
        )

    if delete_orphans:
        for tracked_rel, tracked_meta in sorted(tracked_files.items()):
            if tracked_rel not in active_rel_paths:
                entries.append(
                    DiffEntry(
                        action="DELETE",
                        relative_path=tracked_rel,
                        gcs_uri=tracked_meta.get("gcs_uri", ""),
                        previous_sha256=tracked_meta.get("sha256"),
                    )
                )

    return entries


def run_sync_pipeline(
    repo_root: Path,
    config_path: Path,
    *,
    bucket_override: str | None = None,
    prefix_override: str | None = None,
    backend_override: str | None = None,
    backend_instance: GcsBackend | None = None,
    dry_run: bool = False,
    force: bool = False,
    delete_orphans: bool = False,
    explicit_paths: list[Path] | None = None,
) -> SyncReport:
    """Execute the full validate -> diff -> sync -> manifest update pipeline."""
    config = load_config(config_path)
    gcs_cfg = config.get("gcs", {})
    bucket = (
        bucket_override
        or os.environ.get("DOCS_SYNC_GCS_BUCKET")
        or gcs_cfg.get("bucket", "lingua-codex-docs")
    )
    prefix = (
        prefix_override
        if prefix_override is not None
        else os.environ.get("DOCS_SYNC_GCS_PREFIX", gcs_cfg.get("prefix", "docs/lingua-codex"))
    )
    backend_mode = backend_override or gcs_cfg.get("backend", "auto")

    docs, val_results = validate_documents(
        repo_root,
        config,
        explicit_paths=explicit_paths,
    )
    validation_passed = all(r.is_valid for r in val_results)

    if not validation_passed:
        return SyncReport(
            dry_run=dry_run,
            backend="blocked-by-validation",
            bucket=bucket,
            prefix=prefix,
            validation_passed=False,
            validation_results=val_results,
        )

    plan = compute_sync_plan(
        repo_root,
        config,
        docs,
        val_results,
        bucket=bucket,
        prefix=prefix,
        force=force,
        delete_orphans=delete_orphans,
    )

    backend = backend_instance or resolve_gcs_backend(backend_mode, dry_run=dry_run)
    manifest_path = repo_root / config.get("manifest_path", ".docs-sync/manifest.json")
    manifest = load_manifest(manifest_path)
    tracked_files: dict[str, Any] = manifest.setdefault("files", {})

    executed: list[dict[str, Any]] = []
    now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat()
    any_mutated = False

    for entry in plan:
        if entry.action in ("CREATE", "UPDATE") and entry.sync_object is not None:
            op_res = backend.upload(entry.sync_object)
            executed.append(op_res)
            if not dry_run:
                tracked_files[entry.relative_path] = {
                    "gcs_uri": entry.gcs_uri,
                    "object_name": entry.sync_object.object_name,
                    "bucket": entry.sync_object.bucket,
                    "sha256": entry.sha256,
                    "last_synced_at": now_iso,
                    "metadata": entry.sync_object.metadata,
                }
                any_mutated = True
        elif entry.action == "DELETE":
            prev_meta = tracked_files.get(entry.relative_path, {})
            obj_name = prev_meta.get("object_name")
            obj_bucket = prev_meta.get("bucket", bucket)
            if obj_name:
                op_res = backend.delete(obj_bucket, obj_name)
                executed.append(op_res)
                if not dry_run:
                    tracked_files.pop(entry.relative_path, None)
                    any_mutated = True

    manifest_updated = False
    if not dry_run and any_mutated:
        manifest["updated_at"] = now_iso
        save_manifest(manifest_path, manifest)
        manifest_updated = True

    return SyncReport(
        dry_run=dry_run,
        backend=backend.name,
        bucket=bucket,
        prefix=prefix,
        validation_passed=True,
        validation_results=val_results,
        diff_entries=plan,
        executed_operations=executed,
        manifest_updated=manifest_updated,
    )


def watch_and_sync(
    repo_root: Path,
    config_path: Path,
    *,
    interval_seconds: float = 2.0,
    dry_run: bool = False,
    bucket_override: str | None = None,
    prefix_override: str | None = None,
    backend_override: str | None = None,
    max_cycles: int | None = None,
) -> list[SyncReport]:
    """Poll discovered Markdown files and trigger sync whenever hashes change."""
    config = load_config(config_path)
    last_snapshot: dict[str, str] = {}
    reports: list[SyncReport] = []
    cycles = 0

    while True:
        docs = discover_documents(repo_root, config)
        current_snapshot = {d.relative_path: sha256_file(d.local_path) for d in docs}
        if current_snapshot != last_snapshot:
            report = run_sync_pipeline(
                repo_root,
                config_path,
                bucket_override=bucket_override,
                prefix_override=prefix_override,
                backend_override=backend_override,
                dry_run=dry_run,
            )
            reports.append(report)
            last_snapshot = current_snapshot
        cycles += 1
        if max_cycles is not None and cycles >= max_cycles:
            break
        time.sleep(interval_seconds)

    return reports
