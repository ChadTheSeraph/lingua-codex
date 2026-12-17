"""Lingua Codex Bidirectional Translator (`Interpres`).

Translates Lingua Codex programs to executable Python (`lcx_to_python`) and
Python programs back to Lingua Codex (`python_to_lcx`), driven from a single
shared grammar and lexicon mapping table, with deterministic round-trip
verification (`round_trip_test`).
"""

from __future__ import annotations

import ast
import re
from typing import Any, Optional

from .engine import ParseStep, parse_workflow
from .flector import inflect_noun, inflect_verb, resolve_token_identity

# Single shared bidirectional mapping table connecting Lingua Codex and Python constructs
SHARED_CONSTRUCT_TABLE: list[dict[str, str]] = [
    {
        "id": "entry_point",
        "lcx_pattern": "In principio",
        "lcx_verb": "incipere",
        "python_construct": "# [IN_PRINCIPIO] Entry point",
        "description": "Program entry point marker (Vulgate Genesis 1:1)",
    },
    {
        "id": "block_commit",
        "lcx_pattern": "Amen",
        "lcx_verb": "probare",
        "python_construct": "# [AMEN] Block commit",
        "description": "Explicit end-of-block or commit marker",
    },
    {
        "id": "sequencing",
        "lcx_pattern": "Hoc facto",
        "lcx_verb": "facere",
        "python_construct": "# [HOC_FACTO] Sequential step",
        "description": "Ablative absolute sequencing ('after X completes, do Y')",
    },
    {
        "id": "variable_create",
        "lcx_pattern": "Crea / Fac / Serva <nomen> cum <val>",
        "lcx_verb": "creare",
        "python_construct": "<name> = <value>",
        "description": "Variable declaration or state assignment",
    },
    {
        "id": "output_print",
        "lcx_pattern": "Dic <expr>",
        "lcx_verb": "dicere",
        "python_construct": "print(<expr>)",
        "description": "Console output or declaration",
    },
    {
        "id": "file_write",
        "lcx_pattern": "Scribe <data> in <liber>",
        "lcx_verb": "scribere",
        "python_construct": "write_file(<liber>, <data>)",
        "description": "Write payload to a file or output target",
    },
    {
        "id": "file_read",
        "lcx_pattern": "Lege <liber>",
        "lcx_verb": "legere",
        "python_construct": "read_file(<liber>)",
        "description": "Read content from a file or source",
    },
    {
        "id": "conditional_if_else",
        "lcx_pattern": "Si <cond>, tunc <then>, sin autem <else>",
        "lcx_verb": "iudicare",
        "python_construct": "if <cond>: ... else: ...",
        "description": "Conditional branch with optional else escalation",
    },
    {
        "id": "loop_numera",
        "lcx_pattern": "Numera <collection_or_count> ... dies unus",
        "lcx_verb": "numerare",
        "python_construct": "for item in <iterable>:",
        "description": "Bounded iteration or counting loop",
    },
    {
        "id": "function_def_call",
        "lcx_pattern": "Voca <func> / Accipe <arg> / Da <val>",
        "lcx_verb": "vocare",
        "python_construct": "def <func>(<arg>): return <val>",
        "description": "Function declaration, argument reception, and value return",
    },
    {
        "id": "subagent_dispatch",
        "lcx_pattern": "Magister <DativeAgent>, per <Tool>, <task> <subjunctive_verb>",
        "lcx_verb": "mittere",
        "python_construct": "invoke_subagent(actor, recipient, verb, object, tool)",
        "description": "Subjunctive delegation or subagent launch",
    },
    {
        "id": "verification_assert",
        "lcx_pattern": "Et vidit <Agent> quod esset bonum",
        "lcx_verb": "videre",
        "python_construct": "assert <condition>, 'Verification failed'",
        "description": "Built-in Vulgate verification assertion",
    },
    {
        "id": "fiat_ack",
        "lcx_pattern": "Fiat <target>, et facta est <target>",
        "lcx_verb": "fieri",
        "python_construct": "<target> = acknowledge_creation('<target>')",
        "description": "Call and acknowledged creation formula",
    },
]


