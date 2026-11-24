"""Roman FizzBuzz runner driven by `examples/roman-fizzbuzz.lcx`.

Reads, lints, and executes `examples/roman-fizzbuzz.lcx` via
`lingua_codex.execute_workflow`, printing FizzBuzz output in Classical Roman
numerals (I, II, Fremitus, IV, Bombus, ..., CXV).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any, Optional

from lingua_codex import ParseStep, execute_workflow, lint_program, lint_workflow

_ROMAN_PAIRS: tuple[tuple[int, str], ...] = (
    (1000, "M"),
    (900, "CM"),
    (500, "D"),
    (400, "CD"),
    (100, "C"),
    (90, "XC"),
    (50, "L"),
    (40, "XL"),
    (10, "X"),
    (9, "IX"),
    (5, "V"),
    (4, "IV"),
    (1, "I"),
)


def to_roman(n: int) -> str:
    """Convert a positive integer (1..3999) into a Classical Roman numeral."""
    if n <= 0 or n > 3999:
        raise ValueError(f"Roman numerals require 1 <= n <= 3999, got {n}")
    out: list[str] = []
    rem = n
    for value, numeral in _ROMAN_PAIRS:
        while rem >= value:
            out.append(numeral)
            rem -= value
    return "".join(out)


def fizzbuzz_value(n: int, fizz: str = "Fremitus", buzz: str = "Bombus") -> str:
    """Return the Roman FizzBuzz token for integer `n`."""
    div3 = (n % 3 == 0)
    div5 = (n % 5 == 0)
    if div3 and div5:
        return f"{fizz}{buzz}"
    if div3:
        return fizz
    if div5:
        return buzz
    return to_roman(n)


def run_roman_fizzbuzz(
    limit: int = 30,
    fizz: str = "Fremitus",
    buzz: str = "Bombus",
    workflow_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Lint and execute `examples/roman-fizzbuzz.lcx` for 1..limit."""
    root = Path(__file__).resolve().parent
    lcx_path = workflow_path or (root / "examples" / "roman-fizzbuzz.lcx")
    src = lcx_path.read_text(encoding="utf-8")

    wf = lint_workflow(src)
    lt = lint_program(src)
    if not wf["valid"] or not lt["valid"]:
        raise ValueError(f"Workflow failed lint: {wf['errors'] + lt['errors']}")

    def handle_numera(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> list[int]:
        return list(range(1, limit + 1))

    def handle_iudica(step: ParseStep, payload: list[int], ctx: dict[str, Any]) -> list[tuple[str, str]]:
        return [(to_roman(n), fizzbuzz_value(n, fizz=fizz, buzz=buzz)) for n in payload]

    def handle_probat(step: ParseStep, payload: list[tuple[str, str]], ctx: dict[str, Any]) -> list[tuple[str, str]]:
        ctx["approved"] = True
        return payload

    return execute_workflow(
        src,
        handlers={
            (None, "numera"): handle_numera,
            (None, "iudica"): handle_iudica,
            ("Magister", "probat"): handle_probat,
        },
        context={"limit": limit, "fizz": fizz, "buzz": buzz},
    )


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        description="Run Roman FizzBuzz driven by examples/roman-fizzbuzz.lcx."
    )
    parser.add_argument(
        "--max",
        type=int,
        default=30,
        help="Upper bound N (e.g. 15, 30, or 115 for CXV; default: 30).",
    )
    parser.add_argument(
        "--english",
        action="store_true",
        help="Use Fizz/Buzz labels instead of Latin Fremitus/Bombus.",
    )
    args = parser.parse_args(argv)

    fizz = "Fizz" if args.english else "Fremitus"
    buzz = "Buzz" if args.english else "Bombus"
    res = run_roman_fizzbuzz(limit=args.max, fizz=fizz, buzz=buzz)
    rows: list[tuple[str, str]] = res["final_payload"]

    print("=" * 64)
    print(f"❦ ROMAN FIZZBUZZ (I .. {to_roman(args.max)}) — Sine dubio!")
    print("=" * 64)
    for roman_idx, out_val in rows:
        print(f"  {roman_idx:>8}  ->  {out_val}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
