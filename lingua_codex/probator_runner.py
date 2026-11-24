"""Lingua Codex Example Library and Test Suite Runner (`Probator`).

Discovers all feature folders under `examples/` (`01_variables` through
`06_file_io` and `07_broken_lintor`), runs `Lintor`, `Interpres` (including
bidirectional `round_trip_test`), and `simulate_workflow` on every positive
example, verifies `Lintor` + `Flector` error diagnostics on every deliberately
broken example, compares outputs against `.expected.txt`, and returns a
structured pass/fail audit summary.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Optional

from .engine import lint_workflow, parse_workflow, simulate_workflow
from .interpres import round_trip_test
from .lintor import format_lint_report, lint_program

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_EXAMPLES_DIR = ROOT_DIR / "examples"


def generate_example_output(lcx_path: Path, is_negative: bool = False) -> dict[str, Any]:
    """Execute the toolchain on a single `.lcx` example and format its deterministic output."""
    source = lcx_path.read_text(encoding="utf-8")
    lint_res = lint_program(source)

    if is_negative:
        actual_output = format_lint_report(lint_res, as_json=False).strip()
        return {
            "actual_output": actual_output,
            "lint_valid": bool(lint_res["valid"]),
            "workflow_valid": False,
            "round_trip_equivalent": None,
            "errors": list(lint_res["errors"]),
        }

    wf_lint = lint_workflow(source)
    rt_res = round_trip_test(source)
    steps = wf_lint["steps"]
    trace = simulate_workflow(steps)

    lines: list[str] = [
        f"LINTOR: {format_lint_report(lint_res, as_json=False)}",
        f"ROUNDTRIP: {'EQUIVALENT' if rt_res['equivalent'] else 'MISMATCH'} ({rt_res['step_count']} steps)",
        "--- PYTHON ---",
        rt_res["intermediate_python"].strip(),
        "--- TRACE ---",
    ]
    for item in trace:
        lines.append(f"Step {item['step']:02d}: {item['latin_ornamented']} -> {item['status']}")

    actual_output = "\n".join(lines).strip()
    combined_errors = list(lint_res["errors"]) + list(wf_lint["errors"])
    return {
        "actual_output": actual_output,
        "lint_valid": bool(lint_res["valid"]),
        "workflow_valid": bool(wf_lint["valid"]),
        "round_trip_equivalent": bool(rt_res["equivalent"]),
        "errors": combined_errors,
    }


def run_probator_suite(examples_dir: Optional[Path | str] = None) -> dict[str, Any]:
    """Run all feature examples and negative linter tests in `examples/`."""
    target_dir = Path(examples_dir) if examples_dir is not None else DEFAULT_EXAMPLES_DIR
    if not target_dir.is_dir():
        return {
            "all_passed": False,
            "passed": 0,
            "failed": 1,
            "total": 0,
            "feature_folders": [],
            "results": [
                {
                    "folder": str(target_dir),
                    "name": "",
                    "passed": False,
                    "errors": [f"Examples directory not found: {target_dir}"],
                }
            ],
        }

    folders = sorted(p for p in target_dir.iterdir() if p.is_dir())
    results: list[dict[str, Any]] = []
    passed_count = 0
    failed_count = 0

    for folder in folders:
        is_negative = "broken" in folder.name.lower()
        lcx_files = sorted(folder.glob("*.lcx"))

        for lcx_path in lcx_files:
            expected_path = lcx_path.with_suffix(".expected.txt")
            run_info = generate_example_output(lcx_path, is_negative=is_negative)
            actual_output = run_info["actual_output"]

            if expected_path.is_file():
                expected_output = expected_path.read_text(encoding="utf-8").strip()
                matches_expected = actual_output == expected_output
            else:
                expected_output = ""
                matches_expected = False

            if is_negative:
                passed = (not run_info["lint_valid"]) and len(run_info["errors"]) > 0 and matches_expected
            else:
                passed = (
                    run_info["lint_valid"]
                    and run_info["workflow_valid"]
                    and bool(run_info["round_trip_equivalent"])
                    and matches_expected
                )

            if passed:
                passed_count += 1
            else:
                failed_count += 1

            try:
                rel_file = str(lcx_path.relative_to(ROOT_DIR))
                rel_expected = str(expected_path.relative_to(ROOT_DIR))
            except ValueError:
                rel_file = str(lcx_path)
                rel_expected = str(expected_path)

            results.append(
                {
                    "folder": folder.name,
                    "name": lcx_path.name,
                    "file": rel_file,
                    "expected_file": rel_expected,
                    "mode": "negative_lintor" if is_negative else "feature_example",
                    "passed": passed,
                    "lint_valid": run_info["lint_valid"],
                    "workflow_valid": run_info["workflow_valid"],
                    "round_trip_equivalent": run_info["round_trip_equivalent"],
                    "matches_expected": matches_expected,
                    "errors": run_info["errors"],
                }
            )

    total = passed_count + failed_count
    return {
        "all_passed": failed_count == 0 and total > 0,
        "passed": passed_count,
        "failed": failed_count,
        "total": total,
        "feature_folders": [f.name for f in folders],
        "results": results,
    }


def main(argv: Optional[list[str]] = None) -> int:
    """CLI entry point for `python -m lingua_codex.probator_runner`."""
    parser = argparse.ArgumentParser(
        prog="probator_runner",
        description="Execute the Lingua Codex Probator example library and negative linter test suite.",
    )
    parser.add_argument(
        "--examples-dir",
        default=str(DEFAULT_EXAMPLES_DIR),
        help="Path to the examples directory.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output suite report as JSON.",
    )
    args = parser.parse_args(argv)
    report = run_probator_suite(args.examples_dir)

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print("=" * 84)
        print("❦ PROBATOR — EXAMPLE LIBRARY & TEST SUITE RUNNER")
        print("=" * 84)
        for item in report["results"]:
            badge = "†. PASS" if item["passed"] else "‽ FAIL"
            print(f"  [{badge}] {item['folder']}/{item['name']} ({item['mode']})")
        print("-" * 84)
        status = "ALL EXAMPLES PASSED †." if report["all_passed"] else "SUITE FAILED ‽"
        print(
            f"Summary: {report['passed']}/{report['total']} passed, "
            f"{report['failed']} failed — {status}"
        )
        print("=" * 84)

    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
