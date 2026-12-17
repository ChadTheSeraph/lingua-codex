#!/usr/bin/env python3
"""Read-only preservation, classification, checkpointing, and Lintor-gated drafting utility.

Additive companion infrastructure for Lingua Codex (`Lingua_Codex_Antigravity_Directive.md`).
Never modifies grammar, lexicon, or protected core files. All drafted workflows are gated
through `lint_workflow` and `lint_program` and report unsupported capabilities honestly.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
from typing import Any, Optional

from lingua_codex import lint_program, lint_workflow

SCHEMA_VERSION = "1.0.0"

PROTECTED_LANGUAGE_CORE = "PROTECTED_LANGUAGE_CORE"
LANGUAGE_ADJACENT = "LANGUAGE_ADJACENT"
APPLICATION = "APPLICATION"
TEST = "TEST"
DOCUMENTATION = "DOCUMENTATION"
EXCLUDED_MEDIA = "EXCLUDED_MEDIA"
UNKNOWN = "UNKNOWN"

_PROTECTED_CORE_EXACT: set[str] = {
    "AGENTS.md",
    ".agents/rules/lingua-codex-style.md",
    "lingua_codex/__init__.py",
    "lingua_codex/lexicon.py",
    "lingua_codex/flector.py",
    "lingua_codex/engine.py",
    "lingua_codex/lintor.py",
    "cursus-operis.lcx",
}

_LANGUAGE_ADJACENT_EXACT: set[str] = {
    "lcx.py",
    "lingua_codex/interpres.py",
    "lingua_codex/vulgate.py",
    "lingua_codex/runtime_bindings.py",
    "lingua_codex/probator_runner.py",
}

_APPLICATION_EXACT: set[str] = {
    "studio.html",
    "summa_librorum.py",
    "roman_fizzbuzz.py",
    "sync_docs.py",
    "sync_config.json",
    "requirements-sync.txt",
    "lingua_codex_guard.py",
}

_DOCUMENTATION_EXACT: set[str] = {
    "README.md",
    "LINGUA_CODEX_SYNOPSIS.md",
    "Lingua Codex Tooling Plan.md",
    "Vulgate Reference for Lingua Codex.md",
    "Lingua Codex Antigravity Test Kit.md",
    "relatio_summarum.md",
    "addons/sentinel/sentinel_test_plan.md",
    "docs/MATT_POCOCK_WORKFLOWS.md",
    "docs/TOP_20_REPOS.md",
}

_EXCLUDED_MEDIA_EXACT: set[str] = set()

# Add-ons moved out of core in N1 (addons/<name>/).
_ADDON_EXCLUDED_MEDIA_PREFIXES: tuple[str, ...] = ("addons/cantus/",)
_ADDON_APPLICATION_PREFIXES: tuple[str, ...] = ("addons/sentinel/", "addons/geometria/")

SUPPORTED_CAPABILITIES: dict[str, str] = {
    "agent_workflow_authoring": "Supported via Nominative/Accusative/Dative/Ablative case roles and mood semantics.",
    "multi_agent_handoffs": "Supported via subjunctive delegation and dative recipient handoffs (tradit/reddit/dat).",
    "human_audit_notes": "Supported and enforced via mandatory plain-English NOTE: lines after every Latin line.",
    "bounded_retry_escalation": "Supported via Si ... subjunctive guards, bis/ter ad summum, and errorem Magistro nuntiet.",
    "element_wise_map": "Supported via distributive adjectives (singulos/singulas/singula or per singulos).",
    "ablative_filtering": "Supported via ab/de/ex + ablative separation predicates.",
    "genitive_schema_qualifiers": "Supported via genitive noun chains (e.g., libros textuum, librum relationis).",
    "code_review_workflow": "Supported via established review/audit steps (examples/recensio-codicis.lcx).",
    "document_workflow": "Supported via Liber/Lege/Scribe/Synthesin pipelines.",
}

UNSUPPORTED_CAPABILITY_GAPS: dict[str, str] = {
    "async_parallelism": "No parallel scatter-gather or concurrent barrier syntax exists in core grammar.",
    "arithmetic_expressions": "No general infix arithmetic or numeric expression evaluator exists in .lcx syntax.",
    "nested_closures": "No higher-order lambda, closure, or lexical scoping construct exists.",
    "arbitrary_variable_mutation": "Core chains are variable-free along the accusative slot; arbitrary mutable variables are disallowed outside bounded Vulgate declarations.",
    "per_plus_ablative_disambiguation": "Open HANDOFF.md question #1: whether bare ablative vs. per+accusative is mandated for tools.",
    "accusative_in_collision": "Open HANDOFF.md question #2: formal rule preventing in-<acc> scrambling ambiguity.",
    "neuter_syncretism": "Open HANDOFF.md question #3: deterministic nom/acc disambiguation for neuter nouns in Si clauses.",
    "dative_ablative_plural_syncretism": "Open HANDOFF.md question #4: plural -is/-ibus disambiguation without fixed order.",
    "genitive_attachment": "Open HANDOFF.md question #5: adjacency rule for genitive modifiers under free word order.",
    "subjunctive_tense_semantics": "Open HANDOFF.md question #6: formal state machine for present vs. perfect vs. imperfect subjunctive.",
}

_WORKFLOW_TEMPLATES: dict[str, dict[str, Any]] = {
    "research-handoff": {
        "description": "Gather external sources, synthesize into a summary with bounded retry, and hand off to Magister.",
        "source": (
            "In principio, Explorator, per Interrete, fontes colligit.\n"
            "NOTE: In the beginning, the researcher gathers sources using the web search tool. Indicative logs completion.\n\n"
            "Si res non succedat, tunc Explorator iterum conetur, bis ad summum.\n"
            "NOTE: If gathering fails, the researcher retries up to twice (bis ad summum).\n\n"
            "Si bis non successerit, Explorator errorem Magistro nuntiet.\n"
            "NOTE: If two retries fail, the researcher escalates the error to the supervisor.\n\n"
            "Hoc facto, Explorator, per Synthesin, fontes in summam redigat.\n"
            "NOTE: This having been done, the researcher should condense the sources into a summary using the summarizer tool.\n\n"
            "Explorator summam Magistro tradit, Amen.\n"
            "NOTE: The researcher hands the completed summary over to the supervisor and closes the block with Amen.\n"
        ),
    },
    "code-review": {
        "description": "Dispatch code files for review, validate against spec with Probator, and approve on success.",
        "source": (
            "In principio, Magister Exploratori, per Memoriam suam, libros mittat.\n"
            "NOTE: In the beginning, the supervisor dispatches source files to the researcher using memory.\n\n"
            "Explorator, per Synthesin, libros in summam redigit.\n"
            "NOTE: The researcher condenses the source files into a review summary using the summarizer tool.\n\n"
            "Si res non succedat, tunc Explorator iterum conetur, sin autem errorem Magistro nuntiet.\n"
            "NOTE: If review synthesis fails, the researcher retries or escalates the error to the supervisor.\n\n"
            "Hoc facto, Explorator summam Probatori tradit.\n"
            "NOTE: This having been done, the researcher hands the summary to the tester.\n\n"
            "Magister Probatori, per Probationem, summam et legem iudicet.\n"
            "NOTE: The supervisor asks the tester to audit the summary against the specification (legem), using the verification tool.\n\n"
            "Si probatio cadat, Probator errorem Magistro nuntiet.\n"
            "NOTE: If any audit check fails, the tester reports the error to the supervisor.\n\n"
            "Et vidit Probator quod esset bonum.\n"
            "NOTE: And the tester saw that it was good (verification gate passed).\n\n"
            "Probator probationem Magistro reddit.\n"
            "NOTE: The tester returns the verification report to the supervisor.\n\n"
            "Magister opus probat, Amen.\n"
            "NOTE: The supervisor approves the audited work and closes the workflow block with Amen.\n"
        ),
    },
    "doc-summarize-filter": {
        "description": "Map element-wise over text files, filter errors/duplicates, and compile into a report schema.",
        "source": (
            "In principio, Explorator, per Synthesin, singulos libros textuum in summas redigit.\n"
            "NOTE: In the beginning, the researcher maps element-wise (singulos) over text files into summaries, using the summarizer tool.\n\n"
            "Si res non succedat, tunc Explorator iterum conetur, sin autem errorem Magistro nuntiet.\n"
            "NOTE: If summarization fails, the researcher retries or escalates the error to the supervisor.\n\n"
            "Probator, per Probationem, summas ab erroribus et duplicatis purgat.\n"
            "NOTE: The tester filters summaries by removing errors and duplicates (ablative of separation), using the verification tool.\n\n"
            "Si probatio cadat, Probator errorem Magistro nuntiet.\n"
            "NOTE: If filtering fails, the tester reports the error to the supervisor.\n\n"
            "Scriba, per Codicem, summas in librum relationis congregat.\n"
            "NOTE: The writer compiles filtered summaries into a report file (librum relationis), using the code tool (Codicem is coined from codex).\n\n"
            "Scriba librum Magistro tradit, Amen.\n"
            "NOTE: The writer hands the report file over to the supervisor and closes the workflow block with Amen.\n"
        ),
    },
    "delegated-build": {
        "description": "Delegate module construction to Faber, verify with Probator, and log final approval.",
        "source": (
            "In principio, Magister Fabro, per Pythonem, datum in machinam creet.\n"
            "NOTE: In the beginning, the supervisor asks the builder to create an engine from the data using Python (Pythonem is coined).\n\n"
            "Fiat machina, et facta est machina.\n"
            "NOTE: Let the engine be built, and the engine was built (Vulgate acknowledgment formula).\n\n"
            "Si machina deficiat, Faber errorem Magistro nuntiet.\n"
            "NOTE: If the engine fails, the builder reports the error to the supervisor.\n\n"
            "Faber machinam Probatori reddit.\n"
            "NOTE: The builder returns the completed engine to the tester.\n\n"
            "Magister Probatori, per Probationem, machinam iudicet.\n"
            "NOTE: The supervisor asks the tester to verify the engine using the verification tool.\n\n"
            "Si probatio cadat, Probator errorem Magistro nuntiet.\n"
            "NOTE: If verification fails, the tester reports the error to the supervisor.\n\n"
            "Et vidit Probator quod esset bonum.\n"
            "NOTE: And the tester saw that it was good.\n\n"
            "Probator probationem Magistro reddit.\n"
            "NOTE: The tester returns the verification report to the supervisor.\n\n"
            "Magister opus probat, Amen.\n"
            "NOTE: The supervisor approves the verified work and closes the workflow block with Amen.\n"
        ),
    },
}


def _configure_utf8_stdio() -> None:
    """Ensure UTF-8 output on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _is_ignored_internal_path(rel_posix: str) -> bool:
    parts = PurePosixPath(rel_posix).parts
    if ".git" in parts or "__pycache__" in parts or ".docs-sync" in parts:
        return True
    if rel_posix.endswith(".pyc"):
        return True
    return False