def _translate_single_step_to_python(
    step: ParseStep,
) -> tuple[list[str], dict[str, Any], Optional[str]]:
    """Translate a single `ParseStep` into Python line(s), a mapping report item, and optional unmapped note."""
    lat = step.latin.strip()
    low = lat.lower().rstrip(".")
    words = [w.strip(".,;:!?()[]{}") for w in lat.split() if w.strip(".,;:!?()[]{}")]
    low_words = [w.lower() for w in words]

    py_lines: list[str] = []
    construct_id = "agent_step"
    unmapped: Optional[str] = None

    has_in_principio = len(low_words) >= 2 and low_words[0] == "in" and low_words[1] == "principio"
    has_hoc_facto = len(low_words) >= 2 and low_words[0] == "hoc" and low_words[1] == "facto"
    has_amen = "amen" in low_words

    # Strip prefix markers for core statement inspection
    core_words = words[2:] if (has_in_principio or has_hoc_facto) else list(words)
    if has_amen and core_words and core_words[-1].lower() == "amen":
        core_words = core_words[:-1]
    core_low = [w.lower() for w in core_words]

    # 1. Pure `Amen.` line
    if not core_words and has_amen:
        construct_id = "block_commit"
        py_lines.append(f"lcx_commit('Amen', latin={lat!r})")

    # 2. Vulgate `Fiat <X>, et facta/factum/factus est <X>.`
    elif core_low and core_low[0] == "fiat" and "fact" in " ".join(core_low):
        construct_id = "fiat_ack"
        target = core_words[1].lower() if len(core_words) > 1 else "res"
        py_lines.append(f"{target} = lcx_fiat({target!r}, latin={lat!r})")

    # 3. Vulgate `Et vidit <Agent> quod esset bonum.`
    elif "vidit" in core_low and "quod" in core_low and "esset" in core_low:
        construct_id = "verification_assert"
        actor = step.nominative_agent or (core_words[2] if len(core_words) > 2 else "Probator")
        target = step.chained_input or "opus"
        py_lines.append(f"assert lcx_verify({actor!r}, {target!r}, latin={lat!r}), 'Verification failed'")

    # 4. Vulgate loop delimiter `Et factum est vespere et mane, dies <ordinal>.`
    elif "vespere" in core_low and "mane" in core_low and "dies" in core_low:
        construct_id = "loop_numera"
        py_lines.append(f"lcx_day_marker(latin={lat!r})")

    # 5. Imperative `Dic <expr>` -> `print(...)`
    elif core_low and core_low[0] == "dic":
        construct_id = "output_print"
        arg = " ".join(core_words[1:]) if len(core_words) > 1 else (step.chained_input or '""')
        if not (arg.startswith(('"', "'")) or arg.isdigit()):
            arg_expr = f"{arg!r}"
        else:
            arg_expr = arg
        py_lines.append(f"print({arg_expr})  # [LCX:{lat}]")

    # 6. Imperative `Crea` / `Fac` / `Serva` variable assignment
    elif core_low and core_low[0] in ("crea", "fac", "serva"):
        construct_id = "variable_create"
        # E.g. `Crea numerum x cum 10` or `Crea verbum salve cum " Ave "` or `Fac x 5`
        var_name = "res"
        val_expr = "None"
        if "cum" in core_low:
            cum_idx = core_low.index("cum")
            if cum_idx > 1:
                var_name = core_words[cum_idx - 1]
            if cum_idx + 1 < len(core_words):
                raw_val = " ".join(core_words[cum_idx + 1:])
                if raw_val.lower() == "veritas":
                    val_expr = "True"
                elif raw_val.lower() == "falsum":
                    val_expr = "False"
                elif raw_val.lower() == "nihil":
                    val_expr = "None"
                elif raw_val.isdigit() or raw_val.startswith(('"', "'")):
                    val_expr = raw_val
                else:
                    val_expr = repr(raw_val)
        elif len(core_words) >= 3:
            var_name = core_words[1]
            raw_val = core_words[2]
            val_expr = raw_val if (raw_val.isdigit() or raw_val.startswith(('"', "'"))) else repr(raw_val)
        elif len(core_words) == 2:
            var_name = core_words[1]
            val_expr = repr(var_name)
        py_lines.append(f"{var_name} = {val_expr}  # [LCX:{lat}]")

    # 7. Imperative `Scribe <data> [in <liber>]`
    elif core_low and core_low[0] == "scribe":
        construct_id = "file_write"
        if "in" in core_low:
            in_i = core_low.index("in")
            data_arg = " ".join(core_words[1:in_i]) or (step.chained_input or "data")
            file_arg = " ".join(core_words[in_i + 1:]) or "liber"
        else:
            data_arg = " ".join(core_words[1:]) or (step.chained_input or "data")
            file_arg = "output.txt"
        py_lines.append(f"write_file({file_arg!r}, {data_arg!r}, latin={lat!r})")

    # 8. Imperative `Lege <liber>`
    elif core_low and core_low[0] == "lege":
        construct_id = "file_read"
        file_arg = " ".join(core_words[1:]) or "liber"
        target_var = step.accusative_object or "lectum"
        py_lines.append(f"{target_var} = read_file({file_arg!r}, latin={lat!r})")

    # 9. Imperative `Numera <target>`
    elif core_low and core_low[0] == "numera":
        construct_id = "loop_numera"
        target_arg = core_words[1] if len(core_words) > 1 else "3"
        if target_arg.isdigit():
            py_lines.append(f"for dies in range({target_arg}):  # [LCX:{lat}]")
            py_lines.append(f"    lcx_iterate(dies, latin={lat!r})")
        else:
            py_lines.append(f"for item in lcx_collection({target_arg!r}):  # [LCX:{lat}]")
            py_lines.append(f"    lcx_iterate(item, latin={lat!r})")

    # 10. Imperative `Voca` / `Accipe` / `Da` / `Redi`
    elif core_low and core_low[0] in ("voca", "accipe", "da", "redi"):
        construct_id = "function_def_call"
        cmd = core_low[0]
        rest = " ".join(core_words[1:]) if len(core_words) > 1 else (step.chained_input or "res")
        py_lines.append(f"lcx_{cmd}({rest!r}, latin={lat!r})")

    # 11. Conditional `Si ... [tunc ...] [sin autem ...]`
    elif step.is_conditional:
        construct_id = "conditional_if_else"
        actor = step.nominative_agent or "Agent"
        cond_target = step.chained_input or step.accusative_object or "res"
        if "sin" in core_low and "autem" in core_low:
            # D1: `sin autem` runs only on the failure path (retry also failed),
            # never on success. Mirrors engine retry_then_escalate semantics.
            py_lines.append(f"if not lcx_succeeded({cond_target!r}):  # [LCX:{lat}]")
            py_lines.append(f"    lcx_retry(actor={actor!r}, target={cond_target!r})")
            py_lines.append(f"    if not lcx_succeeded({cond_target!r}):")
            py_lines.append(f"        lcx_report_error(actor={actor!r}, recipient={(step.dative_recipient or 'Magistro')!r})")
        elif step.is_error_report:
            py_lines.append(f"if lcx_failed({cond_target!r}):  # [LCX:{lat}]")
            py_lines.append(
                f"    lcx_report_error(actor={actor!r}, recipient={(step.dative_recipient or 'Magistro')!r}, latin={lat!r})"
            )
        else:
            py_lines.append(f"if not lcx_succeeded({cond_target!r}):  # [LCX:{lat}]")
            py_lines.append(
                f"    lcx_retry(actor={actor!r}, verb={(step.verb or 'conetur')!r}, latin={lat!r})"
            )

    # 12. Subjunctive Delegation (`Magister <Dative> ...`) or `Mitte`
    elif (step.dative_recipient and step.mood == "subjunctive") or (core_low and core_low[0] == "mitte"):
        construct_id = "subagent_dispatch"
        lhs = f"{step.accusative_object} = " if step.accusative_object and step.accusative_object.isidentifier() else ""
        py_lines.append(
            f"{lhs}invoke_subagent("
            f"actor={(step.nominative_agent or 'Magister')!r}, "
            f"recipient={(step.dative_recipient or 'Servus')!r}, "
            f"verb={(step.verb or 'mittat')!r}, "
            f"target={(step.accusative_object or step.chained_input)!r}, "
            f"chained_input={step.chained_input!r}, "
            f"tool={step.ablative_tool!r}, "
            f"scope={step.genitive_scope!r}, "
            f"mood={step.mood!r}, "
            f"latin={lat!r})"
        )

    # 13. General Agent Workflow Step (Indicative or Subjunctive action/handoff)
    else:
        construct_id = "agent_step"
        lhs = f"{step.accusative_object} = " if step.accusative_object and step.accusative_object.isidentifier() else ""
        py_lines.append(
            f"{lhs}agent_step("
            f"actor={step.nominative_agent!r}, "
            f"recipient={step.dative_recipient!r}, "
            f"verb={step.verb!r}, "
            f"target={step.accusative_object!r}, "
            f"chained_input={step.chained_input!r}, "
            f"tool={step.ablative_tool!r}, "
            f"scope={step.genitive_scope!r}, "
            f"mood={step.mood!r}, "
            f"latin={lat!r})"
        )
        if step.mood == "unknown":
            unmapped = f"Line {step.line_number}: unclassified verb mood in '{lat}'"

    if step.note:
        py_lines.append(f"# NOTE: {step.note}")

    mapping_item = {
        "line": step.line_number,
        "construct_id": construct_id,
        "latin": lat,
        "python": py_lines[0] if py_lines else "",
        "mood": step.mood,
        "chained_input": step.chained_input,
        "accusative_object": step.accusative_object,
    }
    return py_lines, mapping_item, unmapped


