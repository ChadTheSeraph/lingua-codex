#!/usr/bin/env python3
"""Local CLI Markdown-to-GCS Synchronization Pipeline (`sync_docs.py`).

Commands:
  validate    Validate Markdown language specifications against the strict schema.
  diff        Show pending CREATE / UPDATE / SKIP / DELETE changes against GCS.
  sync        Validate and synchronize Markdown files to Google Cloud Storage.
  watch       Poll local Markdown files and run sync whenever files change.
  init-hooks  Configure Git to use `.githooks/` (requires Git to be installed).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from docs_sync import (
    GcsBackendError,
    compute_sync_plan,
    load_config,
    run_sync_pipeline,
    validate_documents,
    watch_and_sync,
)


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _print_validation_text(results: list) -> None:
    for res in results:
        status = "PASS" if res.is_valid else "FAIL"
        mode = "strict" if res.strict_schema else "general"
        print(f"[{status}] ({mode}) {res.path}")
        for issue in res.issues:
            loc = f" line {issue.line}" if issue.line else ""
            field_hint = f" [{issue.field_path}]" if issue.field_path else ""
            print(f"  - {issue.severity.upper()} {issue.code}{loc}{field_hint}: {issue.message}")


def _cmd_validate(args: argparse.Namespace, repo_root: Path, config_path: Path) -> int:
    config = load_config(config_path)
    explicit = [Path(p) for p in args.paths] if args.paths else None
    _, results = validate_documents(repo_root, config, explicit_paths=explicit)
    all_ok = all(r.is_valid for r in results)

    if args.json:
        payload = {
            "valid": all_ok,
            "checked": len(results),
            "results": [r.to_dict() for r in results],
        }
        print(json.dumps(payload, indent=2))
    else:
        _print_validation_text(results)
        passed = sum(1 for r in results if r.is_valid)
        print(f"\nValidated {len(results)} Markdown file(s): {passed} passed, {len(results) - passed} failed.")

    return 0 if all_ok else 1


def _cmd_diff(args: argparse.Namespace, repo_root: Path, config_path: Path) -> int:
    config = load_config(config_path)
    gcs_cfg = config.get("gcs", {})
    bucket = args.bucket or gcs_cfg.get("bucket", "lingua-codex-docs")
    prefix = args.prefix if args.prefix is not None else gcs_cfg.get("prefix", "docs/lingua-codex")

    docs, results = validate_documents(repo_root, config)
    if not all(r.is_valid for r in results):
        if args.json:
            print(json.dumps({"valid": False, "validation": [r.to_dict() for r in results]}, indent=2))
        else:
            print("Diff blocked: schema validation failed.\n")
            _print_validation_text(results)
        return 1

    plan = compute_sync_plan(
        repo_root,
        config,
        docs,
        results,
        bucket=bucket,
        prefix=prefix,
        force=args.force,
        delete_orphans=args.delete,
    )

    if args.json:
        print(json.dumps({"bucket": bucket, "prefix": prefix, "plan": [e.to_dict() for e in plan]}, indent=2))
    else:
        print(f"GCS Diff Plan -> gs://{bucket}/{prefix.strip('/')}")
        for entry in plan:
            short_sha = (entry.sha256 or entry.previous_sha256 or "")[:12]
            print(f"  {entry.action:<6} {entry.relative_path} -> {entry.gcs_uri} ({short_sha})")
    return 0


def _cmd_sync(args: argparse.Namespace, repo_root: Path, config_path: Path) -> int:
    explicit = [Path(p) for p in args.paths] if args.paths else None
    try:
        report = run_sync_pipeline(
            repo_root,
            config_path,
            bucket_override=args.bucket,
            prefix_override=args.prefix,
            backend_override=args.backend,
            dry_run=args.dry_run,
            force=args.force,
            delete_orphans=args.delete,
            explicit_paths=explicit,
        )
    except GcsBackendError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        if not report.validation_passed:
            print("Sync aborted: strict schema validation failed.\n")
            _print_validation_text(report.validation_results)
            return 1
        mode = "DRY-RUN" if report.dry_run else "LIVE"
        print(f"[{mode}] Sync complete via backend '{report.backend}' -> gs://{report.bucket}/{report.prefix.strip('/')}")
        for entry in report.diff_entries:
            print(f"  {entry.action:<6} {entry.relative_path} -> {entry.gcs_uri}")
        print(f"Manifest updated: {report.manifest_updated}")

    return 0 if report.validation_passed else 1


def _cmd_watch(args: argparse.Namespace, repo_root: Path, config_path: Path) -> int:
    print(f"Watching Markdown sources every {args.interval}s (dry_run={args.dry_run}). Press Ctrl+C to stop.")
    try:
        watch_and_sync(
            repo_root,
            config_path,
            interval_seconds=args.interval,
            dry_run=args.dry_run,
            bucket_override=args.bucket,
            prefix_override=args.prefix,
            backend_override=args.backend,
            max_cycles=args.max_cycles,
        )
    except KeyboardInterrupt:
        print("\nStopped watch mode.")
    except GcsBackendError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_init_hooks(repo_root: Path) -> int:
    git_bin = shutil.which("git")
    if not git_bin:
        print(
            "Git is not installed on PATH. Once Git is installed and the repository is "
            "initialized (`git init`), run:\n  git config core.hooksPath .githooks",
            file=sys.stderr,
        )
        return 2

    proc = subprocess.run(
        [git_bin, "config", "core.hooksPath", ".githooks"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(f"Failed to configure Git hooks: {proc.stderr.strip()}", file=sys.stderr)
        return proc.returncode

    print("Configured Git hooks path to `.githooks`.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sync_docs.py",
        description="Local CLI Markdown-to-GCS synchronization and strict spec validation pipeline.",
    )
    parser.add_argument(
        "--config",
        default="sync_config.json",
        help="Path to sync_config.json (default: sync_config.json).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate Markdown language specs against strict schema.")
    p_val.add_argument("paths", nargs="*", help="Optional explicit Markdown files or directories.")
    p_val.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_diff = sub.add_parser("diff", help="Compute incremental SHA-256 diff against local sync manifest.")
    p_diff.add_argument("--bucket", help="Override target GCS bucket.")
    p_diff.add_argument("--prefix", help="Override target GCS object prefix.")
    p_diff.add_argument("--force", action="store_true", help="Mark all files as UPDATE even if unchanged.")
    p_diff.add_argument("--delete", action="store_true", help="Include DELETE actions for removed tracked files.")
    p_diff.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_sync = sub.add_parser("sync", help="Validate and sync Markdown files to Google Cloud Storage.")
    p_sync.add_argument("paths", nargs="*", help="Optional explicit Markdown files or directories.")
    p_sync.add_argument("--bucket", help="Override target GCS bucket.")
    p_sync.add_argument("--prefix", help="Override target GCS object prefix.")
    p_sync.add_argument("--backend", choices=["auto", "sdk", "gcloud"], help="Force GCS backend.")
    p_sync.add_argument("--dry-run", action="store_true", help="Plan sync without contacting GCS.")
    p_sync.add_argument("--force", action="store_true", help="Re-upload even when SHA-256 matches manifest.")
    p_sync.add_argument("--delete", action="store_true", help="Delete remote objects removed locally.")
    p_sync.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_watch = sub.add_parser("watch", help="Watch local Markdown files and auto-sync on change.")
    p_watch.add_argument("--interval", type=float, default=2.0, help="Polling interval in seconds.")
    p_watch.add_argument("--bucket", help="Override target GCS bucket.")
    p_watch.add_argument("--prefix", help="Override target GCS object prefix.")
    p_watch.add_argument("--backend", choices=["auto", "sdk", "gcloud"], help="Force GCS backend.")
    p_watch.add_argument("--dry-run", action="store_true", help="Run watch loop in dry-run mode.")
    p_watch.add_argument("--max-cycles", type=int, default=None, help="Optional max polling cycles (for testing).")

    sub.add_parser("init-hooks", help="Set Git core.hooksPath to .githooks.")
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parent
    config_path = (repo_root / args.config).resolve() if not Path(args.config).is_absolute() else Path(args.config)

    if args.command == "validate":
        return _cmd_validate(args, repo_root, config_path)
    if args.command == "diff":
        return _cmd_diff(args, repo_root, config_path)
    if args.command == "sync":
        return _cmd_sync(args, repo_root, config_path)
    if args.command == "watch":
        return _cmd_watch(args, repo_root, config_path)
    if args.command == "init-hooks":
        return _cmd_init_hooks(repo_root)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
