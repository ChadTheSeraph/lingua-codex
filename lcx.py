#!/usr/bin/env python3
"""Lingua Codex CLI (`lcx.py`).

Command-line interface for Flector (declension/conjugation engine), Lintor
(validator with morphological fix suggestions), Interpres (bidirectional
Lingua Codex <-> Python translator), Vulgate frequency corpus report, Probator
suite runner, workflow parser, Mermaid compiler, execution simulator, and
Classical Latin lexicon reference.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from lingua_codex import (
    AGENTS,
    NOUNS,
    PARTICLES,
    RARE_PUNCTUATION,
    TOOLS,
    VERBS,
    compile_to_mermaid,
    create_backend,
    execute_workflow,
    format_lint_report,
    inflect,
    lcx_to_python,
    lint_program,
    lint_workflow,
    parse_workflow,
    python_to_lcx,
    round_trip_test,
    simulate_workflow,
)


def _configure_utf8_stdio() -> None:
    """Ensure UTF-8 output on Windows consoles so historical punctuation glyphs render cleanly."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _discover_workflow_files(target: Path) -> list[Path]:
    """Resolve a file or directory argument into a list of Lingua Codex workflow files."""
    if target.is_file():
        return [target]

    if not target.is_dir():
        raise FileNotFoundError(f"Path not found: {target}")

    discovered: list[Path] = []

    for lcx_path in sorted(target.rglob("*.lcx")):
        # Skip deliberately broken negative test cases when linting the whole workspace
        if (
            "broken" in str(lcx_path).lower()
            or "error" in lcx_path.name.lower()
            or "invalid" in lcx_path.name.lower()
            or lcx_path.name.lower().startswith(("wrong_", "unclosed_"))
        ):
            continue
        # Cantus is a media add-on, not a workflow suite: skip it for any lint target (C18 ruling)
        parts = [part.lower() for part in lcx_path.resolve().parts]
        if any(a == "addons" and b == "cantus" for a, b in zip(parts, parts[1:])):
            continue
        if lcx_path not in discovered:
            discovered.append(lcx_path)

    if target.name.lower() == "examples":
        for md_path in sorted(target.glob("*.md")):
            if md_path not in discovered:
                discovered.append(md_path)
    else:
        examples_dir = target / ".agents" / "skills" / "lingua-codex" / "examples"
        if examples_dir.is_dir():
            for md_path in sorted(examples_dir.glob("*.md")):
                if md_path not in discovered:
                    discovered.append(md_path)
        for md_path in sorted(target.glob("*.md")):
            if not discovered and md_path.name.lower() not in {"agents.md", "readme.md"}:
                discovered.append(md_path)

    return discovered


def cmd_lint(args: argparse.Namespace) -> int:
    """Run the Lingua Codex grammar and style linter on a file or directory."""
    target = Path(args.file_or_dir)
    try:
        files = _discover_workflow_files(target)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not files:
        print(f"No Lingua Codex workflow files found in {target}", file=sys.stderr)
        return 1

    all_reports: dict[str, Any] = {}
    overall_valid = True

    for path in files:
        text = path.read_text(encoding="utf-8")
        result = lint_workflow(text)
        overall_valid = overall_valid and bool(result["valid"])
        all_reports[str(path)] = {
            "valid": result["valid"],
            "errors": result["errors"],
            "warnings": result["warnings"],
            "stats": result["stats"],
            "steps": [s.to_dict() for s in result["steps"]],
        }

    if args.json:
        payload = (
            next(iter(all_reports.values()))
            if len(all_reports) == 1
            else {"valid": overall_valid, "files": all_reports}
        )
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0 if overall_valid else 1

    print("=" * 84)
    print("❦ LINGUA CODEX GRAMMAR & STYLE LINTER AUDIT")
    print("=" * 84)

    for file_str, report in all_reports.items():
        status_badge = "†. VALID (CERTITUDE)" if report["valid"] else "‽ INVALID (ERROR)"
        stats = report["stats"]
        print(f"\nFile: {file_str}")
        print(f"Status: {status_badge}")
        print(
            f"Steps: {stats['total_steps']} (Noted: {stats['noted_steps']}, "
            f"Chained ⁂: {stats['chained_steps']}, Conditionals ↯.: {stats['conditional_steps']}, "
            f"Error Guards ‽: {stats['error_report_steps']})"
        )
        print(
            f"Moods: Indicative={stats['mood_counts']['indicative']}, "
            f"Subjunctive={stats['mood_counts']['subjunctive']}, "
            f"Imperative={stats['mood_counts']['imperative']}"
        )
        print(f"Agents: {', '.join(stats['agents']) or 'None'}")
        print(f"Tools:  {', '.join(stats['tools']) or 'None'}")
        if stats["coined_words"]:
            print(f"Coined Words ꩜: {', '.join(stats['coined_words'])}")

        if report["errors"]:
            print("  Errors (‽):")
            for err in report["errors"]:
                print(f"    ✗ {err}")
        if report["warnings"]:
            print("  Warnings (.~):")
            for warn in report["warnings"]:
                print(f"    ! {warn}")
        if not report["errors"] and not report["warnings"]:
            print("  ✓ All AGENTS.md & lingua-codex-style.md rules satisfied. ◡̇")

    print("\n" + "=" * 84)
    summary_text = "ALL WORKFLOWS PASSED AUDIT †." if overall_valid else "AUDIT FAILED ‽"
    print(f"Summary ({len(all_reports)} file(s)): {summary_text}")
    print("=" * 84)
    return 0 if overall_valid else 1