def lcx_to_python(source: str) -> dict[str, Any]:
    """Translate a Lingua Codex program into equivalent executable Python source.

    Returns:
        `{"source": str, "translated": str, "mapping_report": list[dict], "unmapped_constructs": list[str]}`
    """
    steps = parse_workflow(source)
    header_lines: list[str] = [
        "# Generated by Lingua Codex Interpres (LCX -> Python)",
        "from __future__ import annotations",
        "",
    ]
    body_lines: list[str] = []
    mapping_report: list[dict[str, Any]] = []
    unmapped_constructs: list[str] = []

    for step in steps:
        py_lines, report_item, unmapped = _translate_single_step_to_python(step)
        body_lines.extend(py_lines)
        body_lines.append("")
        mapping_report.append(report_item)
        if unmapped:
            unmapped_constructs.append(unmapped)

    translated = "\n".join(header_lines + body_lines).rstrip() + "\n"
    return {
        "source": source,
        "translated": translated,
        "mapping_report": mapping_report,
        "unmapped_constructs": unmapped_constructs,
    }


def _extract_kwarg_str(call_node: ast.Call, key: str) -> Optional[str]:
    """Extract a constant string keyword argument from an `ast.Call` node."""
    for kw in call_node.keywords:
        if kw.arg == key and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
            return kw.value.value
    return None