def classify_relative_path(rel_posix: str) -> str:
    """Classify a repository-relative POSIX path into its Directive preservation tier."""
    if rel_posix in _EXCLUDED_MEDIA_EXACT or rel_posix.startswith(_ADDON_EXCLUDED_MEDIA_PREFIXES):
        return EXCLUDED_MEDIA

    if (
        rel_posix in _PROTECTED_CORE_EXACT
        or rel_posix.startswith(
            (
                ".agents/skills/lingua-codex/",
                "docs/specs/",
                "schemas/",
                "examples/",
                "tests/fixtures/",
                "corpus_textuum/",
            )
        )
    ):
        return PROTECTED_LANGUAGE_CORE

    if rel_posix in _LANGUAGE_ADJACENT_EXACT:
        return LANGUAGE_ADJACENT

    if rel_posix.startswith("tests/test_") and rel_posix.endswith(".py"):
        return TEST

    if (
        rel_posix in _APPLICATION_EXACT
        or rel_posix.startswith(
            (
                "docs_sync/",
                ".githooks/",
                ".github/",
            )
        )
        or (
            rel_posix.startswith(_ADDON_APPLICATION_PREFIXES)
            and rel_posix not in _DOCUMENTATION_EXACT
        )
    ):
        return APPLICATION

    if (
        rel_posix in _DOCUMENTATION_EXACT
        or rel_posix.startswith(
            (
                "docs/protocols/",
                "docs/preservation/",
                "lingua-codex/",
                ".agents/skills/",
            )
        )
    ):
        return DOCUMENTATION

    return UNKNOWN


