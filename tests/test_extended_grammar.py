"""Test suite for the three extended Lingua Codex grammar features:
1. Element-wise iteration (`map`) via distributive adjectives (`singulos`/`singulas`/`singula`/`per singulos`)
2. Filter predicates via ablative of separation (`ab`/`de`/`ex` + ablative, with `et`/`aut` chains)
3. Genitive schema qualifiers (`libros textuum`, `librum relationis`, and nested chains)

Contains 12 small Latin programs combining all three features, including edge cases
(empty collections, nested qualifiers, chained map-then-filter, free word order,
neuter plurals, imperative/subjunctive moods, coexisting schemas, and negative lint cases).
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lingua_codex import (
    ParseStep,
    execute_workflow,
    lint_program,
    lint_workflow,
    parse_workflow,
)


class TestExtendedGrammarPrograms(unittest.TestCase):
    """12 small Latin programs testing map, filter predicates, and genitive schema qualifiers."""

    def _assert_clean_lint(self, program_name: str, src: str) -> list[ParseStep]:
        wf = lint_workflow(src)
        lt = lint_program(src)
        self.assertTrue(
            wf["valid"],
            f"[{program_name}] lint_workflow failed: {wf['errors']}",
        )
        self.assertTrue(
            lt["valid"],
            f"[{program_name}] lint_program failed: {lt['errors']}",
        )
        return wf["steps"]

    # ------------------------------------------------------------------
    # Program 1: Core chained map -> filter -> compile with all 3 features
    # ------------------------------------------------------------------
    def test_01_map_then_filter_chain(self) -> None:
        src = (
            "In principio, Explorator, per Synthesin, singulos libros textuum in summas redigit.\n"
            "NOTE: Map element-wise over text files into summaries.\n\n"
            "Probator, per Probationem, summas ab erroribus et duplicatis purgat.\n"
            "NOTE: Filter summaries by removing errors and duplicates.\n\n"
            "Scriba, per Codicem, summas in librum relationis congregat, Amen.\n"
            "NOTE: Compile filtered summaries into a report file (Codicem is coined).\n"
        )
        steps = self._assert_clean_lint("01_map_then_filter_chain", src)
        self.assertEqual(len(steps), 3)

        self.assertTrue(steps[0].is_distributive)
        self.assertEqual(steps[0].accusative_object, "summas")
        self.assertEqual(steps[0].genitive_qualifiers, {"libros": "textuum"})

        self.assertFalse(steps[1].is_distributive)
        self.assertFalse(steps[1].is_error_report)
        self.assertEqual(steps[1].chained_input, "summas")
        self.assertEqual(steps[1].filter_predicates, ["erroribus", "duplicatis"])

        self.assertEqual(steps[2].chained_input, "summas")
        self.assertEqual(steps[2].accusative_object, "librum")
        self.assertEqual(steps[2].genitive_qualifiers, {"librum": "relationis"})

    # ------------------------------------------------------------------
    # Program 2: Edge case — Empty collection through map + filter
    # ------------------------------------------------------------------
    def test_02_empty_collection_map_and_filter(self) -> None:
        src = (
            "In principio, Explorator, per Synthesin, singulos libros textuum in summas redigit.\n"
            "NOTE: Map over an empty collection of text files.\n\n"
            "Probator, per Probationem, summas ab erroribus et duplicatis purgat.\n"
            "NOTE: Filter an empty summary collection without error.\n\n"
            "Scriba, per Codicem, summas in librum relationis congregat, Amen.\n"
            "NOTE: Compile empty report safely (Codicem is coined).\n"
        )
        self._assert_clean_lint("02_empty_collection", src)

        def map_docs(step: ParseStep, payload: list, ctx: dict) -> list:
            self.assertTrue(step.is_distributive)
            return [f"summa({x})" for x in payload]

        def filter_sums(step: ParseStep, payload: list, ctx: dict) -> list:
            self.assertEqual(step.filter_predicates, ["erroribus", "duplicatis"])
            return [x for x in payload if "ERR" not in x]

        def compile_rep(step: ParseStep, payload: list, ctx: dict) -> str:
            return "\n".join(payload) if payload else "(nihil)"

        res = execute_workflow(
            src,
            handlers={
                ("Explorator", "redigit"): map_docs,
                ("Probator", "purgat"): filter_sums,
                ("Scriba", "congregat"): compile_rep,
            },
            initial_payload=[],
        )
        self.assertEqual(res["final_payload"], "(nihil)")
        self.assertEqual(res["context"]["schema_store"]["librum:relationis"], "(nihil)")

    # ------------------------------------------------------------------
    # Program 3: Edge case — Nested genitive qualifiers & dual-qualified map
    # ------------------------------------------------------------------
    def test_03_nested_genitive_qualifiers(self) -> None:
        src = (
            "In principio, Explorator, per Synthesin, singulos libros textuum relationis in summas relationis redigit.\n"
            "NOTE: Map nested-qualified text files (libros textuum relationis) into report summaries (summas relationis).\n\n"
            "Probator, per Probationem, summas relationis ab erroribus purgat, Amen.\n"
            "NOTE: Filter report summaries from errors.\n"
        )
        steps = self._assert_clean_lint("03_nested_genitive_qualifiers", src)
        self.assertTrue(steps[0].is_distributive)
        self.assertEqual(steps[0].accusative_object, "summas")
        # Both source nested chain and target qualifier should be captured
        self.assertEqual(steps[0].genitive_qualifiers.get("libros"), "textuum relationis")
        self.assertEqual(steps[0].genitive_qualifiers.get("summas"), "relationis")
        self.assertEqual(steps[1].genitive_qualifiers.get("summas"), "relationis")
        self.assertEqual(steps[1].filter_predicates, ["erroribus"])

    # ------------------------------------------------------------------
    # Program 4: Edge case — Chained map -> filter -> map pipeline
    # ------------------------------------------------------------------
    def test_04_chained_map_filter_map_pipeline(self) -> None:
        src = (
            "In principio, Explorator, per Synthesin, singulos libros textuum in summas redigit.\n"
            "NOTE: First map: condense each text file into a summary.\n\n"
            "Probator, per Probationem, summas ab erroribus et duplicatis purgat.\n"
            "NOTE: Filter out errors and duplicates.\n\n"
            "Scriba, per Synthesin, singulas summas in verba relationis redigit, Amen.\n"
            "NOTE: Second map: transform each clean summary into report strings.\n"
        )
        steps = self._assert_clean_lint("04_chained_map_filter_map", src)
        self.assertTrue(steps[0].is_distributive)
        self.assertEqual(steps[0].accusative_object, "summas")
        self.assertFalse(steps[1].is_distributive)
        self.assertEqual(steps[1].filter_predicates, ["erroribus", "duplicatis"])
        self.assertTrue(steps[2].is_distributive)
        self.assertEqual(steps[2].chained_input, "summas")
        self.assertEqual(steps[2].accusative_object, "verba")
        self.assertEqual(steps[2].genitive_qualifiers.get("verba"), "relationis")

        # Execute end-to-end with real data containing an error and a duplicate
        raw_files = ["docA", "ERR_bad", "docA", "docB"]
        res = execute_workflow(
            src,
            handlers={
                ("Explorator", "redigit"): lambda s, p, c: [f"S:{x}" for x in p],
                ("Probator", "purgat"): lambda s, p, c: list(
                    dict.fromkeys(x for x in p if "ERR" not in x)
                ),
                ("Scriba", "redigit"): lambda s, p, c: [x.upper() for x in p],
            },
            initial_payload=raw_files,
        )
        self.assertEqual(res["final_payload"], ["S:DOCA", "S:DOCB"])
        self.assertEqual(res["context"]["schema_store"]["verba:relationis"], ["S:DOCA", "S:DOCB"])

    # ------------------------------------------------------------------
    # Program 5: Edge case — Disjunctive (`aut`), 3-item filter, and `de`
    # ------------------------------------------------------------------
    def test_05_disjunctive_and_three_item_filter(self) -> None:
        src = (
            "In principio, Explorator, per Synthesin, singulos libros textuum in summas redigit.\n"
            "NOTE: Map text files into summaries.\n\n"
            "Probator, per Probationem, summas ab erroribus aut duplicatis et tenebris purgat.\n"
            "NOTE: Filter summaries from errors or duplicates and darkness.\n\n"
            "Probator, per Probationem, summas de erroribus iudicat, Amen.\n"
            "NOTE: Evaluate summaries concerning errors.\n"
        )
        steps = self._assert_clean_lint("05_disjunctive_three_item_filter", src)
        self.assertEqual(steps[1].filter_predicates, ["erroribus", "duplicatis", "tenebris"])
        self.assertEqual(steps[2].filter_predicates, ["erroribus"])

    # ------------------------------------------------------------------
    # Program 6: Edge case — Free word order with all three features
    # ------------------------------------------------------------------
    def test_06_free_word_order_all_three(self) -> None:
        src = (
            "In principio, ab erroribus et duplicatis, Probator, per Probationem, singulas summas textuum purgat.\n"
            "NOTE: Free word order placing the ablative separation phrase first.\n\n"
            "In librum relationis, Scriba, per Codicem, singulas summas congregat, Amen.\n"
            "NOTE: Free word order placing the target phrase first (Codicem is coined).\n"
        )
        steps = self._assert_clean_lint("06_free_word_order", src)
        self.assertEqual(steps[0].nominative_agent, "Probator")
        self.assertTrue(steps[0].is_distributive)
        self.assertEqual(steps[0].filter_predicates, ["erroribus", "duplicatis"])
        self.assertEqual(steps[0].accusative_object, "summas")
        self.assertEqual(steps[0].genitive_qualifiers.get("summas"), "textuum")

        self.assertEqual(steps[1].nominative_agent, "Scriba")
        self.assertTrue(steps[1].is_distributive)
        self.assertEqual(steps[1].accusative_object, "librum")
        self.assertEqual(steps[1].genitive_qualifiers.get("librum"), "relationis")

    # ------------------------------------------------------------------
    # Program 7: Edge case — Imperative mood combining all three features
    # ------------------------------------------------------------------
    def test_07_imperative_command_all_three(self) -> None:
        src = (
            "In principio, Redige singulos libros textuum in summas.\n"
            "NOTE: Direct imperative command to map each text file into summaries.\n\n"
            "Purga singulas summas textuum ab erroribus et duplicatis.\n"
            "NOTE: Direct imperative command to filter each text summary from errors and duplicates.\n\n"
            "Congrega summas in librum relationis, Amen.\n"
            "NOTE: Direct imperative command to compile summaries into a report file.\n"
        )
        steps = self._assert_clean_lint("07_imperative_all_three", src)
        self.assertEqual(steps[0].mood, "imperative")
        self.assertTrue(steps[0].is_distributive)
        self.assertEqual(steps[0].genitive_qualifiers.get("libros"), "textuum")

        self.assertEqual(steps[1].mood, "imperative")
        self.assertTrue(steps[1].is_distributive)
        self.assertEqual(steps[1].filter_predicates, ["erroribus", "duplicatis"])
        self.assertEqual(steps[1].genitive_qualifiers.get("summas"), "textuum")

        self.assertEqual(steps[2].mood, "imperative")
        self.assertEqual(steps[2].accusative_object, "librum")
        self.assertEqual(steps[2].genitive_qualifiers.get("librum"), "relationis")

    # ------------------------------------------------------------------
    # Program 8: Subjunctive delegation + bounded retry + error guard
    # ------------------------------------------------------------------
    def test_08_subjunctive_delegation_and_retry(self) -> None:
        src = (
            "In principio, Magister Exploratori, per Synthesin, singulos libros textuum in summas redigat.\n"
            "NOTE: Supervisor delegates element-wise summarization of text files.\n\n"
            "Si res non succedat, Explorator iterum conetur, bis ad summum.\n"
            "NOTE: Retry up to twice on failure.\n\n"
            "Si bis non successerit, Explorator errorem Magistro nuntiet.\n"
            "NOTE: Escalate error to supervisor if both attempts fail.\n\n"
            "Probator, per Probationem, summas ab erroribus et duplicatis purgat.\n"
            "NOTE: Filter summaries from errors and duplicates (chain must still be summas, not errorem).\n\n"
            "Magister opus probat, Amen.\n"
            "NOTE: Supervisor approves the completed work.\n"
        )
        steps = self._assert_clean_lint("08_subjunctive_delegation_retry", src)
        self.assertTrue(steps[0].is_distributive)
        self.assertEqual(steps[0].mood, "subjunctive")
        self.assertTrue(steps[1].has_retry)
        self.assertTrue(steps[2].is_error_report)
        self.assertFalse(steps[3].is_error_report)
        self.assertEqual(steps[3].chained_input, "summas")
        self.assertEqual(steps[3].filter_predicates, ["erroribus", "duplicatis"])

    # ------------------------------------------------------------------
    # Program 9: Edge case — Neuter plural distributive (`singula verba`)
    # ------------------------------------------------------------------
    def test_09_neuter_plural_distributive(self) -> None:
        src = (
            "In principio, Explorator, per Synthesin, singula verba textuum in nomina relationis redigit.\n"
            "NOTE: Map each neuter plural word of texts into neuter plural names of a report.\n\n"
            "Probator, per Probationem, nomina relationis ab erroribus et duplicatis purgat, Amen.\n"
            "NOTE: Filter neuter plural report names from errors and duplicates.\n"
        )
        steps = self._assert_clean_lint("09_neuter_plural_distributive", src)
        self.assertTrue(steps[0].is_distributive)
        self.assertEqual(steps[0].accusative_object, "nomina")
        self.assertEqual(steps[0].genitive_qualifiers.get("verba"), "textuum")
        self.assertEqual(steps[0].genitive_qualifiers.get("nomina"), "relationis")
        self.assertEqual(steps[1].chained_input, "nomina")
        self.assertEqual(steps[1].filter_predicates, ["erroribus", "duplicatis"])

    # ------------------------------------------------------------------
    # Program 10: Edge case — Prepositional distributive (`per singulos`)
    # ------------------------------------------------------------------
    def test_10_per_singulos_distributive(self) -> None:
        src = (
            "In principio, Explorator, per singulos, libros textuum in summas redigit.\n"
            "NOTE: Map over text files one by one using prepositional 'per singulos'.\n\n"
            "Probator, per Probationem, summas ab duplicatis purgat, Amen.\n"
            "NOTE: Filter summaries from duplicates.\n"
        )
        steps = self._assert_clean_lint("10_per_singulos", src)
        self.assertTrue(steps[0].is_distributive)
        self.assertIsNone(steps[0].ablative_tool)  # `singulos` must not be mistaken for a tool
        self.assertEqual(steps[0].accusative_object, "summas")
        self.assertEqual(steps[0].genitive_qualifiers.get("libros"), "textuum")
        self.assertEqual(steps[1].filter_predicates, ["duplicatis"])

    # ------------------------------------------------------------------
    # Program 11: Edge case — Multiple coexisting schemas on same base noun
    # ------------------------------------------------------------------
    def test_11_coexisting_schemas_on_same_base_noun(self) -> None:
        src = (
            "In principio, Explorator, per Codicem, librum textuum legit.\n"
            "NOTE: Read a text-schema file (Codicem is coined).\n\n"
            "Probator, per Probationem, librum textuum ab erroribus purgat.\n"
            "NOTE: Filter errors from the text-schema file.\n\n"
            "Scriba, per Codicem, singulos libros textuum in librum relationis congregat, Amen.\n"
            "NOTE: Compile text-schema files into a separate report-schema file (Codicem is coined).\n"
        )
        steps = self._assert_clean_lint("11_coexisting_schemas", src)
        self.assertEqual(steps[0].genitive_qualifiers, {"librum": "textuum"})
        self.assertEqual(steps[2].genitive_qualifiers.get("libros"), "textuum")
        self.assertEqual(steps[2].genitive_qualifiers.get("librum"), "relationis")

        res = execute_workflow(
            src,
            handlers={
                ("Explorator", "legit"): lambda s, p, c: ["raw_line_1", "ERR"],
                ("Probator", "purgat"): lambda s, p, c: [x for x in p if x != "ERR"],
                ("Scriba", "congregat"): lambda s, p, c: "REPORT: " + ",".join(p),
            },
        )
        store = res["context"]["schema_store"]
        self.assertEqual(store["librum:textuum"], ["raw_line_1"])
        self.assertEqual(store["librum:relationis"], "REPORT: raw_line_1")

    # ------------------------------------------------------------------
    # Program 12: Negative edge cases — Lintor catches bad cases in new syntax
    # ------------------------------------------------------------------
    def test_12_negative_grammar_edge_cases(self) -> None:
        # 12a: Accusative after `ab` and after `et` inside `ab` phrase
        bad_ab_coord = (
            "Probator, per Probationem, summas ab erroribus et duplicata purgat.\n"
            "NOTE: Second coordinated predicate after ab is accusative instead of ablative.\n"
        )
        rep_a = lint_program(bad_ab_coord)
        self.assertFalse(rep_a["valid"])
        self.assertTrue(
            any("duplicata" in e and "ablative 'duplicatis'" in e for e in rep_a["errors"]),
            f"Expected ablative fix for 'duplicata', got: {rep_a['errors']}",
        )

        # 12b: Nominative instead of accusative on a schema-qualified object
        bad_qual_obj = (
            "Explorator, per Codicem, liber textuum legit.\n"
            "NOTE: Object 'liber' is nominative instead of accusative 'librum' (Codicem is coined).\n"
        )
        rep_b = lint_program(bad_qual_obj)
        self.assertFalse(rep_b["valid"])
        self.assertTrue(
            any("liber" in e and "accusative 'librum'" in e for e in rep_b["errors"]),
            f"Expected accusative fix for 'liber', got: {rep_b['errors']}",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