def _python_stmt_to_lcx(
    stmt: ast.stmt,
    source_lines: list[str],
    mapping_report: list[dict[str, Any]],
    unmapped_constructs: list[str],
) -> list[tuple[str, str]]:
    """Convert a single Python AST statement into `[(latin_line, note_line), ...]`."""
    lineno = getattr(stmt, "lineno", 1)
    raw_src_line = source_lines[lineno - 1].strip() if 0 < lineno <= len(source_lines) else ""

    # Check if the raw source line carries a preserved `[LCX:...]` tag from `lcx_to_python`
    lcx_tag_match = re.search(r"#\s*\[LCX:(.+?)\]$", raw_src_line)
    if lcx_tag_match:
        latin = lcx_tag_match.group(1).strip()
        note = f"Translated from Python statement at line {lineno}."
        mapping_report.append(
            {"line": lineno, "construct_id": "preserved_lcx_tag", "python": raw_src_line, "latin": latin}
        )
        return [(latin, note)]

    # Check if a call inside `stmt` has `latin="..."` keyword argument
    call_node: Optional[ast.Call] = None
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
        call_node = stmt.value
    elif isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Call):
        call_node = stmt.value
    elif isinstance(stmt, ast.Assert) and isinstance(stmt.test, ast.Call):
        call_node = stmt.test

    if call_node is not None:
        embedded_latin = _extract_kwarg_str(call_node, "latin")
        if embedded_latin:
            note = f"Restored from structured Lingua Codex call at line {lineno}."
            mapping_report.append(
                {
                    "line": lineno,
                    "construct_id": "structured_call",
                    "python": raw_src_line,
                    "latin": embedded_latin,
                }
            )
            return [(embedded_latin, note)]

    # 1. Variable Assignment (`x = val`)
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
        var_name = stmt.targets[0].id
        val_node = stmt.value
        if isinstance(val_node, ast.Constant):
            val_v = val_node.value
            if isinstance(val_v, bool):
                lit_str = "Veritas" if val_v else "Falsum"
                type_acc = inflect_noun("signum", case="accusative")["form"]
            elif val_v is None:
                lit_str = "Nihil"
                type_acc = inflect_noun("nomen", case="accusative")["form"]
            elif isinstance(val_v, (int, float)):
                lit_str = str(val_v)
                type_acc = inflect_noun("numerus", case="accusative")["form"]
            else:
                lit_str = f'"{val_v}"'
                type_acc = inflect_noun("verbum", case="accusative")["form"]
            imp_verb = inflect_verb("creare", mood="imperative")["form"].capitalize()
            latin = f"{imp_verb} {type_acc} {var_name} cum {lit_str}."
            note = f"Create {type_acc} variable '{var_name}' with value {lit_str}."
            mapping_report.append(
                {"line": lineno, "construct_id": "variable_create", "python": raw_src_line, "latin": latin}
            )
            return [(latin, note)]

        if isinstance(val_node, ast.Call) and isinstance(val_node.func, ast.Name):
            fname = val_node.func.id
            if fname in ("read_file", "open"):
                arg_str = (
                    str(val_node.args[0].value)
                    if (val_node.args and isinstance(val_node.args[0], ast.Constant))
                    else "librum"
                )
                imp_verb = inflect_verb("legere", mood="imperative")["form"].capitalize()
                latin = f"{imp_verb} {arg_str} in {var_name}."
                note = f"Read file '{arg_str}' into '{var_name}'."
                mapping_report.append(
                    {"line": lineno, "construct_id": "file_read", "python": raw_src_line, "latin": latin}
                )
                return [(latin, note)]

        val_src = ast.unparse(val_node)
        latin = f"Fac {var_name} cum {val_src}."
        note = f"Assign expression '{val_src}' to '{var_name}'."
        mapping_report.append(
            {"line": lineno, "construct_id": "variable_create", "python": raw_src_line, "latin": latin}
        )
        return [(latin, note)]

    # 2. Expression / Function Call (`print(...)`, `write_file(...)`, `invoke_subagent(...)`, etc.)
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
        cnode = stmt.value
        func_name = ast.unparse(cnode.func)
        if func_name == "print":
            arg_str = ast.unparse(cnode.args[0]) if cnode.args else '""'
            imp_verb = inflect_verb("dicere", mood="imperative")["form"].capitalize()
            latin = f"{imp_verb} {arg_str}."
            note = f"Output {arg_str} using the imperative of dicere."
            mapping_report.append(
                {"line": lineno, "construct_id": "output_print", "python": raw_src_line, "latin": latin}
            )
            return [(latin, note)]

        if func_name in ("write_file", "Path.write_text"):
            target_file = ast.unparse(cnode.args[0]) if cnode.args else "librum"
            payload = ast.unparse(cnode.args[1]) if len(cnode.args) > 1 else "verbum"
            imp_verb = inflect_verb("scribere", mood="imperative")["form"].capitalize()
            latin = f"{imp_verb} {payload} in {target_file}."
            note = f"Write {payload} into {target_file}."
            mapping_report.append(
                {"line": lineno, "construct_id": "file_write", "python": raw_src_line, "latin": latin}
            )
            return [(latin, note)]

        if func_name == "invoke_subagent":
            actor = _extract_kwarg_str(cnode, "actor") or "Magister"
            recipient = _extract_kwarg_str(cnode, "recipient") or "Exploratori"
            verb = _extract_kwarg_str(cnode, "verb") or "mittat"
            target = _extract_kwarg_str(cnode, "target") or "fontes"
            tool = _extract_kwarg_str(cnode, "tool")
            tool_clause = f", per {tool}," if tool else ""
            latin = f"{actor} {recipient}{tool_clause} {target} {verb}."
            note = f"The {actor} delegates '{target}' to {recipient} ({verb})."
            mapping_report.append(
                {"line": lineno, "construct_id": "subagent_dispatch", "python": raw_src_line, "latin": latin}
            )
            return [(latin, note)]

        args_repr = ", ".join(ast.unparse(a) for a in cnode.args)
        imp_verb = inflect_verb("vocare", mood="imperative")["form"].capitalize()
        latin = f"{imp_verb} {func_name} {args_repr}".strip() + "."
        note = f"Call function '{func_name}' with arguments ({args_repr})."
        mapping_report.append(
            {"line": lineno, "construct_id": "function_def_call", "python": raw_src_line, "latin": latin}
        )
        return [(latin, note)]

    # 3. Conditional `if ...: ... else: ...`
    if isinstance(stmt, ast.If):
        # Check if any inner statement in body has a preserved `latin=` kwarg
        for inner in stmt.body:
            if isinstance(inner, ast.Expr) and isinstance(inner.value, ast.Call):
                emb = _extract_kwarg_str(inner.value, "latin")
                if emb:
                    mapping_report.append(
                        {"line": lineno, "construct_id": "conditional_if_else", "python": raw_src_line, "latin": emb}
                    )
                    return [(emb, f"Conditional guard restored from line {lineno}.")]

        cond_str = ast.unparse(stmt.test)
        then_pairs: list[tuple[str, str]] = []
        for s in stmt.body:
            then_pairs.extend(_python_stmt_to_lcx(s, source_lines, mapping_report, unmapped_constructs))
        then_latin = then_pairs[0][0].rstrip(".") if then_pairs else "iterum conetur"

        if stmt.orelse:
            else_pairs: list[tuple[str, str]] = []
            for s in stmt.orelse:
                else_pairs.extend(_python_stmt_to_lcx(s, source_lines, mapping_report, unmapped_constructs))
            else_latin = else_pairs[0][0].rstrip(".") if else_pairs else "errorem Magistro nuntiet"
            latin = f"Si res non succedat, tunc {then_latin}, sin autem {else_latin}."
            note = f"If condition ({cond_str}) holds, then {then_latin}, otherwise {else_latin}."
        else:
            latin = f"Si res non succedat, tunc {then_latin}."
            note = f"If condition ({cond_str}) holds, then {then_latin}."

        mapping_report.append(
            {"line": lineno, "construct_id": "conditional_if_else", "python": raw_src_line, "latin": latin}
        )
        return [(latin, note)]

    # 4. For loop (`for i in range(N):` or `for item in col:`)
    if isinstance(stmt, ast.For):
        for inner in stmt.body:
            if isinstance(inner, ast.Expr) and isinstance(inner.value, ast.Call):
                emb = _extract_kwarg_str(inner.value, "latin")
                if emb:
                    return [(emb, f"Loop iteration restored from line {lineno}.")]

        iter_src = ast.unparse(stmt.iter)
        count_match = re.fullmatch(r"range\((\d+)\)", iter_src)
        target_arg = count_match.group(1) if count_match else iter_src
        imp_verb = inflect_verb("numerare", mood="imperative")["form"].capitalize()
        pairs: list[tuple[str, str]] = [
            (f"{imp_verb} {target_arg}.", f"Iterate over {target_arg} using the imperative of numerare.")
        ]
        for s in stmt.body:
            pairs.extend(_python_stmt_to_lcx(s, source_lines, mapping_report, unmapped_constructs))
        pairs.append(
            (
                "Et factum est vespere et mane, dies unus.",
                "And it was evening and morning, one day (Vulgate loop iteration delimiter).",
            )
        )
        mapping_report.append(
            {"line": lineno, "construct_id": "loop_numera", "python": raw_src_line, "latin": pairs[0][0]}
        )
        return pairs

    # 5. Function definition (`def f(a): ...`)
    if isinstance(stmt, ast.FunctionDef):
        args_list = [a.arg for a in stmt.args.args]
        arg_clause = f" cum {', '.join(args_list)}" if args_list else ""
        pairs = [
            (
                f"Voca nomen {stmt.name}{arg_clause}.",
                f"Declare function '{stmt.name}' receiving arguments ({', '.join(args_list)}).",
            )
        ]
        for s in stmt.body:
            pairs.extend(_python_stmt_to_lcx(s, source_lines, mapping_report, unmapped_constructs))
        mapping_report.append(
            {"line": lineno, "construct_id": "function_def_call", "python": raw_src_line, "latin": pairs[0][0]}
        )
        return pairs

    # 6. Return statement (`return val`)
    if isinstance(stmt, ast.Return):
        val_str = ast.unparse(stmt.value) if stmt.value else "nihil"
        imp_verb = inflect_verb("dare", mood="imperative")["form"].capitalize()
        latin = f"{imp_verb} {val_str}."
        note = f"Return value {val_str} using the imperative of dare."
        mapping_report.append(
            {"line": lineno, "construct_id": "function_def_call", "python": raw_src_line, "latin": latin}
        )
        return [(latin, note)]

    # 7. Assert statement (`assert ...`)
    if isinstance(stmt, ast.Assert):
        cond_str = ast.unparse(stmt.test)
        latin = "Et vidit Probator quod esset bonum."
        note = f"And the tester saw that it was good (assertion: {cond_str})."
        mapping_report.append(
            {"line": lineno, "construct_id": "verification_assert", "python": raw_src_line, "latin": latin}
        )
        return [(latin, note)]

    # Unmapped Python construct fallback
    stmt_type = type(stmt).__name__
    unmapped_msg = f"Line {lineno}: Python construct '{stmt_type}' ({raw_src_line}) has no direct one-to-one Vulgate grammar form."
    unmapped_constructs.append(unmapped_msg)
    latin = "Explorator opus videt."
    note = f"Fallback inspection for unmapped Python {stmt_type}: {raw_src_line}"
    return [(latin, note)]