def classify_repository(repo_root: Path | str) -> dict[str, Any]:
    """Scan and classify every workspace file (read-only) according to the Directive."""
    root = Path(repo_root).resolve()
    classified: list[dict[str, Any]] = []
    by_tier: dict[str, list[str]] = {
        PROTECTED_LANGUAGE_CORE: [],
        LANGUAGE_ADJACENT: [],
        APPLICATION: [],
        TEST: [],
        DOCUMENTATION: [],
        EXCLUDED_MEDIA: [],
        UNKNOWN: [],
    }

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_posix = path.relative_to(root).as_posix()
        if _is_ignored_internal_path(rel_posix):
            continue
        tier = classify_relative_path(rel_posix)
        treat_as_protected = tier in {PROTECTED_LANGUAGE_CORE, LANGUAGE_ADJACENT, UNKNOWN}
        entry = {
            "path": rel_posix,
            "tier": tier,
            "treat_as_protected": treat_as_protected,
            "size_bytes": path.stat().st_size,
        }
        classified.append(entry)
        by_tier[tier].append(rel_posix)

    counts = {tier: len(paths) for tier, paths in by_tier.items()}
    return {
        "schema_version": SCHEMA_VERSION,
        "repo_root": str(root),
        "total_files": len(classified),
        "counts": counts,
        "by_tier": by_tier,
        "files": classified,
    }


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _git_metadata(root: Path) -> dict[str, Any]:
    meta: dict[str, Any] = {"branch": None, "commit": None, "status_short": []}
    for key, args in (
        ("branch", ["git", "branch", "--show-current"]),
        ("commit", ["git", "rev-parse", "HEAD"]),
        ("status_short", ["git", "status", "--short"]),
    ):
        try:
            proc = subprocess.run(
                args,
                cwd=str(root),
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                if key == "status_short":
                    meta[key] = [ln for ln in proc.stdout.splitlines() if ln.strip()]
                else:
                    meta[key] = proc.stdout.strip()
        except Exception:
            pass
    return meta


def create_checkpoint(repo_root: Path | str) -> dict[str, Any]:
    """Create a versioned SHA-256 checkpoint for all protected and language-adjacent files."""
    root = Path(repo_root).resolve()
    cls = classify_repository(root)
    watched_tiers = {PROTECTED_LANGUAGE_CORE, LANGUAGE_ADJACENT}
    hashes: dict[str, dict[str, Any]] = {}

    for item in cls["files"]:
        if item["tier"] in watched_tiers:
            full = root / item["path"]
            hashes[item["path"]] = {
                "tier": item["tier"],
                "sha256": _sha256_file(full),
                "size_bytes": item["size_bytes"],
            }

    return {
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo_root": str(root),
        "git": _git_metadata(root),
        "watched_tiers": sorted(watched_tiers),
        "file_count": len(hashes),
        "files": hashes,
    }


def verify_checkpoint(repo_root: Path | str, checkpoint_path: Path | str) -> dict[str, Any]:
    """Verify protected and language-adjacent files against a saved SHA-256 checkpoint."""
    root = Path(repo_root).resolve()
    cp_path = Path(checkpoint_path)
    if not cp_path.is_absolute():
        cp_path = (root / cp_path).resolve()
    data = json.loads(cp_path.read_text(encoding="utf-8"))
    recorded: dict[str, dict[str, Any]] = dict(data.get("files", {}))

    drifted: list[dict[str, Any]] = []
    missing: list[str] = []
    unchanged_count = 0

    for rel_posix, expected in sorted(recorded.items()):
        full = root / rel_posix
        if not full.is_file():
            missing.append(rel_posix)
            continue
        actual_hash = _sha256_file(full)
        if actual_hash != expected["sha256"]:
            drifted.append(
                {
                    "path": rel_posix,
                    "tier": expected.get("tier"),
                    "expected_sha256": expected["sha256"],
                    "actual_sha256": actual_hash,
                }
            )
        else:
            unchanged_count += 1

    ok = len(drifted) == 0 and len(missing) == 0
    return {
        "schema_version": SCHEMA_VERSION,
        "ok": ok,
        "checkpoint_path": str(cp_path),
        "checked_count": len(recorded),
        "unchanged_count": unchanged_count,
        "drifted": drifted,
        "missing": missing,
    }


def audit_workspace_workflows(repo_root: Path | str) -> dict[str, Any]:
    """Audit all non-excluded Lingua Codex workflows and verify negative Lintor fixtures fail."""
    root = Path(repo_root).resolve()
    valid_targets: list[Path] = []
    negative_targets: list[Path] = []
    excluded_skipped: list[str] = []

    for lcx_path in sorted(root.rglob("*.lcx")):
        rel = lcx_path.relative_to(root).as_posix()
        if _is_ignored_internal_path(rel):
            continue
        if classify_relative_path(rel) == EXCLUDED_MEDIA:
            excluded_skipped.append(rel)
            continue
        if "broken" in rel.lower() or lcx_path.name.lower().startswith(("wrong_", "unclosed_")):
            negative_targets.append(lcx_path)
        else:
            valid_targets.append(lcx_path)

    skill_examples = root / ".agents" / "skills" / "lingua-codex" / "examples"
    if skill_examples.is_dir():
        for md_path in sorted(skill_examples.glob("*.md")):
            valid_targets.append(md_path)

    valid_results: list[dict[str, Any]] = []
    valid_passed = 0
    valid_failed = 0
    for wf_path in valid_targets:
        rel = wf_path.relative_to(root).as_posix()
        src = wf_path.read_text(encoding="utf-8")
        wf_res = lint_workflow(src)
        lp_res = lint_program(src)
        ok = bool(wf_res["valid"]) and bool(lp_res["valid"])
        if ok:
            valid_passed += 1
        else:
            valid_failed += 1
        valid_results.append(
            {
                "path": rel,
                "valid": ok,
                "lint_workflow_valid": bool(wf_res["valid"]),
                "lint_program_valid": bool(lp_res["valid"]),
                "workflow_errors": list(wf_res["errors"]),
                "lintor_errors": list(lp_res["errors"]),
            }
        )

    negative_results: list[dict[str, Any]] = []
    negative_verified = 0
    negative_failed = 0
    for neg_path in negative_targets:
        rel = neg_path.relative_to(root).as_posix()
        src = neg_path.read_text(encoding="utf-8")
        lp_res = lint_program(src)
        expected_fail = (not bool(lp_res["valid"])) and len(lp_res["errors"]) > 0
        if expected_fail:
            negative_verified += 1
        else:
            negative_failed += 1
        negative_results.append(
            {
                "path": rel,
                "failed_as_expected": expected_fail,
                "error_count": len(lp_res["errors"]),
            }
        )

    all_passed = valid_failed == 0 and negative_failed == 0 and valid_passed > 0
    return {
        "schema_version": SCHEMA_VERSION,
        "all_passed": all_passed,
        "valid_passed": valid_passed,
        "valid_failed": valid_failed,
        "negative_verified": negative_verified,
        "negative_failed": negative_failed,
        "excluded_skipped": excluded_skipped,
        "valid_results": valid_results,
        "negative_results": negative_results,
    }


def draft_workflow(
    template_name: str,
    requested_capabilities: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Generate a Lintor-verified Lingua Codex workflow draft and report any unsupported gaps."""
    key = template_name.strip().lower()
    if key not in _WORKFLOW_TEMPLATES:
        available = ", ".join(sorted(_WORKFLOW_TEMPLATES))
        raise ValueError(f"Unknown template '{template_name}'. Available templates: {available}")

    tmpl = _WORKFLOW_TEMPLATES[key]
    source = tmpl["source"]
    wf_res = lint_workflow(source)
    lp_res = lint_program(source)

    if not (wf_res["valid"] and lp_res["valid"]):
        raise ValueError(
            f"Draft '{key}' failed Lintor/workflow validation: "
            f"workflow={wf_res['errors']} lintor={lp_res['errors']}"
        )

    caps = list(requested_capabilities or [])
    supported: list[dict[str, str]] = []
    unsupported_gaps: list[dict[str, str]] = []
    for cap in caps:
        norm = cap.strip().lower()
        if norm in SUPPORTED_CAPABILITIES:
            supported.append({"capability": norm, "status": "supported", "detail": SUPPORTED_CAPABILITIES[norm]})
        elif norm in UNSUPPORTED_CAPABILITY_GAPS:
            unsupported_gaps.append({"capability": norm, "status": "unsupported_gap", "detail": UNSUPPORTED_CAPABILITY_GAPS[norm]})
        else:
            unsupported_gaps.append(
                {
                    "capability": norm,
                    "status": "unresolved_unknown",
                    "detail": "Not established in Lingua Codex grammar; surfaced as an unresolved gap rather than inventing syntax.",
                }
            )

    return {
        "schema_version": SCHEMA_VERSION,
        "template": key,
        "description": tmpl["description"],
        "lint_valid": True,
        "lint_workflow_valid": True,
        "lint_program_valid": True,
        "step_count": len(wf_res["steps"]),
        "source": source,
        "supported_capabilities": supported,
        "unsupported_gaps": unsupported_gaps,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lingua_codex_guard.py",
        description="Read-only Lingua Codex preservation, checkpointing, auditing, and Lintor-gated drafting CLI.",
    )
    parser.add_argument("--repo-root", default=".", help="Repository root directory (default: current directory).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_cls = sub.add_parser("classify", help="Classify repository files into Directive preservation tiers.")
    p_cls.add_argument("--json", action="store_true", help="Emit full JSON output.")

    p_cp = sub.add_parser("checkpoint", help="Generate a SHA-256 checkpoint of protected and adjacent files.")
    p_cp.add_argument("--out", required=True, help="Output JSON path for the checkpoint.")

    p_ver = sub.add_parser("verify-checkpoint", help="Verify protected files against a saved SHA-256 checkpoint.")
    p_ver.add_argument("checkpoint_path", help="Path to checkpoint JSON.")
    p_ver.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_aud = sub.add_parser("audit-workflows", help="Audit all non-excluded workflows and negative fixtures.")
    p_aud.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_drf = sub.add_parser("draft", help="Emit a Lintor-verified Lingua Codex workflow draft.")
    p_drf.add_argument("template", choices=sorted(_WORKFLOW_TEMPLATES), help="Workflow template name.")
    p_drf.add_argument("--capability", action="append", default=[], help="Requested capability to check against established grammar.")
    p_drf.add_argument("--json", action="store_true", help="Emit JSON output.")

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.repo_root).resolve()

    if args.command == "classify":
        res = classify_repository(root)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Total classified files: {res['total_files']}")
            for tier, count in res["counts"].items():
                print(f"  {tier:<26} {count}")
        return 0

    if args.command == "checkpoint":
        cp = create_checkpoint(root)
        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = (root / out_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(cp, indent=2) + "\n", encoding="utf-8")
        print(f"Checkpoint written to {out_path} ({cp['file_count']} files).")
        return 0

    if args.command == "verify-checkpoint":
        res = verify_checkpoint(root, args.checkpoint_path)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            status = "OK" if res["ok"] else "DRIFT DETECTED"
            print(
                f"[{status}] Checked {res['checked_count']} file(s): "
                f"{res['unchanged_count']} unchanged, {len(res['drifted'])} drifted, {len(res['missing'])} missing."
            )
            for d in res["drifted"]:
                print(f"  DRIFT: {d['path']}")
            for m in res["missing"]:
                print(f"  MISSING: {m}")
        return 0 if res["ok"] else 1

    if args.command == "audit-workflows":
        res = audit_workspace_workflows(root)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            status = "PASS" if res["all_passed"] else "FAIL"
            print(
                f"[{status}] Valid workflows: {res['valid_passed']} passed, {res['valid_failed']} failed | "
                f"Negative fixtures: {res['negative_verified']} verified, {res['negative_failed']} failed | "
                f"Excluded media skipped: {len(res['excluded_skipped'])}"
            )
            for item in res["valid_results"]:
                if not item["valid"]:
                    print(f"  FAIL {item['path']}: wf={item['workflow_errors']} lintor={item['lintor_errors']}")
        return 0 if res["all_passed"] else 1

    if args.command == "draft":
        res = draft_workflow(args.template, requested_capabilities=args.capability)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(res["source"])
            if res["unsupported_gaps"]:
                print("# Unsupported Gaps:")
                for gap in res["unsupported_gaps"]:
                    print(f"#   - {gap['capability']}: {gap['detail']}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