def cmd_parse(args: argparse.Namespace) -> int:
    """Parse a Lingua Codex file and display case roles, moods, and accusative chaining."""
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8")
    steps = parse_workflow(text)
    ast_dicts = [s.to_dict() for s in steps]

    if args.json:
        print(json.dumps(ast_dicts, indent=2, ensure_ascii=False))
        return 0

    print("=" * 108)
    print(f"❦ LINGUA CODEX PARSE TABLE & ACCUSATIVE CHAINING AST — {path}")
    print("=" * 108)
    header = (
        f"{'#':>2} | {'Ln':>2} | {'Nominative':<11} | {'Dative':<11} | "
        f"{'Tool (per)':<11} | {'Scope':<9} | {'Chained In -> Acc Out':<23} | "
        f"{'Verb (Mood)':<22} | {'Badge'}"
    )
    print(header)
    print("-" * 108)

    for idx, step in enumerate(steps, start=1):
        nom = step.nominative_agent or "-"
        dat = step.dative_recipient or "-"
        tool = step.ablative_tool or "-"
        scope = step.genitive_scope or "-"
        chain_in = step.chained_input or "∅"
        acc_out = step.accusative_object or "∅"
        chain_col = f"{chain_in} -> {acc_out}"
        verb_col = f"{step.verb or '-'} ({step.mood})"
        badge_sym = step.punctuation_badge.get("symbol", "")
        badge_name = step.punctuation_badge.get("name", "")
        print(
            f"{idx:>2} | {step.line_number:>2} | {nom:<11} | {dat:<11} | "
            f"{tool:<11} | {scope:<9} | {chain_col:<23} | "
            f"{verb_col:<22} | {badge_sym} {badge_name}"
        )

    print("-" * 108)
    print("\nJSON AST Preview:")
    print(json.dumps(ast_dicts, indent=2, ensure_ascii=False))
    return 0