def python_to_lcx(source: str) -> dict[str, Any]:
    """Translate Python source code into Lingua Codex with `NOTE:` lines.

    Returns:
        `{"source": str, "translated": str, "mapping_report": list[dict], "unmapped_constructs": list[str]}`
    """
    source_lines = source.splitlines()
    mapping_report: list[dict[str, Any]] = []
    unmapped_constructs: list[str] = []

    # Collect `# NOTE: ...` comments by line number so preserved notes survive round-trip
    notes_by_prev_line: dict[int, str] = {}
    for idx, line in enumerate(source_lines, start=1):
        stripped = line.strip()
        if stripped.startswith("# NOTE:"):
            notes_by_prev_line[idx] = stripped[7:].strip()

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        unmapped_constructs.append(f"Python SyntaxError at line {exc.lineno}: {exc.msg}")
        return {
            "source": source,
            "translated": "",
            "mapping_report": mapping_report,
            "unmapped_constructs": unmapped_constructs,
        }

    output_blocks: list[str] = []
    for stmt in tree.body:
        # Skip `from __future__ import annotations` or module docstring
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            continue
        if (
            isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Constant)
            and isinstance(stmt.value.value, str)
        ):
            continue

        pairs = _python_stmt_to_lcx(stmt, source_lines, mapping_report, unmapped_constructs)
        end_lineno = getattr(stmt, "end_lineno", getattr(stmt, "lineno", 1))
        preserved_note = notes_by_prev_line.get(end_lineno + 1)

        for p_idx, (lat, default_note) in enumerate(pairs):
            note_to_use = preserved_note if (p_idx == len(pairs) - 1 and preserved_note) else default_note
            output_blocks.append(f"{lat}\nNOTE: {note_to_use}")

    translated = "\n\n".join(output_blocks) + ("\n" if output_blocks else "")
    return {
        "source": source,
        "translated": translated,
        "mapping_report": mapping_report,
        "unmapped_constructs": unmapped_constructs,
    }


