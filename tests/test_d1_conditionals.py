"""D1 behavioural tests: `sin autem` runs ONLY on the failure path.

Decision D1 (approved): in `Si ... tunc ... sin autem ...`, the `sin autem`
("otherwise") branch, which reports the error to Magister, runs only when the
operation has failed. It must never run when the operation succeeded.

Method: each test lowers LCX to Python with `lcx_to_python`, picks out the
statement that carries the `sin autem` line (its `# [LCX:...]` comment), and
EXECUTES that statement against recording stubs. The stubs decide whether the
operation succeeded (`lcx_succeeded` / `lcx_failed`) and record which branch
actions ran (`lcx_retry`, `lcx_report_error`). The tests check what runs, not
the exact text of the lowering, so any correct lowering passes.

What the tests do NOT pin down: whether the retry (`tunc`) branch runs on the
failure path before escalation (retry-then-escalate) or not. D1 only fixes
when `sin autem` runs.
"""

from __future__ import annotations

import ast
from pathlib import Path
import sys
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lingua_codex import lcx_to_python  # noqa: E402

EXAMPLE_DIR = ROOT_DIR / "examples" / "02_conditionals"
EXAMPLE_LCX = EXAMPLE_DIR / "conditionals.lcx"
EXAMPLE_EXPECTED = EXAMPLE_DIR / "conditionals.expected.txt"

SUCCESS = True
FAILURE = False


def _sin_autem_statements(python_src: str) -> list[ast.stmt]:
    """Top-level statements whose first line carries an LCX `sin autem` comment."""
    tree = ast.parse(python_src)
    lines = python_src.splitlines()
    found = []
    for node in tree.body:
        first_line = lines[node.lineno - 1]
        if "[LCX:" in first_line and "sin autem" in first_line:
            found.append(node)
    return found


def _run_branch(stmt: ast.stmt, succeeded: bool) -> list[tuple[str, dict]]:
    """Execute one lowered statement; return the branch actions that ran, in order."""
    calls: list[tuple[str, dict]] = []

    def _recorder(name: str):
        def _stub(*args, **kwargs):
            calls.append((name, dict(kwargs, _args=args)))
            return None

        return _stub

    env: dict = {"__builtins__": __builtins__}
    # Any helper the lowering may call is recorded instead of failing.
    for node in ast.walk(stmt):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            env[node.func.id] = _recorder(node.func.id)
    # The outcome oracle: the operation succeeded or failed (every time it is asked).
    env["lcx_succeeded"] = lambda *a, **k: succeeded
    env["lcx_failed"] = lambda *a, **k: not succeeded

    code = compile(ast.Module(body=[stmt], type_ignores=[]), "<lcx-lowered>", "exec")
    exec(code, env)  # noqa: S102 - executing our own lowered output with stubs
    return calls


def _names(calls: list[tuple[str, dict]]) -> list[str]:
    return [name for name, _ in calls]


def _python_section_of_expected(text: str) -> str:
    """The `--- PYTHON ---` section of a probator `.expected.txt` snapshot."""
    start = text.index("--- PYTHON ---") + len("--- PYTHON ---")
    end = text.index("--- TRACE ---", start)
    return text[start:end].strip("\n") + "\n"


def _shipped_sin_autem_lcx_files() -> list[Path]:
    files = []
    for path in sorted(ROOT_DIR.rglob("*.lcx")):
        if ".git" in path.parts:
            continue
        if "sin autem" in path.read_text(encoding="utf-8"):
            files.append(path)
    return files


class D1SinAutemFailurePathOnlyTests(unittest.TestCase):
    """D1: `sin autem` (error report to Magister) runs only on the failure path."""

    def _example_stmt(self) -> ast.stmt:
        lowered = lcx_to_python(EXAMPLE_LCX.read_text(encoding="utf-8"))["translated"]
        stmts = _sin_autem_statements(lowered)
        self.assertEqual(len(stmts), 1, "expected exactly one lowered `sin autem` statement")
        return stmts[0]

    def test_success_path_does_not_run_sin_autem_branch(self) -> None:
        """(a) Operation succeeded: the `sin autem` error report must not run."""
        calls = _run_branch(self._example_stmt(), SUCCESS)
        self.assertNotIn(
            "lcx_report_error",
            _names(calls),
            f"`sin autem` (error report) ran on the SUCCESS path: {_names(calls)}",
        )

    def test_failure_path_runs_sin_autem_branch(self) -> None:
        """(b) Operation failed (and stays failed): the `sin autem` error report runs once, to Magister."""
        calls = _run_branch(self._example_stmt(), FAILURE)
        reports = [kw for name, kw in calls if name == "lcx_report_error"]
        self.assertEqual(
            len(reports),
            1,
            f"`sin autem` (error report) must run exactly once on the FAILURE path; ran: {_names(calls)}",
        )
        self.assertEqual(reports[0].get("actor"), "Explorator")
        self.assertEqual(reports[0].get("recipient"), "Magistro")

    def test_error_report_never_runs_on_success_in_any_shipped_workflow(self) -> None:
        """(c) Every shipped `.lcx` with `sin autem`: no error report on success, an error report on failure."""
        files = _shipped_sin_autem_lcx_files()
        self.assertIn(EXAMPLE_LCX, files)
        checked = 0
        for path in files:
            lowered = lcx_to_python(path.read_text(encoding="utf-8"))["translated"]
            for stmt in _sin_autem_statements(lowered):
                checked += 1
                rel = path.relative_to(ROOT_DIR)
                with self.subTest(file=str(rel), line=stmt.lineno):
                    on_success = _names(_run_branch(stmt, SUCCESS))
                    on_failure = _names(_run_branch(stmt, FAILURE))
                    self.assertNotIn("lcx_report_error", on_success, f"{rel}: error report ran on success")
                    self.assertIn("lcx_report_error", on_failure, f"{rel}: error report missing on failure")
        self.assertGreater(checked, 0, "no `sin autem` statements were lowered")

    def test_shipped_example_02_expected_snapshot_has_correct_branch_order(self) -> None:
        """(d) The shipped `conditionals.expected.txt` lowering, executed, obeys D1."""
        python_src = _python_section_of_expected(EXAMPLE_EXPECTED.read_text(encoding="utf-8"))
        stmts = _sin_autem_statements(python_src)
        self.assertEqual(len(stmts), 1, "expected.txt should hold exactly one `sin autem` statement")
        on_success = _names(_run_branch(stmts[0], SUCCESS))
        on_failure = _names(_run_branch(stmts[0], FAILURE))
        self.assertNotIn(
            "lcx_report_error", on_success, f"expected.txt reports the error on SUCCESS: {on_success}"
        )
        self.assertIn(
            "lcx_report_error", on_failure, f"expected.txt does not report the error on FAILURE: {on_failure}"
        )


if __name__ == "__main__":
    unittest.main()
