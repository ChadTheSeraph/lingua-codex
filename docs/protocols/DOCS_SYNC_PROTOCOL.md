# Version Control Automated Documentation Sync Protocol

This document defines the normative protocol for validating, versioning, and synchronizing Lingua Codex Markdown specifications and documentation from local workspaces and Git repositories to **Google Cloud Storage (GCS)**.

---

## 1. Architecture Overview

```mermaid
flowchart LR
    A["Local Markdown Authoring<br/>docs/specs/*.md"] --> B["Pre-Commit Hook<br/>sync_docs.py validate"]
    B -->|Pass| C["Git Commit & Push"]
    B -->|Fail| A
    C --> D["PR Check (GitHub Actions)<br/>validate + unittest + sync --dry-run"]
    D -->|Merge to main| E["CI Live Sync (WIF Auth)<br/>gs://&lt;bucket&gt;/docs/lingua-codex/prod/"]
    C -->|Tag vX.Y.Z| F["Immutable Release Snapshot<br/>gs://&lt;bucket&gt;/docs/lingua-codex/releases/vX.Y.Z/"]
```

---

## 2. Strict Schema Gate

All files matching `docs/specs/**/*.md` are governed by `schemas/language_spec.schema.json` and MUST satisfy:

1. **YAML Frontmatter Contract**:
   - Required fields: `spec_id`, `title`, `version`, `status`, `language`, `category`, `owners`, `last_updated`, `sync_target`, `checksum_policy`.
   - `additionalProperties: false` — undocumented metadata keys are rejected.
2. **Canonical Markdown Structure**:
   - Top-level `# <title>` H1 heading matching frontmatter `title`.
   - Five required H2 sections in exact order:
     1. `## 1. Scope & Purpose`
     2. `## 2. Normative Specification`
     3. `## 3. Syntax & Examples`
     4. `## 4. Compatibility & Constraints`
     5. `## 5. Changelog`
3. **Lingua Codex Human Audit Rule**:
   - Inside every fenced ```` ```lcx ```` block, each Latin line MUST be immediately followed by a non-empty `NOTE:` line.

**Hard Gate Rule**: If any file fails validation, `sync_docs.py sync` exits with code `1` and performs **zero** GCS uploads.

---

## 3. Local CLI Synchronization Pipeline

Configuration lives in `sync_config.json` (bucket and prefix can be overridden via `DOCS_SYNC_GCS_BUCKET`, `DOCS_SYNC_GCS_PREFIX`, or CLI flags).

### Standard Commands

| Operation | Command | Behavior |
| :--- | :--- | :--- |
| Validate specs | `python sync_docs.py validate` | Validates all configured Markdown files; returns exit code `0` or `1`. |
| Preview SHA-256 diff | `python sync_docs.py diff` | Compares local SHA-256 hashes against `.docs-sync/manifest.json`. |
| Dry-run GCS sync | `python sync_docs.py sync --dry-run` | Runs full validation + diff + upload plan with zero network calls. |
| Live GCS sync | `python sync_docs.py sync` | Uploads `CREATE`/`UPDATE` objects via `google-cloud-storage` SDK (or `gcloud storage` fallback) and updates `.docs-sync/manifest.json`. |
| Local watch mode | `python sync_docs.py watch --interval 2.0` | Polls Markdown sources and triggers sync automatically on file edits. |
| Install Git hooks | `python sync_docs.py init-hooks` | Runs `git config core.hooksPath .githooks`. |

### Object Metadata & Integrity

Every uploaded GCS object is written with:
- `Content-Type: text/markdown; charset=utf-8`
- `Cache-Control: public, max-age=300`
- Custom metadata: `sha256`, `source_path`, `git_commit`, plus `spec_id`, `spec_version`, and `spec_status` for strict specifications.

---

## 4. Version Control & Branching Promotion Rules

| Git Event | Trigger | Target GCS Prefix | Destructive Delete? |
| :--- | :--- | :--- | :--- |
| Local `git commit` | `.githooks/pre-commit` | Local validation only (blocks invalid specs) | No |
| Local post-commit | `.githooks/post-commit` | Runs `diff` (or live `sync` only when `DOCS_SYNC_AUTO_PUSH=1`) | No |
| Pull Request (`pull_request`) | `.github/workflows/docs-sync.yml` | Dry-run plan against `prod/` | No |
| Merge to `main` (`push`) | `.github/workflows/docs-sync.yml` | `gs://<bucket>/docs/lingua-codex/prod/` | Opt-in (`--delete` disabled by default) |
| Release tag (`v*`) | `.github/workflows/docs-sync.yml` | `gs://<bucket>/docs/lingua-codex/releases/<tag>/` | Never (immutable snapshot) |

---

## 5. Security, Immutability, & Rollback

1. **Authentication**:
   - Local development: Application Default Credentials (`gcloud auth application-default login`).
   - CI/CD: GitHub Actions **Workload Identity Federation (WIF)** via `google-github-actions/auth@v2`. Static service account JSON keys MUST NOT be committed to Git.
2. **Bucket Hardening (Recommended)**:
   - Enable **Uniform Bucket-Level Access (UBLA)** and **Public Access Prevention (PAP)** on the GCS bucket.
   - Enable **GCS Object Versioning** and **Soft Delete** so any overwritten Markdown file can be restored instantaneously by generation number.
3. **Orphan Cleanup Safety**:
   - Remote deletion is **disabled by default**. Removing orphaned GCS objects requires explicitly passing `--delete` after reviewing `python sync_docs.py diff --delete`.
4. **Rollback Procedure**:
   - Revert the Git commit (`git revert <sha>`) and push to `main`; CI automatically re-syncs the reverted Markdown content and updates object metadata with the new commit SHA.
   - For emergency recovery, restore the previous GCS object generation via `gcloud storage cp gs://<bucket>/<object>#<generation> gs://<bucket>/<object>`.
