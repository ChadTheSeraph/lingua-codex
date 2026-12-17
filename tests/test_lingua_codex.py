"""Comprehensive automated test suite for the Lingua Codex system.

Verifies:
1. Lexicon classification (`classify_token`) across all agents, tools, verbs,
   nouns, particles, morphological suffix heuristics, `LEMMAS`, and the 16 `RARE_PUNCTUATION` items.
2. Parsing (`parse_workflow`) and Automatic Accusative Chaining on `cursus-operis.lcx`
   and `.agents/skills/lingua-codex/examples/*.md`.
3. Grammar and style linting (`lint_workflow`) including the Human Audit Rule,
   Mood & Case Consistency, Sentence Simplicity, Explicit Failure Path Check,
   and Coined Word Audit.
4. Mermaid compilation (`compile_to_mermaid` for `sequence` and `flowchart`) and
   multi-agent workflow execution simulation (`simulate_workflow`).
5. Vulgate corpus mining (`lingua_codex/vulgate.py`): frequency computation,
   ecclesiastical spelling normalization, loanword filtering, and collision detection.
6. Conjugation and declension engine (`lingua_codex/flector.py`): all 5 noun
   declensions, all 4 verb conjugations + 3rd-io + deponents + irregulars
   (`esse`, `ire`, `redire`, `ferre`, `velle`, `fieri`), and `suggest_fix_for_token`.
7. Validator and linter (`lingua_codex/lintor.py`): all 6 structural/type/grammar
   checks plus Flector morphological fix suggestions.
8. Bidirectional translator (`lingua_codex/interpres.py`): `lcx_to_python`,
   `python_to_lcx`, and `round_trip_test`.
9. Example library and test suite runner (`lingua_codex/probator_runner.py`):
   `run_probator_suite` across all 7 folders in `examples/`.
10. CLI execution (`lcx.py lint`, `parse`, `mermaid`, `run`, `lexicon`, `flector`,
    `lintor`, `interpres`, `vulgate`, `probator`) and structural verification of `studio.html`.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
CHAIN_FIXTURE = FIXTURES_DIR / "chain_classic.lcx"
RETRY_ESCALATE_FIXTURE = FIXTURES_DIR / "retry_or_escalate.lcx"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import lcx
from lingua_codex import (
    AGENTS,
    BUILTIN_LEMMAS,
    IRREGULAR_VERBS,
    NOUNS,
    PARTICLES,
    RARE_PUNCTUATION,
    SHARED_CONSTRUCT_TABLE,
    TOOLS,
    VERBS,
    VULGATE_CORPUS,
    VULGATE_FORMULAS,
    VULGATE_NOUNS,
    VULGATE_VERBS,
    ParseStep,
    classify_token,
    compile_to_mermaid,
    compute_vulgate_frequencies,
    detect_lexicon_collisions,
    execute_workflow,
    format_lint_report,
    get_lemmas,
    get_vulgate_report,
    inflect,
    inflect_noun,
    inflect_verb,
    is_non_latin_loanword,
    lcx_to_python,
    lint_program,
    lint_workflow,
    normalize_ecclesiastical,
    parse_workflow,
    python_to_lcx,
    resolve_token_identity,
    round_trip_test,
    run_probator_suite,
    select_punctuation_badge,
    simulate_workflow,
    suggest_fix_for_token,
)
from lingua_codex.lexicon import LEMMAS


class TestLexiconClassification(unittest.TestCase):
    """1. Verify lexicon tables, classify_token, heuristics, and 16 RARE_PUNCTUATION marks."""

    def test_all_agents_classified(self) -> None:
        canonical_agents = set()
        for surface, expected in AGENTS.items():
            info = classify_token(surface)
            self.assertEqual(info["category"], "agent")
            self.assertEqual(info["case"], expected["case"])
            self.assertEqual(info["canonical"], expected["canonical"])
            self.assertEqual(info["meaning"], expected["role"])
            self.assertFalse(info["coined"])
            canonical_agents.add(expected["canonical"])

        self.assertTrue(
            {"Magister", "Explorator", "Scriba", "Faber", "Probator", "Servus", "Flector", "Lintor", "Interpres"}.issubset(
                canonical_agents
            )
        )

    def test_all_tools_classified_and_coined_flags(self) -> None:
        expected_coined = {"Codicem", "Pythonem", "Interfaciem"}
        for surface, expected in TOOLS.items():
            info = classify_token(surface)
            self.assertEqual(info["category"], "tool")
            self.assertEqual(info["case"], expected["case"])
            self.assertEqual(info["canonical"], expected["canonical"])
            self.assertEqual(info["coined"], surface in expected_coined)

    def test_all_verbs_classified_across_moods(self) -> None:
        moods_seen = set()
        for surface, expected in VERBS.items():
            info = classify_token(surface)
            self.assertEqual(info["category"], "verb")
            self.assertIsNone(info["case"])
            self.assertEqual(info["mood"], expected["mood"])
            self.assertEqual(info["canonical"], expected["lemma"])
            self.assertEqual(info["coined"], bool(expected["coined"]))
            moods_seen.add(info["mood"])

        self.assertEqual(moods_seen, {"indicative", "subjunctive", "imperative"})
        self.assertTrue(classify_token("verificet")["coined"])
        self.assertTrue(classify_token("verificat")["coined"])
        self.assertTrue(classify_token("verifica")["coined"])
        self.assertFalse(classify_token("colligit")["coined"])

    def test_all_nouns_and_particles_classified(self) -> None:
        for surface, expected in NOUNS.items():
            if surface in VERBS or surface in AGENTS or surface in TOOLS:
                continue
            info = classify_token(surface)
            self.assertEqual(info["category"], "noun")
            self.assertEqual(info["case"], expected["case"])
            self.assertEqual(info["canonical"], expected["lemma"])

        for surface, expected in PARTICLES.items():
            if surface in VERBS or surface in NOUNS or surface in AGENTS or surface in TOOLS:
                continue
            info = classify_token(surface)
            self.assertEqual(info["category"], "particle")
            self.assertEqual(info["case"], expected["case"])
            self.assertEqual(info["canonical"], expected["canonical"])

    def test_punctuation_stripping_and_case_insensitive_lookup(self) -> None:
        tok_agent = classify_token("Exploratori,")
        self.assertEqual(tok_agent["category"], "agent")
        self.assertEqual(tok_agent["case"], "dative")
        self.assertEqual(tok_agent["canonical"], "Explorator")

        tok_verb = classify_token("COLLIGIT.")
        self.assertEqual(tok_verb["category"], "verb")
        self.assertEqual(tok_verb["mood"], "indicative")

        tok_empty = classify_token("...")
        self.assertEqual(tok_empty["category"], "unknown")
        self.assertIsNone(tok_empty["case"])

    def test_morphological_suffix_heuristics(self) -> None:
        # Subjunctive verb heuristics (-etur, -at, -et)
        self.assertEqual(classify_token("audiat")["category"], "verb")
        self.assertEqual(classify_token("audiat")["mood"], "subjunctive")
        self.assertEqual(classify_token("doceat")["mood"], "subjunctive")
        self.assertEqual(classify_token("sequetur")["mood"], "subjunctive")

        # Indicative verb heuristic (-it)
        self.assertEqual(classify_token("audit")["category"], "verb")
        self.assertEqual(classify_token("audit")["mood"], "indicative")

        # Accusative noun heuristics (-am, -em, -um)
        self.assertEqual(classify_token("epistulam")["category"], "noun")
        self.assertEqual(classify_token("epistulam")["case"], "accusative")
        self.assertEqual(classify_token("vocem")["case"], "accusative")
        self.assertEqual(classify_token("librum")["case"], "accusative")

        # Dative noun heuristics (-ori, -ae, -o)
        self.assertEqual(classify_token("lectori")["category"], "noun")
        self.assertEqual(classify_token("lectori")["case"], "dative")
        self.assertEqual(classify_token("puellae")["case"], "dative")
        self.assertEqual(classify_token("amico")["case"], "dative")

        # Genitive noun heuristics (-is, -i)
        self.assertEqual(classify_token("programmatis")["category"], "noun")
        self.assertEqual(classify_token("programmatis")["case"], "genitive")
        self.assertEqual(classify_token("libri")["case"], "genitive")

        # Fallback unknown
        self.assertEqual(classify_token("xyz")["category"], "unknown")

    def test_rare_punctuation_has_all_16_items(self) -> None:
        self.assertEqual(len(RARE_PUNCTUATION), 16)
        expected_names = {
            "Acclamation Point",
            "Hedera",
            "Asterism",
            "Interrobang",
            "Authority Mark",
            "Irony Mark",
            "Certitude Point",
            "Love Point",
            "Doubt Point",
            "Percontation Point",
            "Elrey",
            "Question Comma",
            "Exclamation Comma",
            "Sarcmark",
            "Friendly Period",
            "Snark Mark",
        }
        actual_names = {item["name"] for item in RARE_PUNCTUATION}
        self.assertEqual(actual_names, expected_names)
        for item in RARE_PUNCTUATION:
            self.assertTrue(item.get("symbol"))
            self.assertTrue(item.get("origin"))
            self.assertTrue(item.get("meaning"))
            self.assertTrue(item.get("lingua_codex_use"))


class TestParserAndAccusativeChaining(unittest.TestCase):
    """2. Verify parse_workflow and Automatic Accusative Chaining across project files."""

    def test_fixture_parsing_and_accusative_chaining(self) -> None:
        """Strict per-line chain assertions against a frozen fixture (not a live workflow)."""
        steps = parse_workflow(CHAIN_FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(len(steps), 14)

        for step in steps:
            self.assertIsNotNone(step.note, f"Step on line {step.line_number} missing NOTE")
            self.assertTrue(len(step.note or "") > 10)

        expected_chain = [
            (1, "Magister", "Exploratori", "Memoriam", None, "fontes", "colligat", "subjunctive"),
            (4, "Explorator", None, "Codicem", "fontes", "lexicon", "redigat", "subjunctive"),
            (7, "Explorator", None, None, "lexicon", None, "conetur", "subjunctive"),
            (10, "Explorator", "Magistro", None, "lexicon", "errorem", "nuntiet", "subjunctive"),
            (13, "Explorator", "Magistro", None, "lexicon", "lexicon", "tradit", "indicative"),
            (16, "Magister", "Fabro", "Pythonem", "lexicon", "machinam", "convertat", "subjunctive"),
            (19, "Faber", "Magistro", None, "machinam", "errorem", "nuntiet", "subjunctive"),
            (22, "Faber", "Magistro", None, "machinam", "machinam", "reddit", "indicative"),
            (25, "Magister", "Scribae", "Interfaciem", "machinam", "tabulam", "vestiat", "subjunctive"),
            (28, "Scriba", "Magistro", None, "tabulam", "tabulam", "tradit", "indicative"),
            (31, "Magister", "Probatori", "Probationem", "tabulam", "tabulam", "verificet", "subjunctive"),
            (34, "Probator", "Magistro", None, "tabulam", "errorem", "nuntiet", "subjunctive"),
            (37, "Probator", "Magistro", None, "tabulam", "probationem", "reddit", "indicative"),
            (40, "Magister", None, None, "probationem", "opus", "probat", "indicative"),
        ]

        for step, exp in zip(steps, expected_chain):
            line_no, actor, recip, tool, chain_in, acc_out, verb, mood = exp
            self.assertEqual(step.line_number, line_no)
            self.assertEqual(step.nominative_agent, actor)
            self.assertEqual(step.dative_recipient, recip)
            self.assertEqual(step.ablative_tool, tool)
            self.assertEqual(step.chained_input, chain_in)
            self.assertEqual(step.accusative_object, acc_out)
            self.assertEqual(step.verb, verb)
            self.assertEqual(step.mood, mood)

        self.assertEqual(steps[0].genitive_scope, "suam")
        self.assertTrue(steps[2].has_retry)
        self.assertFalse(steps[2].is_error_report)
        self.assertFalse(steps[3].has_retry)
        self.assertTrue(steps[3].is_error_report)

    def test_retry_or_escalate_line_keeps_both_semantics(self) -> None:
        """Regression: `Si ... tunc ... iterum conetur, sin autem errorem ... nuntiet` is retry AND escalation."""
        steps = parse_workflow(RETRY_ESCALATE_FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(len(steps), 3)
        combined = steps[1]
        self.assertTrue(combined.is_conditional)
        self.assertTrue(combined.has_retry)
        self.assertTrue(combined.is_error_report)
        self.assertEqual(combined.punctuation_badge["name"], "Doubt Point")

        # The error branch must not pollute the happy-path chain.
        self.assertEqual(steps[2].chained_input, "datum")
        self.assertEqual(steps[2].accusative_object, "datum")

        seq = compile_to_mermaid(steps, diagram_type="sequence")
        self.assertIn("loop Si non succedat / Retry (Line 4)", seq)
        self.assertIn("alt Sin autem / failure (Line 4)", seq)

        flow = compile_to_mermaid(steps, diagram_type="flowchart")
        self.assertIn('-.->|"Si retry, sin autem error"|', flow)

        trace = simulate_workflow(steps)
        self.assertEqual(trace[1]["action_type"], "retry_then_escalate")

    def test_cursus_operis_smoke(self) -> None:
        """Live workflow smoke test: structural properties only, no step counts."""
        steps = parse_workflow((ROOT_DIR / "cursus-operis.lcx").read_text(encoding="utf-8"))
        self.assertGreater(len(steps), 0)
        for step in steps:
            self.assertIsNotNone(step.note)
            self.assertIsNotNone(step.nominative_agent, f"line {step.line_number} has no actor")
        self.assertEqual(steps[0].nominative_agent, "Magister")
        self.assertEqual(steps[-1].verb, "probat")
        self.assertEqual(steps[-1].mood, "indicative")
        self.assertTrue(any(s.has_retry for s in steps), "cursus-operis should contain a retry path")
        self.assertTrue(any(s.is_error_report for s in steps), "cursus-operis should contain an error path")

    def test_examples_research_chain(self) -> None:
        path = ROOT_DIR / ".agents" / "skills" / "lingua-codex" / "examples" / "research-chain.md"
        steps = parse_workflow(path.read_text(encoding="utf-8"))
        self.assertEqual(len(steps), 3)

        self.assertIsNone(steps[0].chained_input)
        self.assertEqual(steps[0].accusative_object, "fontes")
        self.assertEqual(steps[0].ablative_tool, "Interrete")

        self.assertEqual(steps[1].chained_input, "fontes")
        self.assertEqual(steps[1].accusative_object, "summam")
        self.assertEqual(steps[1].ablative_tool, "Synthesin")

        self.assertEqual(steps[2].chained_input, "summam")
        self.assertEqual(steps[2].accusative_object, "summam")
        self.assertEqual(steps[2].dative_recipient, "Magistro")

    def test_examples_delegation(self) -> None:
        path = ROOT_DIR / ".agents" / "skills" / "lingua-codex" / "examples" / "delegation.md"
        steps = parse_workflow(path.read_text(encoding="utf-8"))
        self.assertEqual(len(steps), 3)

        self.assertEqual(steps[0].nominative_agent, "Magister")
        self.assertEqual(steps[0].dative_recipient, "Scribae")
        self.assertEqual(steps[0].ablative_tool, "Memoriam")
        self.assertEqual(steps[0].genitive_scope, "suam")
        self.assertEqual(steps[0].accusative_object, "themata")
        self.assertEqual(steps[0].mood, "subjunctive")

        self.assertEqual(steps[1].nominative_agent, "Scriba")
        self.assertEqual(steps[1].dative_recipient, "Magistro")
        self.assertEqual(steps[1].chained_input, "themata")
        self.assertEqual(steps[1].accusative_object, "themata")
        self.assertEqual(steps[1].mood, "indicative")

        self.assertEqual(steps[2].nominative_agent, "Magister")
        self.assertEqual(steps[2].chained_input, "themata")
        self.assertEqual(steps[2].accusative_object, "themata")
        self.assertEqual(steps[2].verb, "probat")
        self.assertEqual(steps[2].mood, "indicative")

    def test_examples_conditional_retry(self) -> None:
        path = ROOT_DIR / ".agents" / "skills" / "lingua-codex" / "examples" / "conditional-retry.md"
        steps = parse_workflow(path.read_text(encoding="utf-8"))
        self.assertEqual(len(steps), 3)

        self.assertEqual(steps[0].nominative_agent, "Explorator")
        self.assertEqual(steps[0].accusative_object, "datum")
        self.assertFalse(steps[0].is_conditional)

        self.assertEqual(steps[1].nominative_agent, "Explorator")
        self.assertTrue(steps[1].is_conditional)
        self.assertFalse(steps[1].is_error_report)
        self.assertEqual(steps[1].chained_input, "datum")
        self.assertEqual(steps[1].mood, "subjunctive")

        self.assertEqual(steps[2].nominative_agent, "Explorator")
        self.assertEqual(steps[2].dative_recipient, "Magistro")
        self.assertTrue(steps[2].is_conditional)
        self.assertTrue(steps[2].is_error_report)
        self.assertEqual(steps[2].chained_input, "datum")
        self.assertEqual(steps[2].accusative_object, "errorem")


class TestLinterAuditRules(unittest.TestCase):
    """3. Verify lint_workflow enforces all AGENTS.md and lingua-codex-style.md rules."""

    def test_all_workspace_workflows_pass_lint(self) -> None:
        files = [
            ROOT_DIR / "cursus-operis.lcx",
            ROOT_DIR / ".agents" / "skills" / "lingua-codex" / "examples" / "conditional-retry.md",
            ROOT_DIR / ".agents" / "skills" / "lingua-codex" / "examples" / "delegation.md",
            ROOT_DIR / ".agents" / "skills" / "lingua-codex" / "examples" / "research-chain.md",
        ]
        for path in files:
            report = lint_workflow(path.read_text(encoding="utf-8"))
            self.assertTrue(report["valid"], f"{path.name} failed lint: {report['errors']}")
            self.assertEqual(report["errors"], [])

        cursus_report = lint_workflow((ROOT_DIR / "cursus-operis.lcx").read_text(encoding="utf-8"))
        self.assertEqual(cursus_report["warnings"], [])

    def test_missing_note_fails_human_audit_rule(self) -> None:
        invalid_text = "Explorator, per Interrete, fontes colligit.\n"
        report = lint_workflow(invalid_text)
        self.assertFalse(report["valid"])
        self.assertTrue(
            any("Human Audit Rule" in err and "MUST be immediately followed" in err for err in report["errors"])
        )

    def test_orphan_and_empty_note_fail_human_audit_rule(self) -> None:
        orphan_text = "NOTE: Orphan note with no preceding Latin line.\n"
        report = lint_workflow(orphan_text)
        self.assertFalse(report["valid"])
        self.assertTrue(any("Orphan 'NOTE:' line" in err for err in report["errors"]))

        empty_note_text = "Magister opus probat.\nNOTE:   \n"
        report_empty = lint_workflow(empty_note_text)
        self.assertFalse(report_empty["valid"])
        self.assertTrue(any("must contain a plain-English explanation" in err for err in report_empty["errors"]))

    def test_mood_consistency_violations(self) -> None:
        bad_cond = (
            "Si probatio cadat, Probator errorem Magistro nuntiat.\n"
            "NOTE: Conditional error report using indicative verb by mistake.\n"
        )
        rep_cond = lint_workflow(bad_cond)
        self.assertFalse(rep_cond["valid"])
        self.assertTrue(any("Mood Consistency Rule" in err for err in rep_cond["errors"]))

        bad_delegation = (
            "Magister Exploratori, per Interrete, fontes colligit.\n"
            "NOTE: Supervisor delegation using indicative mood by mistake.\n"
        )
        rep_del = lint_workflow(bad_delegation)
        self.assertFalse(rep_del["valid"])
        self.assertTrue(any("Delegated request from Magister" in err for err in rep_del["errors"]))

    def test_coined_word_and_failure_path_warnings(self) -> None:
        unnoted_coined = (
            "Explorator, per Codicem, fontes in lexicon redigat.\n"
            "NOTE: The researcher condenses sources into a lexicon using the code tool.\n"
        )
        rep = lint_workflow(unnoted_coined)
        self.assertTrue(rep["valid"])
        self.assertTrue(any("Coined Word Audit" in w for w in rep["warnings"]))
        self.assertTrue(any("Explicit Failure Path Check" in w for w in rep["warnings"]))


class TestMermaidCompilerAndSimulator(unittest.TestCase):
    """4. Verify compile_to_mermaid (sequence & flowchart) and simulate_workflow."""

    def setUp(self) -> None:
        self.cursus_text = CHAIN_FIXTURE.read_text(encoding="utf-8")
        self.cursus_steps = parse_workflow(self.cursus_text)

    def test_compile_to_mermaid_sequence(self) -> None:
        diagram = compile_to_mermaid(self.cursus_steps, diagram_type="sequence")
        self.assertTrue(diagram.startswith("sequenceDiagram"))
        self.assertIn("autonumber", diagram)
        for agent in ("Magister", "Explorator", "Faber", "Scriba", "Probator"):
            self.assertIn(f"participant {agent} as {agent}", diagram)
        self.assertIn("loop Si non succedat / Retry", diagram)
        self.assertIn("alt Si failure", diagram)
        self.assertIn("fontes -> lexicon", diagram)
        self.assertIn("lexicon -> machinam", diagram)
        self.assertIn("machinam -> tabulam", diagram)

    def test_compile_to_mermaid_flowchart(self) -> None:
        diagram = compile_to_mermaid(self.cursus_steps, diagram_type="flowchart")
        self.assertTrue(diagram.startswith("flowchart TD"))
        self.assertIn("S1", diagram)
        self.assertIn("S14", diagram)
        self.assertIn('-->|"acc: fontes"|', diagram)
        self.assertIn('-->|"acc: lexicon"|', diagram)
        self.assertIn('-->|"acc: machinam"|', diagram)
        self.assertIn('-->|"acc: tabulam"|', diagram)
        self.assertIn('-.->|"Si retry"|', diagram)
        self.assertIn('-.->|"Si error"|', diagram)

    def test_compile_to_mermaid_invalid_type_raises(self) -> None:
        with self.assertRaises(ValueError):
            compile_to_mermaid(self.cursus_steps, diagram_type="gantt")

    def test_simulate_workflow_trace_and_punctuation_ornaments(self) -> None:
        trace = simulate_workflow(self.cursus_steps)
        self.assertEqual(len(trace), 14)

        indicative_logged = [item for item in trace if item["should_log"]]
        self.assertEqual(len(indicative_logged), 5)

        self.assertEqual(trace[0]["action_type"], "delegation")
        self.assertEqual(trace[0]["badge_symbol"], "ꜛ.")
        self.assertFalse(trace[0]["should_log"])

        self.assertEqual(trace[1]["action_type"], "tool_execution")
        self.assertIn("⁂", trace[1]["latin_ornamented"])
        self.assertIn("꩜", trace[1]["latin_ornamented"])

        self.assertEqual(trace[2]["action_type"], "conditional_retry")
        self.assertEqual(trace[2]["badge_symbol"], "↯.")

        self.assertEqual(trace[3]["action_type"], "error_escalation")
        self.assertEqual(trace[3]["badge_symbol"], "‽")

        self.assertEqual(trace[4]["action_type"], "artifact_handoff")
        self.assertIn("♡.", trace[4]["latin_ornamented"])
        self.assertTrue(trace[4]["should_log"])

        self.assertEqual(trace[13]["action_type"], "approval")
        self.assertEqual(trace[13]["badge_symbol"], "†.")
        self.assertIn("\\!/", trace[13]["latin_ornamented"])
        self.assertIn("◡̇", trace[13]["note_ornamented"])
        self.assertTrue(trace[13]["should_log"])


class TestVulgateCorpusAndLexiconExpansion(unittest.TestCase):
    """5. Verify `lingua_codex/vulgate.py` corpus mining, normalization, collisions, and `LEMMAS`."""

    def test_normalize_ecclesiastical_and_loanword_filtering(self) -> None:
        self.assertEqual(normalize_ecclesiastical("coelum"), "caelum")
        self.assertEqual(normalize_ecclesiastical("Coelum"), "Caelum")
        self.assertEqual(normalize_ecclesiastical("foenum"), "faenum")
        self.assertEqual(normalize_ecclesiastical("judica"), "iudica")
        self.assertEqual(normalize_ecclesiastical("judicare"), "iudicare")
        self.assertEqual(normalize_ecclesiastical("charitas"), "caritas")
        self.assertEqual(normalize_ecclesiastical("epistola"), "epistula")

        self.assertTrue(is_non_latin_loanword("alleluia"))
        self.assertTrue(is_non_latin_loanword("cherubim"))
        self.assertTrue(is_non_latin_loanword("pascha"))
        self.assertTrue(is_non_latin_loanword("abyssus"))
        self.assertFalse(is_non_latin_loanword("verbum"))
        self.assertFalse(is_non_latin_loanword("numerus"))

    def test_compute_vulgate_frequencies(self) -> None:
        freqs = compute_vulgate_frequencies()
        self.assertGreater(freqs["total_tokens"], 200)
        self.assertGreater(freqs["unique_tokens"], 80)

        for verb_lemma in VULGATE_VERBS:
            self.assertGreaterEqual(
                freqs["verb_frequencies"].get(verb_lemma, 0),
                1,
                f"Vulgate verb '{verb_lemma}' missing from corpus frequencies",
            )

        for noun_lemma in VULGATE_NOUNS:
            self.assertGreaterEqual(
                freqs["noun_frequencies"].get(noun_lemma, 0),
                1,
                f"Vulgate noun '{noun_lemma}' missing from corpus frequencies",
            )

        for formula in VULGATE_FORMULAS:
            fname = formula["formula"]
            self.assertGreaterEqual(
                freqs["formula_occurrences"].get(fname, 0),
                1,
                f"Vulgate formula '{fname}' missing from corpus occurrences",
            )

    def test_detect_lexicon_collisions_and_vulgate_report(self) -> None:
        collisions = detect_lexicon_collisions()
        self.assertGreaterEqual(len(collisions), 7)
        tokens_flagged = {c["token"] for c in collisions}
        self.assertIn("scribe", tokens_flagged)
        self.assertIn("lege", tokens_flagged)
        self.assertIn("liber", tokens_flagged)

        report = get_vulgate_report()
        self.assertEqual(report["summary"]["verb_candidates_count"], len(VULGATE_VERBS))
        self.assertEqual(report["summary"]["noun_candidates_count"], len(VULGATE_NOUNS))
        self.assertEqual(report["summary"]["formulas_count"], len(VULGATE_FORMULAS))

        # Verify LEMMAS in lexicon.py contains all Vulgate nouns and verbs
        for n_lemma in VULGATE_NOUNS:
            self.assertIn(n_lemma, LEMMAS)
        for v_lemma in VULGATE_VERBS:
            self.assertIn(v_lemma, LEMMAS)


class TestFlectorInflectionEngine(unittest.TestCase):
    """6. Verify `lingua_codex/flector.py` across all 5 declensions, 4 conjugations, irregulars, and fix suggestions."""

    def test_all_five_noun_declensions(self) -> None:
        # 1st declension (arca, machina)
        self.assertEqual(inflect_noun("arca", case="nominative", number="singular")["form"], "arca")
        self.assertEqual(inflect_noun("arca", case="genitive", number="singular")["form"], "arcae")
        self.assertEqual(inflect_noun("arca", case="accusative", number="singular")["form"], "arcam")
        self.assertEqual(inflect_noun("arca", case="accusative", number="plural")["form"], "arcas")
        self.assertEqual(inflect_noun("arca", case="ablative", number="plural")["form"], "arcis")

        # 2nd declension (liber, numerus, verbum)
        self.assertEqual(inflect_noun("liber", case="accusative", number="singular")["form"], "librum")
        self.assertEqual(inflect_noun("liber", case="accusative", number="plural")["form"], "libros")
        self.assertEqual(inflect_noun("numerus", case="genitive", number="plural")["form"], "numerorum")
        self.assertEqual(inflect_noun("verbum", case="accusative", number="plural")["form"], "verba")

        # 3rd declension (lex, nomen, fons, Explorator)
        self.assertEqual(inflect_noun("lex", case="accusative", number="singular")["form"], "legem")
        self.assertEqual(inflect_noun("lex", case="ablative", number="singular")["form"], "lege")
        self.assertEqual(inflect_noun("nomen", case="accusative", number="plural")["form"], "nomina")
        self.assertEqual(inflect_noun("fons", case="genitive", number="plural")["form"], "fontium")
        self.assertEqual(inflect_noun("Explorator", case="dative", number="singular")["form"], "Exploratori")

        # 4th declension (cursus, cornu)
        self.assertEqual(inflect_noun("cursus", case="dative", number="singular")["form"], "cursui")
        self.assertEqual(inflect_noun("cursus", case="genitive", number="plural")["form"], "cursuum")
        self.assertEqual(inflect_noun("cornu", case="nominative", number="plural")["form"], "cornua")

        # 5th declension (res, dies)
        self.assertEqual(inflect_noun("res", case="accusative", number="singular")["form"], "rem")
        self.assertEqual(inflect_noun("res", case="genitive", number="plural")["form"], "rerum")
        self.assertEqual(inflect_noun("dies", case="ablative", number="plural")["form"], "diebus")

        # Indeclinable (nihil)
        self.assertEqual(inflect_noun("nihil", case="accusative", number="singular")["form"], "nihil")

    def test_all_verb_conjugations_and_irregulars(self) -> None:
        # 1st conjugation (creare, vocare, servare)
        self.assertEqual(inflect_verb("creare", mood="imperative", number="singular")["form"], "crea")
        self.assertEqual(inflect_verb("creare", mood="indicative", person=3)["form"], "creat")
        self.assertEqual(inflect_verb("creare", mood="subjunctive", person=3)["form"], "creet")
        self.assertEqual(inflect_verb("creare", mood="indicative", tense="perfect", person=3)["form"], "creavit")

        # 2nd conjugation (videre, delere, manere)
        self.assertEqual(inflect_verb("videre", mood="imperative", number="singular")["form"], "vide")
        self.assertEqual(inflect_verb("videre", mood="indicative", person=3)["form"], "videt")
        self.assertEqual(inflect_verb("videre", mood="subjunctive", person=3)["form"], "videat")
        self.assertEqual(inflect_verb("delere", mood="imperative", number="singular")["form"], "dele")

        # 3rd conjugation (scribere, legere, mittere, dicere)
        self.assertEqual(inflect_verb("scribere", mood="imperative", number="singular")["form"], "scribe")
        self.assertEqual(inflect_verb("scribere", mood="indicative", person=3)["form"], "scribit")
        self.assertEqual(inflect_verb("scribere", mood="subjunctive", person=3)["form"], "scribat")
        self.assertEqual(inflect_verb("dicere", mood="imperative", number="singular")["form"], "dic")

        # 3rd -io conjugation (facere, accipere)
        self.assertEqual(inflect_verb("facere", mood="imperative", number="singular")["form"], "fac")
        self.assertEqual(inflect_verb("accipere", mood="imperative", number="singular")["form"], "accipe")
        self.assertEqual(inflect_verb("accipere", mood="subjunctive", person=3)["form"], "accipiat")

        # 4th conjugation (venire, invenire)
        self.assertEqual(inflect_verb("venire", mood="imperative", number="singular")["form"], "veni")
        self.assertEqual(inflect_verb("venire", mood="subjunctive", person=3)["form"], "veniat")

        # Deponent (conari)
        self.assertEqual(inflect_verb("conari", mood="indicative", person=3)["form"], "conatur")
        self.assertEqual(inflect_verb("conari", mood="subjunctive", person=3)["form"], "conetur")

        # Irregulars (esse, ire, redire, ferre, velle, fieri)
        self.assertEqual(inflect_verb("esse", mood="indicative", person=3)["form"], "est")
        self.assertEqual(inflect_verb("esse", mood="subjunctive", person=3)["form"], "sit")
        self.assertEqual(inflect_verb("esse", mood="subjunctive", tense="imperfect", person=3)["form"], "esset")
        self.assertEqual(inflect_verb("ire", mood="imperative", number="singular")["form"], "i")
        self.assertEqual(inflect_verb("redire", mood="imperative", number="singular")["form"], "redi")
        self.assertEqual(inflect_verb("ferre", mood="imperative", number="singular")["form"], "fer")
        self.assertEqual(inflect_verb("ferre", mood="indicative", tense="perfect", person=3)["form"], "tulit")
        self.assertEqual(inflect_verb("velle", mood="indicative", person=3)["form"], "vult")
        self.assertEqual(inflect_verb("velle", mood="subjunctive", person=3)["form"], "velit")
        self.assertEqual(inflect_verb("fieri", mood="subjunctive", person=3)["form"], "fiat")

    def test_suggest_fix_for_token(self) -> None:
        fix_verb = suggest_fix_for_token("scribit", expected_mood="imperative")
        self.assertIsNotNone(fix_verb)
        self.assertEqual(fix_verb["expected_form"], "scribe")
        self.assertEqual(fix_verb["current_mood"], "indicative")

        fix_subj = suggest_fix_for_token("colligit", expected_mood="subjunctive")
        self.assertIsNotNone(fix_subj)
        self.assertEqual(fix_subj["expected_form"], "colligat")

        fix_nom = suggest_fix_for_token("Exploratorem", expected_case="nominative")
        self.assertIsNotNone(fix_nom)
        self.assertEqual(fix_nom["expected_form"], "Explorator")

        fix_dat = suggest_fix_for_token("Magister", expected_case="dative")
        self.assertIsNotNone(fix_dat)
        self.assertEqual(fix_dat["expected_form"], "Magistro")

        fix_acc = suggest_fix_for_token("fons", expected_case="accusative")
        self.assertIsNotNone(fix_acc)
        self.assertEqual(fix_acc["expected_form"], "fontem")


class TestLintorValidator(unittest.TestCase):
    """7. Verify `lingua_codex/lintor.py` across all 6 check categories and Flector fix formatting."""

    def test_check_1_unknown_words(self) -> None:
        prog = (
            "Explorator, per Interrete, blorgotronum colligit.\n"
            "NOTE: Program with an unknown token not in lexicon.py.\n"
        )
        res = lint_program(prog)
        self.assertFalse(res["valid"])
        self.assertTrue(any("unknown word 'blorgotronum' not in lexicon.py" in e for e in res["errors"]))

    def test_check_2_wrong_mood_with_exact_flector_message(self) -> None:
        prog = (
            "In principio Crea librum.\n"
            "NOTE: Create a file resource.\n\n"
            "scribit verbum in librum.\n"
            "NOTE: Wrong mood using indicative scribit instead of imperative scribe.\n\n"
            "Amen.\n"
            "NOTE: Close block.\n"
        )
        res = lint_program(prog)
        self.assertFalse(res["valid"])
        self.assertIn("Line 4: verb 'scribit' is indicative, expected imperative 'scribe'.", res["errors"])

    def test_check_3_wrong_case_subject_object_recipient(self) -> None:
        prog = (
            "Exploratorem, per Interrete, fontes colligit.\n"
            "NOTE: Wrong case on subject.\n\n"
            "Explorator, per Synthesin, fons redigit.\n"
            "NOTE: Wrong case on direct object.\n\n"
            "Explorator summam Magister tradit.\n"
            "NOTE: Wrong case on recipient.\n"
        )
        res = lint_program(prog)
        self.assertFalse(res["valid"])
        self.assertIn("Line 1: subject 'Exploratorem' is accusative, expected nominative 'Explorator'.", res["errors"])
        self.assertIn("Line 4: object 'fons' is nominative, expected accusative 'fontem'.", res["errors"])
        self.assertIn("Line 7: recipient 'Magister' is nominative, expected dative 'Magistro'.", res["errors"])

    def test_check_4_unclosed_blocks(self) -> None:
        prog = (
            'In principio Crea verbum alpha cum "Salve".\n'
            "NOTE: Open In principio without closing Amen.\n"
        )
        res = lint_program(prog)
        self.assertFalse(res["valid"])
        self.assertIn(
            "Line 1: unclosed block opened with 'In principio', expected closing marker 'Amen'.",
            res["errors"],
        )

    def test_check_5_undefined_names(self) -> None:
        prog = (
            'In principio Crea verbum alpha cum "Salve".\n'
            "NOTE: Declare alpha.\n\n"
            "Dic beta.\n"
            "NOTE: Reference undeclared variable beta.\n\n"
            "Amen.\n"
            "NOTE: Close block.\n"
        )
        res = lint_program(prog)
        self.assertFalse(res["valid"])
        self.assertIn("Line 4: undefined name 'beta' used before declaration.", res["errors"])

    def test_check_6_type_mismatches(self) -> None:
        prog = (
            'In principio Crea numerum alpha cum "Salve".\n'
            "NOTE: Type mismatch assigning Verbum literal to Numerus variable.\n\n"
            'Numera "Salve".\n'
            "NOTE: Type mismatch passing Verbum literal to Numera.\n\n"
            "Amen.\n"
            "NOTE: Close block.\n"
        )
        res = lint_program(prog)
        self.assertFalse(res["valid"])
        self.assertTrue(any("cannot assign Verbum" in e and "to Numerus" in e for e in res["errors"]))
        self.assertTrue(any("verb 'Numera' (numerare) expects" in e for e in res["errors"]))


class TestInterpresTranslator(unittest.TestCase):
    """8. Verify `lingua_codex/interpres.py` bidirectional translation and round-trip equivalence."""

    def test_round_trip_cursus_operis_and_all_positive_examples(self) -> None:
        positive_files = [
            ROOT_DIR / "cursus-operis.lcx",
            ROOT_DIR / "examples" / "01_variables" / "variables.lcx",
            ROOT_DIR / "examples" / "02_conditionals" / "conditionals.lcx",
            ROOT_DIR / "examples" / "03_loops" / "loops.lcx",
            ROOT_DIR / "examples" / "04_functions" / "functions.lcx",
            ROOT_DIR / "examples" / "05_subagents" / "subagents.lcx",
            ROOT_DIR / "examples" / "06_file_io" / "file_io.lcx",
        ]
        for path in positive_files:
            source = path.read_text(encoding="utf-8")
            rt = round_trip_test(source)
            self.assertTrue(rt["equivalent"], f"Round-trip failed for {path.name}")
            self.assertEqual(rt["unmapped_constructs"], [])

    def test_bootstrap_plain_python_to_lcx(self) -> None:
        py_src = (
            'alpha = "Salve"\n'
            "beta = 3\n"
            "gamma = True\n"
            "omega = None\n"
            "print(alpha)\n"
            "for i in range(3):\n"
            "    print(beta)\n"
            "assert gamma\n"
        )
        res = python_to_lcx(py_src)
        lcx_out = res["translated"]
        self.assertIn('Crea verbum alpha cum "Salve".', lcx_out)
        self.assertIn("Crea numerum beta cum 3.", lcx_out)
        self.assertIn("Crea signum gamma cum Veritas.", lcx_out)
        self.assertIn("Crea nomen omega cum Nihil.", lcx_out)
        self.assertIn("Dic alpha.", lcx_out)
        self.assertIn("Numera 3.", lcx_out)
        self.assertIn("Et factum est vespere et mane, dies unus.", lcx_out)
        self.assertIn("Et vidit Probator quod esset bonum.", lcx_out)
        self.assertEqual(res["unmapped_constructs"], [])


class TestProbatorSuiteRunner(unittest.TestCase):
    """9. Verify `lingua_codex/probator_runner.py` across all 7 folders in `examples/`."""

    def test_run_probator_suite_all_7_folders_pass(self) -> None:
        report = run_probator_suite()
        self.assertTrue(report["all_passed"], f"Probator suite failed: {report}")
        self.assertEqual(report["failed"], 0)
        self.assertEqual(report["total"], 9)
        self.assertEqual(
            report["feature_folders"],
            [
                "01_variables",
                "02_conditionals",
                "03_loops",
                "04_functions",
                "05_subagents",
                "06_file_io",
                "07_broken_lintor",
            ],
        )


class TestCliAndStudioVerification(unittest.TestCase):
    """10. Verify CLI subcommands (`lcx.py`) and `studio.html` structure."""

    def _run_lcx_main(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            code = lcx.main(argv)
        return code, buf.getvalue()

    def test_cli_lint_json_and_text(self) -> None:
        code, out = self._run_lcx_main(["lint", str(ROOT_DIR), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertTrue(payload["valid"])
        self.assertGreaterEqual(len(payload["files"]), 10)

        code_txt, out_txt = self._run_lcx_main(["lint", str(ROOT_DIR / "cursus-operis.lcx")])
        self.assertEqual(code_txt, 0)
        self.assertIn("ALL WORKFLOWS PASSED AUDIT", out_txt)

    def test_cli_parse_mermaid_run_and_lexicon(self) -> None:
        cursus = str(CHAIN_FIXTURE)

        code_p, out_p = self._run_lcx_main(["parse", cursus, "--json"])
        self.assertEqual(code_p, 0)
        ast_list = json.loads(out_p)
        self.assertEqual(len(ast_list), 14)

        code_m1, out_m1 = self._run_lcx_main(["mermaid", cursus, "--type", "sequence"])
        self.assertEqual(code_m1, 0)
        self.assertIn("sequenceDiagram", out_m1)

        code_m2, out_m2 = self._run_lcx_main(["mermaid", cursus, "--type", "flowchart"])
        self.assertEqual(code_m2, 0)
        self.assertIn("flowchart TD", out_m2)

        code_r, out_r = self._run_lcx_main(["run", cursus, "--json"])
        self.assertEqual(code_r, 0)
        trace = json.loads(out_r)
        self.assertEqual(len(trace), 14)

        code_l, out_l = self._run_lcx_main(["lexicon", "--json"])
        self.assertEqual(code_l, 0)
        lex_data = json.loads(out_l)
        self.assertEqual(len(lex_data["rare_punctuation"]), 16)
        self.assertIn("Magister", lex_data["agents"])

    def test_cli_flector_lintor_interpres_vulgate_probator(self) -> None:
        # flector
        code_f, out_f = self._run_lcx_main(["flector", "scribere", "--mood", "imperative", "--json"])
        self.assertEqual(code_f, 0)
        self.assertEqual(json.loads(out_f)["form"], "scribe")

        code_fn, out_fn = self._run_lcx_main(["flector", "liber", "--case", "accusative", "--number", "plural", "--json"])
        self.assertEqual(code_fn, 0)
        self.assertEqual(json.loads(out_fn)["form"], "libros")

        # lintor on valid file and broken file
        code_lv, out_lv = self._run_lcx_main(["lintor", str(ROOT_DIR / "cursus-operis.lcx"), "--json"])
        self.assertEqual(code_lv, 0)
        self.assertTrue(json.loads(out_lv)["valid"])

        broken_mood = str(ROOT_DIR / "examples" / "07_broken_lintor" / "wrong_mood.lcx")
        code_lb, out_lb = self._run_lcx_main(["lintor", broken_mood])
        self.assertEqual(code_lb, 1)
        self.assertIn("Line 4: verb 'scribit' is indicative, expected imperative 'scribe'.", out_lb)

        # interpres (--to python and --roundtrip)
        vars_lcx = str(ROOT_DIR / "examples" / "01_variables" / "variables.lcx")
        code_ip, out_ip = self._run_lcx_main(["interpres", vars_lcx, "--to", "python"])
        self.assertEqual(code_ip, 0)
        self.assertIn('alpha = "Salve"', out_ip)

        code_irt, out_irt = self._run_lcx_main(["interpres", vars_lcx, "--roundtrip", "--json"])
        self.assertEqual(code_irt, 0)
        self.assertTrue(json.loads(out_irt)["equivalent"])

        # vulgate
        code_v, out_v = self._run_lcx_main(["vulgate", "--json"])
        self.assertEqual(code_v, 0)
        v_rep = json.loads(out_v)
        self.assertEqual(v_rep["summary"]["verb_candidates_count"], 21)

        # probator
        code_pr, out_pr = self._run_lcx_main(["probator", "--json"])
        self.assertEqual(code_pr, 0)
        pr_rep = json.loads(out_pr)
        self.assertTrue(pr_rep["all_passed"])
        self.assertEqual(pr_rep["passed"], 9)

    def test_cli_subprocess_execution(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT_DIR / "lcx.py"), "lint", str(ROOT_DIR / "cursus-operis.lcx"), "--json"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertTrue(data["valid"])

    def test_studio_html_structure_and_embeds(self) -> None:
        studio_path = ROOT_DIR / "studio.html"
        self.assertTrue(studio_path.is_file())
        html = studio_path.read_text(encoding="utf-8")

        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("Lingua Codex Studio", html)
        self.assertIn('id="lcx-editor"', html)
        self.assertIn('id="chaining-track"', html)
        self.assertIn('id="linter-list"', html)
        self.assertIn('id="agent-graph"', html)
        self.assertIn('id="parsed-stream"', html)
        self.assertIn('id="punct-grid"', html)

        for preset_key in ("cursus-operis", "research-chain", "delegation", "conditional-retry"):
            self.assertIn(f'"{preset_key}"', html)

        for agent in ("Magister", "Explorator", "Faber", "Scriba", "Probator"):
            self.assertIn(agent, html)

        expected_punct_names = [
            "Acclamation Point",
            "Hedera",
            "Asterism",
            "Interrobang",
            "Authority Mark",
            "Irony Mark",
            "Certitude Point",
            "Love Point",
            "Doubt Point",
            "Percontation Point",
            "Elrey",
            "Question Comma",
            "Exclamation Comma",
            "Friendly Period",
            "Snark Mark",
        ]
        for mark_name in expected_punct_names:
            self.assertIn(mark_name, html)
        self.assertTrue("SarcMark" in html or "Sarcmark" in html)

        # Verify hardcoded "Round-Trip Equivalence: VERIFIED" claim is removed and API endpoints are wired
        self.assertNotIn("Round-Trip Equivalence: VERIFIED", html)
        self.assertIn("/api/flector", html)
        self.assertIn("/api/interpres", html)

    def test_unified_linter_and_workflow_driven_execution(self) -> None:
        """Verify unified lint_workflow catches Lintor rules and execute_workflow drives summa-librorum.lcx."""
        # 1. Unified linter: lint_workflow now catches wrong_case, wrong_mood, and unclosed_block
        for broken_name in ("wrong_case.lcx", "wrong_mood.lcx", "unclosed_block.lcx"):
            broken_path = ROOT_DIR / "examples" / "07_broken_lintor" / broken_name
            rep = lint_workflow(broken_path.read_text(encoding="utf-8"))
            self.assertFalse(rep["valid"], f"Unified lint_workflow should reject {broken_name}")
            self.assertGreater(len(rep["errors"]), 0)

        # 2. execute_workflow retry semantics (bis ad summum = 2 attempts)
        attempts = {"count": 0}

        def flaky_handler(step: ParseStep, payload: int, ctx: dict) -> int:
            attempts["count"] += 1
            if attempts["count"] < 2:
                raise RuntimeError("Transient fetch failure")
            return payload + 10

        retry_lcx = (
            "Explorator, per Interrete, datum quaerit.\n"
            "NOTE: Fetch datum.\n\n"
            "Si res non succedat, Explorator iterum conetur, bis ad summum.\n"
            "NOTE: Retry up to twice.\n\n"
            "Explorator datum Magistro tradit.\n"
            "NOTE: Return datum.\n"
        )
        res = execute_workflow(
            retry_lcx,
            handlers={("Explorator", "quaerit"): flaky_handler},
            initial_payload=5,
        )
        self.assertEqual(attempts["count"], 2)
        self.assertEqual(res["final_payload"], 15)
        self.assertEqual(res["final_accusative"], "datum")
        self.assertEqual(len(res["audit_log"]), 2)

        # 3. CLI `lcx.py exec examples/summa-librorum.lcx --json`
        summa_lcx = str(ROOT_DIR / "examples" / "summa-librorum.lcx")
        code_ex, out_ex = self._run_lcx_main(["exec", summa_lcx, "--json"])
        self.assertEqual(code_ex, 0)
        ex_data = json.loads(out_ex)
        self.assertEqual(ex_data["steps_executed"], 18)
        self.assertEqual(ex_data["final_accusative"], "opus")
        self.assertEqual(len(ex_data["audit_log"]), 11)

    def test_distributive_map_filter_predicates_genitive_schemas_and_backends(self) -> None:
        """Verify distributive map (`singulos`), ablative separation (`ab ...`), genitive schemas, and backends."""
        v2_path = ROOT_DIR / "examples" / "summa-librorum-v2.lcx"
        self.assertTrue(v2_path.is_file())
        src = v2_path.read_text(encoding="utf-8")

        # 1. Both lint_workflow and lint_program pass cleanly on v2
        wf_rep = lint_workflow(src)
        self.assertTrue(wf_rep["valid"], f"summa-librorum-v2 failed lint_workflow: {wf_rep['errors']}")
        lt_rep = lint_program(src)
        self.assertTrue(lt_rep["valid"], f"summa-librorum-v2 failed lint_program: {lt_rep['errors']}")

        # 2. ParseStep captures is_distributive, filter_predicates, and genitive_qualifiers
        steps = wf_rep["steps"]
        map_step = next(s for s in steps if s.is_distributive)
        self.assertEqual(map_step.accusative_object, "summas")
        self.assertEqual(map_step.genitive_qualifiers.get("libros"), "textuum")

        filter_step = next(s for s in steps if s.filter_predicates)
        self.assertEqual(filter_step.filter_predicates, ["erroribus", "duplicatis"])
        self.assertFalse(filter_step.is_error_report)

        report_step = next(s for s in steps if s.genitive_qualifiers.get("librum") == "relationis")
        self.assertEqual(report_step.accusative_object, "librum")

        # 3. Lintor catches wrong case after `ab` (accusative `errores` -> suggests ablative `erroribus`)
        bad_ab = (
            "Probator, per Probationem, summas ab errores purgat.\n"
            "NOTE: Deliberately wrong accusative after ab.\n"
        )
        bad_rep = lint_program(bad_ab)
        self.assertFalse(bad_rep["valid"])
        self.assertTrue(
            any("predicate 'errores' after 'ab' is accusative, expected ablative 'erroribus'" in e for e in bad_rep["errors"]),
            f"Unexpected errors: {bad_rep['errors']}",
        )

        # 4. Execute v2 with LocalToolBackend via CLI (`lcx.py exec --backend local`)
        code_loc, out_loc = self._run_lcx_main(["exec", str(v2_path), "--backend", "local", "--json"])
        self.assertEqual(code_loc, 0)
        loc_data = json.loads(out_loc)
        self.assertEqual(loc_data["backend"], "local")
        self.assertIn("libros:textuum", loc_data["schema_keys"])
        self.assertIn("librum:relationis", loc_data["schema_keys"])

        # 5. Execute v2 with AntigravityToolBackend via CLI (`lcx.py exec --backend antigravity`)
        code_ag, out_ag = self._run_lcx_main(["exec", str(v2_path), "--backend", "antigravity", "--json"])
        self.assertEqual(code_ag, 0)
        ag_data = json.loads(out_ag)
        self.assertEqual(ag_data["backend"], "antigravity")
        calls = ag_data["antigravity_tool_calls"]
        self.assertTrue(any(c["antigravity_tool"] == "invoke_subagent" for c in calls))
        self.assertTrue(any(c["distributive_map"] for c in calls))
        self.assertTrue(any(c["filter_predicates"] == ["erroribus", "duplicatis"] for c in calls))




if __name__ == "__main__":
    unittest.main(verbosity=2)
