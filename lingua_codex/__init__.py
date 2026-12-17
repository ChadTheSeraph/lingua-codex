"""Lingua Codex Package.

Provides the Classical & Vulgate Latin lexicon, morphological token classifier,
Flector (conjugation and declension engine), Lintor (validator and linter with
Flector fix suggestions), Interpres (bidirectional Lingua Codex <-> Python
translator), core parser, Mermaid diagram compiler, and multi-agent workflow
execution simulator.
"""

from __future__ import annotations

from .engine import (
    ParseStep,
    compile_to_mermaid,
    execute_workflow,
    lint_workflow,
    parse_workflow,
    select_punctuation_badge,
    simulate_workflow,
)
from .flector import (
    BUILTIN_LEMMAS,
    IRREGULAR_VERBS,
    get_lemmas,
    inflect,
    inflect_noun,
    inflect_verb,
    resolve_token_identity,
    suggest_fix_for_token,
)
from .interpres import (
    SHARED_CONSTRUCT_TABLE,
    lcx_to_python,
    python_to_lcx,
    round_trip_test,
)
from .lexicon import (
    AGENTS,
    NOUNS,
    PARTICLES,
    RARE_PUNCTUATION,
    TOOLS,
    VERBS,
    classify_token,
)
from .lintor import (
    LintDiagnostic,
    format_lint_report,
    lint_program,
)
from .probator_runner import (
    generate_example_output,
    run_probator_suite,
)
from .runtime_bindings import (
    AntigravityToolBackend,
    GeminiLiveBackend,
    LocalToolBackend,
    create_backend,
)
from .vulgate import (
    VULGATE_CORPUS,
    VULGATE_FORMULAS,
    VULGATE_NOUNS,
    VULGATE_VERBS,
    compute_vulgate_frequencies,
    detect_lexicon_collisions,
    get_vulgate_report,
    is_non_latin_loanword,
    normalize_ecclesiastical,
)

__all__ = [
    "AGENTS",
    "TOOLS",
    "VERBS",
    "NOUNS",
    "PARTICLES",
    "RARE_PUNCTUATION",
    "classify_token",
    "BUILTIN_LEMMAS",
    "IRREGULAR_VERBS",
    "get_lemmas",
    "inflect",
    "inflect_noun",
    "inflect_verb",
    "resolve_token_identity",
    "suggest_fix_for_token",
    "LintDiagnostic",
    "lint_program",
    "format_lint_report",
    "SHARED_CONSTRUCT_TABLE",
    "lcx_to_python",
    "python_to_lcx",
    "round_trip_test",
    "VULGATE_CORPUS",
    "VULGATE_VERBS",
    "VULGATE_NOUNS",
    "VULGATE_FORMULAS",
    "normalize_ecclesiastical",
    "is_non_latin_loanword",
    "compute_vulgate_frequencies",
    "detect_lexicon_collisions",
    "get_vulgate_report",
    "generate_example_output",
    "run_probator_suite",
    "ParseStep",
    "parse_workflow",
    "lint_workflow",
    "compile_to_mermaid",
    "simulate_workflow",
    "execute_workflow",
    "select_punctuation_badge",
    "LocalToolBackend",
    "AntigravityToolBackend",
    "GeminiLiveBackend",
    "create_backend",
]