def cmd_mermaid(args: argparse.Namespace) -> int:
    """Compile a Lingua Codex file into a Mermaid sequence or flowchart diagram."""
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8")
    steps = parse_workflow(text)
    diagram = compile_to_mermaid(steps, diagram_type=args.type)
    print(diagram)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Simulate a Lingua Codex workflow and output an ornamented Classical Latin + English trace."""
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8")
    steps = parse_workflow(text)
    trace = simulate_workflow(steps)

    if args.json:
        print(json.dumps(trace, indent=2, ensure_ascii=False))
        return 0

    print("=" * 96)
    print(f"❦ LINGUA CODEX EXECUTION TRACE — {path} (Classical Hard-C Pronunciation)")
    print("=" * 96)

    logged_count = 0
    for item in trace:
        if item["should_log"]:
            logged_count += 1
        print(f"\n{item['message']}")
        print(f"  LATIN : {item['latin_ornamented']}")
        print(f"  AUDIT : {item['note_ornamented']}")
        print(
            f"  ROLES : Actor={item['actor']} ({item['actor_latin'] or 'implied'})"
            f" | Recipient={item['recipient'] or '-'}"
            f" | Tool={item['tool'] or '-'}"
            f" | Scope={item['scope'] or '-'}"
            f" | Chained={item['chained_input'] or '∅'} -> Acc={item['accusative_output'] or '∅'}"
            f" | Status={item['status']}"
        )

    print("\n" + "=" * 96)
    print(
        f"Simulation Complete: {len(trace)} step(s) executed, "
        f"{logged_count} indicative completion(s) logged to audit trail †. \\!/"
    )
    print("=" * 96)
    return 0


def cmd_lexicon(args: argparse.Namespace) -> int:
    """Display the Classical Latin lexicon and Rare Punctuation reference table."""
    if args.json:
        payload = {
            "agents": AGENTS,
            "tools": TOOLS,
            "verbs": VERBS,
            "nouns": NOUNS,
            "particles": PARTICLES,
            "rare_punctuation": RARE_PUNCTUATION,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print("=" * 96)
    print("❦ LINGUA CODEX CLASSICAL LATIN LEXICON & RARE PUNCTUATION REFERENCE")
    print("=" * 96)

    print("\n1. AGENTS (Nominative, Dative, Genitive, Accusative, Ablative)")
    print("-" * 96)
    for form, info in AGENTS.items():
        print(
            f"  {form:<15} | case={info['case']:<11} | canonical={info['canonical']:<12} | {info['role']}"
        )

    print("\n2. TOOLS (Instrumental / Ablative & per + Accusative)")
    print("-" * 96)
    for form, info in TOOLS.items():
        coined_tag = " [coined ꩜]" if info.get("coined") else ""
        print(
            f"  {form:<15} | case={str(info['case']):<11} | {info['meaning']}{coined_tag}"
        )

    print("\n3. VERBS (Indicative, Subjunctive, Imperative)")
    print("-" * 96)
    for form, info in VERBS.items():
        coined_tag = " [coined ꩜]" if info.get("coined") else ""
        print(
            f"  {form:<15} | mood={str(info['mood']):<11} | lemma={str(info['lemma']):<12} | {info['meaning']}{coined_tag}"
        )

    print("\n4. NOUNS (Workflow Artifacts & Data Objects)")
    print("-" * 96)
    for form, info in NOUNS.items():
        print(
            f"  {form:<15} | case={info['case']:<11} | lemma={info['lemma']:<12} | {info['meaning']}"
        )

    print("\n5. RARE PUNCTUATION BADGES (Historical Typographical Ornaments)")
    print("-" * 96)
    for mark in RARE_PUNCTUATION:
        print(
            f"  {mark['symbol']:<4} {mark['name']:<20} | {mark['lingua_codex_use']}"
        )
        print(f"       Origin : {mark['origin']}")
        print(f"       Meaning: {mark['meaning']}")

    print("=" * 96)
    return 0


def cmd_flector(args: argparse.Namespace) -> int:
    """Run Tool 1 (`Flector`) to inflect a Latin noun or verb lemma."""
    try:
        result = inflect(
            args.lemma,
            case=args.case,
            mood=args.mood,
            number=args.number,
            person=args.person,
            tense=args.tense,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print("=" * 78)
    print("❦ FLECTOR — CONJUGATION & DECLENSION ENGINE")
    print("=" * 78)
    print(f"  Lemma  : {result['lemma']}")
    print(f"  Form   : {result['form']} †.")
    if "declension" in result:
        print(f"  Class  : Declension {result['declension']} ({result['gender']})")
        print(f"  Role   : {result['case']} {result['number']}")
    else:
        print(f"  Class  : Conjugation {result['conjugation']}")
        print(f"  Role   : {result['mood']} {result['tense']} ({result['person']}p {result['number']})")
    print(f"  Ending : {result['ending']}")
    print(f"  Rule   : {result['rule']}")
    print("=" * 78)
    return 0


def cmd_lintor(args: argparse.Namespace) -> int:
    """Run Tool 2 (`Lintor`) with Flector-powered morphological fix suggestions."""
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return 1

    source = path.read_text(encoding="utf-8")
    result = lint_program(source)
    print(format_lint_report(result, as_json=args.json))
    return 0 if result["valid"] else 1


def cmd_interpres(args: argparse.Namespace) -> int:
    """Run Tool 3 (`Interpres`) for bidirectional Lingua Codex <-> Python translation."""
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return 1

    source = path.read_text(encoding="utf-8")

    if args.roundtrip:
        rt = round_trip_test(source)
        if args.json:
            print(json.dumps(rt, indent=2, ensure_ascii=False))
        else:
            status = "†. EQUIVALENT" if rt["equivalent"] else "‽ DRIFT DETECTED"
            print("=" * 84)
            print(f"❦ INTERPRES ROUND-TRIP VERIFICATION ({status})")
            print("=" * 84)
            print("\n--- Intermediate Python ---")
            print(rt["intermediate_python"].rstrip())
            print("\n--- Round-Tripped Lingua Codex ---")
            print(rt["round_tripped_lcx"].rstrip())
            print("=" * 84)
        return 0 if rt["equivalent"] else 1

    direction = args.to
    if direction is None:
        direction = "lcx" if path.suffix.lower() == ".py" else "python"

    if direction == "python":
        res = lcx_to_python(source)
    else:
        res = python_to_lcx(source)

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(res["translated"].rstrip())
    return 0


def cmd_vulgate(args: argparse.Namespace) -> int:
    """Display the Vulgate reference corpus report and candidate frequency tables."""
    try:
        from lingua_codex import vulgate as _vulgate

        if hasattr(_vulgate, "get_vulgate_report"):
            report = _vulgate.get_vulgate_report()
        else:
            report = {
                "corpus": getattr(_vulgate, "VULGATE_CORPUS", []),
                "verb_frequencies": getattr(_vulgate, "VERB_FREQUENCIES", {}),
                "noun_frequencies": getattr(_vulgate, "NOUN_FREQUENCIES", {}),
            }
    except ImportError:
        report = {
            "status": "fallback",
            "description": "Vulgate Latin reference candidates from Vulgate Reference for Lingua Codex.md",
            "verbs": list(VERBS.keys()),
            "nouns": list(NOUNS.keys()),
        }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print("=" * 84)
    print("❦ VULGATE LATIN CORPUS & FREQUENCY REPORT")
    print("=" * 84)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def cmd_probator(args: argparse.Namespace) -> int:
    """Run Tool 4 (`Probator`) example library and negative linter test suite."""
    try:
        from lingua_codex.probator_runner import run_probator_suite

        report = run_probator_suite()
    except ImportError:
        # Graceful fallback verification over workspace .lcx and examples
        files = _discover_workflow_files(Path("."))
        passed = 0
        details = []
        for f in files:
            res = lint_program(f.read_text(encoding="utf-8"))
            ok = bool(res["valid"])
            if ok:
                passed += 1
            details.append({"file": str(f), "passed": ok, "errors": res["errors"]})
        report = {
            "all_passed": passed == len(files),
            "passed": passed,
            "total": len(files),
            "results": details,
        }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print("=" * 84)
        print("❦ PROBATOR — EXAMPLE LIBRARY & TEST SUITE RUNNER")
        print("=" * 84)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    all_ok = bool(report.get("all_passed", report.get("valid", True)))
    return 0 if all_ok else 1


def cmd_exec(args: argparse.Namespace) -> int:
    """Execute a `.lcx` workflow by dispatching each parsed step to a ToolBackend."""
    target = Path(args.file)
    if not target.is_file():
        print(f"Error: File not found: {target}", file=sys.stderr)
        return 1

    root = Path(__file__).resolve().parent
    input_dir = (root / args.input_dir).resolve()
    output_path = (root / args.output).resolve()

    backend_name = getattr(args, "backend", "local")
    backend_kwargs: dict[str, Any] = {}
    if backend_name == "gemini" and getattr(args, "model", None):
        backend_kwargs["model"] = args.model
    backend = create_backend(backend_name, **backend_kwargs)

    text = target.read_text(encoding="utf-8")
    ctx: dict[str, Any] = {
        "workflow_path": str(target.resolve()),
        "workflow_relpath": str(target),
        "input_dir": str(input_dir),
        "output_path": str(output_path),
        "backend": backend_name,
    }
    exec_res = execute_workflow(
        text,
        backend=backend,
        initial_payload=input_dir if input_dir.exists() else None,
        context=ctx,
    )

    if args.json:
        serializable = {
            "backend": backend_name,
            "steps_executed": exec_res["steps_executed"],
            "final_accusative": exec_res["final_accusative"],
            "schema_keys": sorted(exec_res["context"].get("schema_store", {}).keys()),
            "audit_log": exec_res["audit_log"],
            "step_results": exec_res["step_results"],
        }
        if "antigravity_tool_calls" in exec_res["context"]:
            serializable["antigravity_tool_calls"] = exec_res["context"]["antigravity_tool_calls"]
        print(json.dumps(serializable, indent=2, ensure_ascii=False))
        return 0

    print("=" * 84)
    print(f"❦ LINGUA CODEX WORKFLOW EXECUTION [{backend_name.upper()}] — {target} ({exec_res['steps_executed']} STEPS)")
    print("=" * 84)
    for entry in exec_res["audit_log"]:
        print(f"  [Step {entry['step']:02d}] {entry['latin']}")
        if entry.get("note"):
            print(f"           NOTE: {entry['note']}")
    schema_keys = sorted(exec_res["context"].get("schema_store", {}).keys())
    if schema_keys:
        print(f"\nGenitive Schema Store: {', '.join(schema_keys)}")
    print(f"Final Accusative Payload: {exec_res['final_accusative']}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    """Serve `studio.html` with a live Python JSON API backend for Flector, Lintor, and Interpres."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from urllib.parse import urlparse

    root = Path(__file__).resolve().parent
    studio_path = root / "studio.html"

    class StudioHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/studio.html"):
                body = studio_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif parsed.path == "/api/health":
                self._send_json(200, {"ok": True, "engine": "lingua_codex_python"})
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            data = json.loads(raw)
            if self.path == "/api/flector":
                res = inflect(
                    data.get("lemma", "scribere"),
                    case=data.get("case"),
                    mood=data.get("mood"),
                    number=data.get("number", "singular"),
                    person=int(data.get("person", 2)),
                    tense=data.get("tense", "present"),
                )
                self._send_json(200, res)
            elif self.path == "/api/lintor":
                res = lint_workflow(data.get("source", ""))
                res["steps"] = [s.to_dict() for s in res["steps"]]
                self._send_json(200, res)
            elif self.path == "/api/interpres":
                src = data.get("source", "")
                rt = round_trip_test(src)
                self._send_json(200, rt)
            else:
                self._send_json(404, {"error": "Unknown endpoint"})

    server = HTTPServer(("127.0.0.1", args.port), StudioHandler)
    print(f"❦ Lingua Codex Studio running at http://127.0.0.1:{args.port}/studio.html")
    server.serve_forever()
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argparse CLI parser for `lcx.py`."""
    parser = argparse.ArgumentParser(
        prog="lcx.py",
        description="Lingua Codex CLI: Flector, Lintor, Interpres, Vulgate, Probator, Parser, Mermaid, Simulator.",
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # lint
    p_lint = subparsers.add_parser(
        "lint",
        help="Lint a .lcx/.md file or directory against AGENTS.md and lingua-codex-style.md rules.",
    )
    p_lint.add_argument(
        "file_or_dir",
        nargs="?",
        default=".",
        help="Path to a .lcx/.md file or directory (defaults to current workspace).",
    )
    p_lint.add_argument("--json", action="store_true", help="Output lint report as JSON.")
    p_lint.set_defaults(func=cmd_lint)

    # parse
    p_parse = subparsers.add_parser(
        "parse",
        help="Parse a .lcx/.md file and display case roles, moods, and automatic accusative chaining.",
    )
    p_parse.add_argument("file", help="Path to a .lcx or .md file.")
    p_parse.add_argument("--json", action="store_true", help="Output only the JSON AST.")
    p_parse.set_defaults(func=cmd_parse)

    # mermaid
    p_mermaid = subparsers.add_parser(
        "mermaid",
        help="Compile a Lingua Codex file into a Mermaid diagram (sequence or flowchart).",
    )
    p_mermaid.add_argument("file", help="Path to a .lcx or .md file.")
    p_mermaid.add_argument(
        "--type",
        choices=["sequence", "flowchart"],
        default="sequence",
        help="Mermaid diagram type: 'sequence' (default) or 'flowchart'.",
    )
    p_mermaid.set_defaults(func=cmd_mermaid)

    # run
    p_run = subparsers.add_parser(
        "run",
        help="Simulate a Lingua Codex workflow and print an audited execution trace.",
    )
    p_run.add_argument("file", help="Path to a .lcx or .md file.")
    p_run.add_argument("--json", action="store_true", help="Output execution trace as JSON.")
    p_run.set_defaults(func=cmd_run)

    # lexicon
    p_lex = subparsers.add_parser(
        "lexicon",
        help="Display the Classical Latin lexicon and Rare Punctuation reference table.",
    )
    p_lex.add_argument("--json", action="store_true", help="Output lexicon as JSON.")
    p_lex.set_defaults(func=cmd_lexicon)

    # flector
    p_flector = subparsers.add_parser(
        "flector",
        help="Generate the inflected Classical/Vulgate Latin form for a noun or verb lemma.",
    )
    p_flector.add_argument("lemma", help="Dictionary lemma (e.g., 'scribere', 'liber', 'machina').")
    p_flector.add_argument("--case", choices=["nominative", "genitive", "dative", "accusative", "ablative", "vocative"], help="Target noun case.")
    p_flector.add_argument("--mood", choices=["imperative", "indicative", "subjunctive", "infinitive", "participle"], help="Target verb mood.")
    p_flector.add_argument("--number", choices=["singular", "plural"], default="singular", help="Target number ('singular' or 'plural').")
    p_flector.add_argument("--person", type=int, choices=[1, 2, 3], default=2, help="Target verb person (1, 2, or 3).")
    p_flector.add_argument("--tense", choices=["present", "imperfect", "future", "perfect"], default="present", help="Target verb tense.")
    p_flector.add_argument("--json", action="store_true", help="Output inflection result as JSON.")
    p_flector.set_defaults(func=cmd_flector)

    # lintor
    p_lintor = subparsers.add_parser(
        "lintor",
        help="Validate a Lingua Codex file and suggest morphological fixes via Flector.",
    )
    p_lintor.add_argument("file", help="Path to a .lcx or .md file.")
    p_lintor.add_argument("--json", action="store_true", help="Output Lintor report as JSON.")
    p_lintor.set_defaults(func=cmd_lintor)

    # interpres
    p_interpres = subparsers.add_parser(
        "interpres",
        help="Translate between Lingua Codex and Python, or run a round-trip equivalence check.",
    )
    p_interpres.add_argument("file", help="Path to a .lcx, .md, or .py source file.")
    p_interpres.add_argument("--to", choices=["python", "lcx"], help="Target language ('python' or 'lcx').")
    p_interpres.add_argument("--roundtrip", action="store_true", help="Run LCX -> Python -> LCX round-trip verification.")
    p_interpres.add_argument("--json", action="store_true", help="Output translation result and mapping report as JSON.")
    p_interpres.set_defaults(func=cmd_interpres)

    # vulgate
    p_vulgate = subparsers.add_parser(
        "vulgate",
        help="Display the Vulgate Latin corpus frequency report and vocabulary mappings.",
    )
    p_vulgate.add_argument("--json", action="store_true", help="Output Vulgate report as JSON.")
    p_vulgate.set_defaults(func=cmd_vulgate)

    # probator
    p_probator = subparsers.add_parser(
        "probator",
        help="Execute the Probator feature example library and negative linter test suite.",
    )
    p_probator.add_argument("--json", action="store_true", help="Output Probator test suite summary as JSON.")
    p_probator.set_defaults(func=cmd_probator)

    # exec
    p_exec = subparsers.add_parser(
        "exec",
        help="Execute a .lcx workflow by dispatching each parsed step to a ToolBackend.",
    )
    p_exec.add_argument("file", help="Path to a .lcx workflow file.")
    p_exec.add_argument(
        "--backend",
        choices=["local", "antigravity", "gemini"],
        default="local",
        help="Execution backend: 'local' (default), 'antigravity' (tool-call envelopes), or 'gemini' (live google-genai SDK).",
    )
    p_exec.add_argument("--model", default="gemini-2.5-flash", help="Gemini model name when --backend gemini.")
    p_exec.add_argument("--input-dir", default="corpus_textuum", help="Input folder for file workflows.")
    p_exec.add_argument("--output", default="relatio_summarum.md", help="Output file path for report workflows.")
    p_exec.add_argument("--json", action="store_true", help="Output execution report as JSON.")
    p_exec.set_defaults(func=cmd_exec)

    # serve
    p_serve = subparsers.add_parser(
        "serve",
        help="Serve studio.html with a live local Python API backend for Flector, Lintor, and Interpres.",
    )
    p_serve.add_argument("--port", type=int, default=8765, help="Local HTTP port (default: 8765).")
    p_serve.set_defaults(func=cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the Lingua Codex CLI."""
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