def _normalize_lcx_text(text: str) -> list[tuple[str, str]]:
    """Extract normalized `(latin, note)` pairs from a Lingua Codex text for equivalence comparison."""
    steps = parse_workflow(text)
    return [(s.latin.strip(), (s.note or "").strip()) for s in steps]


def round_trip_test(source: str) -> dict[str, Any]:
    """Translate Lingua Codex -> Python -> Lingua Codex and verify semantic/textual equivalence."""
    to_py = lcx_to_python(source)
    intermediate_py = to_py["translated"]
    back_to_lcx = python_to_lcx(intermediate_py)
    round_tripped_lcx = back_to_lcx["translated"]

    orig_pairs = _normalize_lcx_text(source)
    rt_pairs = _normalize_lcx_text(round_tripped_lcx)
    orig_latin_only = [lat for lat, _ in orig_pairs]
    rt_latin_only = [lat for lat, _ in rt_pairs]

    equivalent = (orig_latin_only == rt_latin_only) and len(orig_latin_only) > 0

    return {
        "equivalent": equivalent,
        "original": source,
        "intermediate_python": intermediate_py,
        "round_tripped_lcx": round_tripped_lcx,
        "step_count": len(orig_pairs),
        "mapping_report": to_py["mapping_report"],
        "unmapped_constructs": to_py["unmapped_constructs"] + back_to_lcx["unmapped_constructs"],
    }
