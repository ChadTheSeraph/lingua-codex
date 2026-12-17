"""Preservation harness for Lingua Codex core grammar, toolchain behavior, and guard infrastructure.

Locks down existing established behavior without altering any grammar rule, lexicon entry,
or protected core file.
"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lingua_codex import (
    AntigravityToolBackend,
    LocalToolBackend,
    ParseStep,
    execute_workflow,
    inflect,
    inflect_noun,
    inflect_verb,
    lint_program,
    lint_workflow,
    parse_workflow,
    round_trip_test,
)
import lingua_codex_guard as guard


class TestPreservationHarness(unittest.TestCase):
    """Preservation checks across specs, workflows, chaining, moods, Flector, Lintor, Interpres, and Guard."""

    def test_01_protected_spec_and_invariant_documents_intact(self) -> None:
        required_files = [
            ROOT_DIR / "AGENTS.md",
            ROOT_DIR / ".agents" / "rules" / "lingua-codex-style.md",
            ROOT_DIR / "docs" / "specs" / "LCX-SPEC-001-core-grammar.md",
            ROOT_DIR / "lingua-codex" / "HANDOFF.md",
        ]
        for path in required_files:
            self.assertTrue(path.is_file(), f"Missing protected spec/doc: {path}")

        agents_text = (ROOT_DIR / "AGENTS.md").read_text(encoding="utf-8")
        for keyword in ("Classical Latin", "Nominative", "Accusative", "Dative", "Ablative", "Genitive", "Imperative", "Subjunctive", "Indicative", "NOTE", "hard C"):
            self.assertIn(keyword, agents_text)

    def test_02_all_non_excluded_workflows_pass_lint_and_note_pairing(self) -> None:
        audit = guard.audit_workspace_workflows(ROOT_DIR)
        self.assertTrue(
            audit["all_passed"],
            f"Workspace workflow audit failed: {[r for r in audit['valid_results'] if not r['valid']]}",
        )
        self.assertGreaterEqual(audit["valid_passed"], 19)
        self.assertEqual(audit["valid_failed"], 0)
        self.assertEqual(audit["negative_verified"], 3)
        self.assertIn("addons/cantus/cantus_operis.lcx", audit["excluded_skipped"])

        for rel in (
            "cursus-operis.lcx",
            "examples/cursus-pocock.lcx",
            "examples/recensio-codicis.lcx",
            "examples/summa-librorum.lcx",
            "examples/summa-librorum-v2.lcx",
        ):
            src = (ROOT_DIR / rel).read_text(encoding="utf-8")
            steps = parse_workflow(src)
            self.assertGreater(len(steps), 0)
            for st in steps:
                self.assertTrue(bool(st.note and st.note.strip()), f"{rel} missing NOTE on line {st.line_number}")

    def test_03_variable_free_accusative_chaining_and_free_word_order(self) -> None:
        canonical = (
            "In principio, Explorator, per Interrete, fontes colligit.\n"
            "NOTE: Researcher gathers sources via web search.\n\n"
            "Explorator, per Synthesin, fontes in summam redigit.\n"
            "NOTE: Researcher condenses sources into a summary.\n\n"
            "Explorator summam Magistro tradit, Amen.\n"
            "NOTE: Researcher hands summary to supervisor.\n"
        )
        scrambled = (
            "In principio, fontes per Interrete Explorator colligit.\n"
            "NOTE: Scrambled word order: researcher gathers sources via web search.\n\n"
            "Per Synthesin, fontes in summam Explorator redigit.\n"
            "NOTE: Scrambled word order: researcher condenses sources into a summary.\n\n"
            "Magistro summam Explorator tradit, Amen.\n"
            "NOTE: Scrambled word order: researcher hands summary to supervisor.\n"
        )
        s1 = parse_workflow(canonical)
        s2 = parse_workflow(scrambled)
        self.assertEqual(len(s1), len(s2))
        for a, b in zip(s1, s2):
            self.assertEqual(a.nominative_agent, b.nominative_agent)
            self.assertEqual(a.accusative_object, b.accusative_object)
            self.assertEqual(a.dative_recipient, b.dative_recipient)
            self.assertEqual(a.ablative_tool, b.ablative_tool)
            self.assertEqual(a.chained_input, b.chained_input)
            self.assertEqual(a.mood, b.mood)

    def test_04_mood_roles_retry_bounds_and_failure_escalation_execution(self) -> None:
        wf = (
            "In principio, Magister Exploratori, per Interrete, fontes mittat.\n"
            "NOTE: Supervisor delegates source gathering.\n\n"
            "Si res non succedat, tunc Explorator iterum conetur, ter ad summum.\n"
            "NOTE: Retry up to three times (ter ad summum).\n\n"
            "Si ter non successerit, Explorator errorem Magistro nuntiet.\n"
            "NOTE: Report error to supervisor after three failures.\n\n"
            "Magister opus probat, Amen.\n"
            "NOTE: Supervisor approves the work.\n"
        )
        steps = parse_workflow(wf)
        self.assertEqual(steps[0].mood, "subjunctive")
        self.assertEqual(steps[3].mood, "indicative")
        self.assertTrue(steps[1].has_retry)
        self.assertTrue(steps[2].is_error_report)

        attempts = {"count": 0}

        def flaky_gather(step: ParseStep, payload: object, ctx: dict) -> str:
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise IOError("transient network error")
            return "fontes_ok"

        res_ok = execute_workflow(wf, handlers={("Magister", "mittat"): flaky_gather})
        self.assertEqual(attempts["count"], 3)
        self.assertEqual(res_ok["final_payload"], "fontes_ok")
        self.assertEqual(len(res_ok["audit_log"]), 1)

        def always_fail(step: ParseStep, payload: object, ctx: dict) -> str:
            raise IOError("permanent failure")

        errors_list: list = []
        with self.assertRaises(RuntimeError) as cm:
            execute_workflow(wf, handlers={("Magister", "mittat"): always_fail}, context={"errors": errors_list})
        self.assertIn("failed after 3 attempt(s)", str(cm.exception))
        self.assertEqual(len(errors_list), 1)
        self.assertEqual(errors_list[0]["attempts"], 3)
        self.assertEqual(errors_list[0]["recipient"], "Magister")

    def test_05_extended_constructs_and_backends(self) -> None:
        src = (
            "In principio, Explorator, per Synthesin, singulos libros textuum in summas redigit.\n"
            "NOTE: Map element-wise over text files into summaries.\n\n"
            "Probator, per Probationem, summas ab erroribus et duplicatis purgat.\n"
            "NOTE: Filter summaries by removing errors and duplicates.\n\n"
            "Scriba, per Codicem, summas in librum relationis congregat.\n"
            "NOTE: Compile summaries into a report file (Codicem is coined).\n\n"
            "Magister opus probat, Amen.\n"
            "NOTE: Supervisor approves the output.\n"
        )
        docs = [
            {"filename": "a.txt", "raw_text": "Classical Latin grammar cases encode agent roles reliably across workflows."},
            {"filename": "b.txt", "raw_text": "Classical Latin grammar cases encode agent roles reliably across workflows."},
            {"filename": "bad.txt", "raw_text": "ERROR_CORRUPTED"},
        ]
        local_res = execute_workflow(src, initial_payload=docs, backend=LocalToolBackend())
        self.assertTrue(local_res["context"].get("approved"))
        self.assertIn("librum:relationis", local_res["context"]["schema_store"])
        self.assertIn("a.txt", str(local_res["final_payload"]))

        ag_res = execute_workflow(src, initial_payload=docs, backend=AntigravityToolBackend())
        calls = ag_res["context"].get("antigravity_tool_calls", [])
        self.assertEqual(len(calls), 4)
        self.assertTrue(calls[0]["distributive_map"])
        self.assertEqual(calls[1]["filter_predicates"], ["erroribus", "duplicatis"])
        self.assertEqual(calls[2]["genitive_qualifiers"], {"librum": "relationis"})

    def test_06_flector_snapshot_all_declensions_conjugations_and_irregulars(self) -> None:
        noun_cases = [
            ("summa", "accusative", "singular", "summam"),
            ("Magister", "dative", "singular", "Magistro"),
            ("Explorator", "dative", "singular", "Exploratori"),
            ("cursus", "genitive", "singular", "cursus"),
            ("res", "accusative", "singular", "rem"),
        ]
        for lemma, case, num, expected in noun_cases:
            res = inflect_noun(lemma, case=case, number=num)
            self.assertEqual(res["form"], expected)

        verb_cases = [
            ("probare", "indicative", "singular", 3, "probat"),
            ("habere", "indicative", "singular", 3, "habet"),
            ("scribere", "imperative", "singular", 2, "scribe"),
            ("capere", "indicative", "singular", 3, "capit"),
            ("audire", "indicative", "singular", 3, "audit"),
            ("esse", "subjunctive", "singular", 3, "sit"),
            ("ire", "indicative", "singular", 3, "it"),
            ("redire", "indicative", "singular", 3, "redit"),
            ("ferre", "indicative", "singular", 3, "fert"),
            ("velle", "indicative", "singular", 3, "vult"),
            ("fieri", "subjunctive", "singular", 3, "fiat"),
            ("dare", "indicative", "singular", 3, "dat"),
            ("facere", "imperative", "singular", 2, "fac"),
            ("dicere", "imperative", "singular", 2, "dic"),
        ]
        for lemma, mood, num, person, expected in verb_cases:
            res = inflect_verb(lemma, mood=mood, number=num, person=person)
            self.assertEqual(res["form"], expected)

        self.assertEqual(inflect("liber", case="accusative", number="plural")["form"], "libros")

    def test_07_negative_lintor_fixtures_preserved(self) -> None:
        broken_dir = ROOT_DIR / "examples" / "07_broken_lintor"
        fixtures = sorted(broken_dir.glob("*.lcx"))
        self.assertEqual(len(fixtures), 3)
        for lcx_path in fixtures:
            res = lint_program(lcx_path.read_text(encoding="utf-8"))
            self.assertFalse(res["valid"], f"Expected negative fixture to fail: {lcx_path}")
            self.assertGreater(len(res["errors"]), 0)

    def test_08_interpres_roundtrip_all_primary_workflows(self) -> None:
        targets = [
            "cursus-operis.lcx",
            "examples/01_variables/variables.lcx",
            "examples/02_conditionals/conditionals.lcx",
            "examples/03_loops/loops.lcx",
            "examples/04_functions/functions.lcx",
            "examples/05_subagents/subagents.lcx",
            "examples/06_file_io/file_io.lcx",
            "examples/summa-librorum.lcx",
            "examples/cursus-pocock.lcx",
            "examples/recensio-codicis.lcx",
        ]
        for rel in targets:
            rt = round_trip_test((ROOT_DIR / rel).read_text(encoding="utf-8"))
            self.assertTrue(rt["equivalent"], f"Round-trip failed on {rel}: {rt}")

    def test_09_guard_classification_checkpoint_drift_and_drafting(self) -> None:
        cls = guard.classify_repository(ROOT_DIR)
        by_tier = cls["by_tier"]
        self.assertIn("AGENTS.md", by_tier[guard.PROTECTED_LANGUAGE_CORE])
        self.assertIn("lingua_codex/lexicon.py", by_tier[guard.PROTECTED_LANGUAGE_CORE])
        self.assertIn("examples/recensio-codicis.lcx", by_tier[guard.PROTECTED_LANGUAGE_CORE])
        self.assertIn("lcx.py", by_tier[guard.LANGUAGE_ADJACENT])
        self.assertIn("lingua_codex_guard.py", by_tier[guard.APPLICATION])
        self.assertIn("tests/test_preservation_harness.py", by_tier[guard.TEST])
        self.assertIn("addons/cantus/cantus_operis.lcx", by_tier[guard.EXCLUDED_MEDIA])
        self.assertIn("addons/cantus/cantus_studio.html", by_tier[guard.EXCLUDED_MEDIA])
        for unk in cls["files"]:
            if unk["tier"] == guard.UNKNOWN:
                self.assertTrue(unk["treat_as_protected"])

        # Test checkpoint creation + drift detection in an isolated temp dir
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "AGENTS.md").write_text("# Core\n", encoding="utf-8")
            (tmp_root / "lcx.py").write_text("# CLI\n", encoding="utf-8")
            cp_path = tmp_root / "cp.json"
            cp = guard.create_checkpoint(tmp_root)
            cp_path.write_text(json.dumps(cp), encoding="utf-8")

            ok_res = guard.verify_checkpoint(tmp_root, cp_path)
            self.assertTrue(ok_res["ok"])
            self.assertEqual(ok_res["checked_count"], 2)

            # Induce drift
            (tmp_root / "AGENTS.md").write_text("# Modified\n", encoding="utf-8")
            drift_res = guard.verify_checkpoint(tmp_root, cp_path)
            self.assertFalse(drift_res["ok"])
            self.assertEqual(len(drift_res["drifted"]), 1)
            self.assertEqual(drift_res["drifted"][0]["path"], "AGENTS.md")

            # Induce missing
            (tmp_root / "lcx.py").unlink()
            miss_res = guard.verify_checkpoint(tmp_root, cp_path)
            self.assertFalse(miss_res["ok"])
            self.assertEqual(miss_res["missing"], ["lcx.py"])

        # Test Lintor-gated drafting & honest gap reporting
        for tmpl_name in ("research-handoff", "code-review", "doc-summarize-filter", "delegated-build"):
            draft = guard.draft_workflow(
                tmpl_name,
                requested_capabilities=["agent_workflow_authoring", "async_parallelism"],
            )
            self.assertTrue(draft["lint_valid"])
            self.assertTrue(lint_workflow(draft["source"])["valid"])
            self.assertTrue(lint_program(draft["source"])["valid"])
            self.assertEqual(len(draft["supported_capabilities"]), 1)
            self.assertEqual(draft["unsupported_gaps"][0]["capability"], "async_parallelism")


if __name__ == "__main__":
    unittest.main()
