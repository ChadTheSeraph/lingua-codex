"""Automated test suite for the Self-Contained Geometria Sacra Case-Ending Binding Runtime.

Verifies:
1. Build Gate: Fails the build whenever any example file contains a Python keyword (`keyword.kwlist`,
   `eval`, `exec`, `self`, `__import__`, etc.).
2. Three End-to-End Pure Lingua Codex Example Programs (`examples/flos-vitae-aureus.lcx`,
   `examples/cubus-metatronis-sacer.lcx`, `examples/mandala-torus-cosmicus.lcx`, plus
   `examples/geometria-sacra.lcx`) run end-to-end using only Lingua Codex source.
3. Every sacred geometry operation (shape, colour, size, layer, blend mode, and transform) is
   bound through morphological case-ending chains (Nominative agent, Accusative shape,
   Ablative tool/method/attribute, Dative target layer) with free word order and automatic
   accusative shape chaining.
4. Bilingual error messages are emitted in Classical Latin with an English `[Gloss: ...]`.
5. All 8 sacred geometry archetypes (`SACRED_SHAPES`) and hidden layer (`lumine occulto`) render
   accurately to vector SVG.
6. Bidirectional `generate_lcx_from_layers` emits 100% pure Latin case-ending binding statements
   with zero Python keywords, zero hex literals, and zero Arabic digits.
7. CLI subprocess execution of `geometria_sacra.py` across all three example programs.
8. Structural verification of `geometria_sacra.html` pure case-ending binding studio.
"""

from __future__ import annotations

import json
import keyword
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
GEOMETRIA_DIR = ROOT_DIR / "addons" / "geometria"
if str(GEOMETRIA_DIR) not in sys.path:
    sys.path.insert(0, str(GEOMETRIA_DIR))

from lingua_codex import lint_program, lint_workflow
from geometria_sacra import (
    BLEND_MODES,
    EXAMPLE_PROGRAMS,
    PHI,
    SACRED_SHAPES,
    LayerConfig,
    LinguaCodexError,
    build_layers_from_bindings,
    build_layers_from_variables,
    check_no_python_keywords,
    extract_lcx_variables,
    generate_lcx_from_layers,
    parse_case_binding_chain,
    render_scene_svg,
    render_shape_svg_elements,
    run_geometria_workflow,
    validate_all_example_files,
    validate_geometria_program,
)

FORBIDDEN_PYTHON_KEYWORDS: frozenset[str] = frozenset(
    set(keyword.kwlist) | {"eval", "exec", "self", "__import__"}
)


def _extract_all_word_tokens(text: str) -> list[str]:
    """Extract every word token from an entire file (including both Latin lines and NOTE lines)."""
    return re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text)


class TestGeometriaSacra(unittest.TestCase):
    """End-to-end verification of the pure case-ending binding Sacred Geometry runtime & Studio."""

    def setUp(self) -> None:
        self.master_lcx_path = ROOT_DIR / "examples" / "geometria-sacra.lcx"
        self.example_paths = [ROOT_DIR / rel for rel in EXAMPLE_PROGRAMS]
        self.html_path = GEOMETRIA_DIR / "geometria_sacra.html"
        self.cli_path = GEOMETRIA_DIR / "geometria_sacra.py"

    def test_01_fail_build_if_any_example_contains_python_keyword(self) -> None:
        """Fail the build whenever any sacred geometry example file contains a Python keyword."""
        self.assertEqual(len(self.example_paths), 3, "Expected exactly 3 canonical example programs")

        all_sacred_examples = list(self.example_paths) + [self.master_lcx_path]
        for path in all_sacred_examples:
            self.assertTrue(path.is_file(), f"Missing example file: {path}")
            src = path.read_text(encoding="utf-8")

            # Strict whole-file scan (both Latin lines and NOTE lines) against Python keyword.kwlist
            tokens = _extract_all_word_tokens(src)
            lower_keywords = {kw.lower() for kw in FORBIDDEN_PYTHON_KEYWORDS}
            leaked = [
                tok
                for tok in tokens
                if tok in FORBIDDEN_PYTHON_KEYWORDS or tok.lower() in lower_keywords
            ]
            self.assertEqual(
                leaked,
                [],
                f"Build failed: Example file {path.name} contains forbidden Python keyword(s): {leaked}",
            )

            # Runtime keyword checker must also report zero errors
            kw_errors = check_no_python_keywords(src, strict_notes=True)
            self.assertEqual(kw_errors, [], f"check_no_python_keywords failed on {path.name}: {kw_errors}")

        # Full examples/ directory guard
        audit = validate_all_example_files(ROOT_DIR / "examples")
        self.assertTrue(audit["valid"], f"validate_all_example_files failed: {audit}")
        self.assertEqual(audit.get("violations", audit.get("errors", [])), [])

        # Injecting any Python keyword must fail validation and raise LinguaCodexError
        for bad_kw in ("import", "def", "eval", "return", "lambda", "True", "False", "None", "while", "class"):
            polluted = (
                f"Principio, Faber strato primo {bad_kw} florem per Circinum delineat.\n"
                "NOTE: Builder draws a Flower onto layer one via compass.\n"
                "Magister opus probat, Amen.\n"
                "NOTE: Supervisor approves the completed work.\n"
            )
            kw_errs = check_no_python_keywords(polluted, strict_notes=True)
            self.assertGreater(len(kw_errs), 0, f"Expected keyword error for '{bad_kw}'")
            self.assertIn("[Gloss:", kw_errs[0])

            val_res = validate_geometria_program(polluted, strict_notes=True)
            self.assertFalse(val_res["valid"], f"Expected validate_geometria_program to reject '{bad_kw}'")

            with self.assertRaises(LinguaCodexError):
                run_geometria_workflow(source_text=polluted)

    def test_02_three_example_programs_run_end_to_end_pure_lingua_codex(self) -> None:
        """Verify all three example programs (+ master file) run end-to-end using only Lingua Codex source."""
        all_programs = list(self.example_paths) + [self.master_lcx_path]
        for path in all_programs:
            src = path.read_text(encoding="utf-8")

            # Verify no quoted string literals, hex literals, or Arabic numbers in Latin statements
            for raw_line in src.splitlines():
                stripped = raw_line.strip()
                if not stripped or stripped.startswith(("NOTE:", "#")):
                    continue
                self.assertNotIn('"', stripped, f"String literal found in {path.name}: {stripped}")
                self.assertNotIn("'", stripped, f"String literal found in {path.name}: {stripped}")
                self.assertNotIn("#", stripped, f"Hex literal found in {path.name}: {stripped}")
                self.assertIsNone(
                    re.search(r"\d", stripped),
                    f"Arabic digit found in Latin statement in {path.name}: {stripped}",
                )

            val_res = validate_geometria_program(src, strict_notes=True)
            self.assertTrue(val_res["valid"], f"{path.name} failed validation: {val_res['errors']}")
            self.assertEqual(val_res["errors"], [])

            wf_res = lint_workflow(src)
            self.assertTrue(wf_res["valid"], f"{path.name} failed lint_workflow: {wf_res['errors']}")

            prog_res = lint_program(src, strict_lexicon=True)
            self.assertTrue(prog_res["valid"], f"{path.name} failed lint_program: {prog_res['errors']}")

            run_res = run_geometria_workflow(workflow_path=path)
            self.assertTrue(run_res["valid"])
            self.assertGreaterEqual(len(run_res["layers"]), 3, f"Expected >= 3 layers in {path.name}")
            svg = run_res["svg"]
            self.assertTrue(svg.lstrip().startswith("<svg"))
            self.assertIn('<g id="stratum-1"', svg)
            self.assertIn('<g id="stratum-2"', svg)
            self.assertIn('<g id="stratum-3"', svg)

    def test_03_case_ending_binding_chains_and_free_word_order(self) -> None:
        """Verify Nominative, Accusative, Ablative, and Dative bind purely by case endings with free word order."""
        order_a = (
            "Principio, Faber strato primo florem magnum per Circinum delineat.\n"
            "NOTE: At the start, builder draws a large Flower of Life onto layer one via compass.\n"
            "Pictor strato primo colore caeruleo per Fulgorem pingit.\n"
            "NOTE: Painter colors the chained Flower onto layer one using celestial cyan via additive glow.\n"
            "Faber strato primo ordine quarto per Sectionem ornat.\n"
            "NOTE: Builder refines the chained Flower onto layer one at fourth order via golden section.\n"
            "Faber strato primo angulo secundo per Rotationem vertit.\n"
            "NOTE: Builder rotates the chained Flower onto layer one by thirty degrees via rotation.\n"
            "Magister opus probat, Amen.\n"
            "NOTE: Supervisor approves the completed work.\n"
        )
        order_b = (
            "Principio, florem magnum strato primo per Circinum Faber delineat.\n"
            "NOTE: At the start, builder draws a large Flower of Life onto layer one via compass.\n"
            "Colore caeruleo per Fulgorem strato primo Pictor pingit.\n"
            "NOTE: Painter colors the chained Flower onto layer one using celestial cyan via additive glow.\n"
            "Per Sectionem ordine quarto strato primo ornat Faber.\n"
            "NOTE: Builder refines the chained Flower onto layer one at fourth order via golden section.\n"
            "Strato primo per Rotationem angulo secundo Faber vertit.\n"
            "NOTE: Builder rotates the chained Flower onto layer one by thirty degrees via rotation.\n"
            "Magister opus probat, Amen.\n"
            "NOTE: Supervisor approves the completed work.\n"
        )
        order_c = (
            "Principio, per Circinum strato primo delineat Faber florem magnum.\n"
            "NOTE: At the start, builder draws a large Flower of Life onto layer one via compass.\n"
            "Strato primo pingit Pictor per Fulgorem colore caeruleo.\n"
            "NOTE: Painter colors the chained Flower onto layer one using celestial cyan via additive glow.\n"
            "Ordine quarto per Sectionem Faber strato primo ornat.\n"
            "NOTE: Builder refines the chained Flower onto layer one at fourth order via golden section.\n"
            "Angulo secundo strato primo vertit per Rotationem Faber.\n"
            "NOTE: Builder rotates the chained Flower onto layer one by thirty degrees via rotation.\n"
            "Magister opus probat, Amen.\n"
            "NOTE: Supervisor approves the completed work.\n"
        )

        res_a = run_geometria_workflow(source_text=order_a)
        res_b = run_geometria_workflow(source_text=order_b)
        res_c = run_geometria_workflow(source_text=order_c)

        self.assertEqual(res_a["layers"], res_b["layers"])
        self.assertEqual(res_b["layers"], res_c["layers"])
        self.assertEqual(res_a["svg"], res_b["svg"])
        self.assertEqual(res_b["svg"], res_c["svg"])

        layer1 = res_a["layers"][0]
        self.assertEqual(layer1["shape"], "FlosVitae")
        self.assertEqual(layer1["color"].lower(), "#38bdf8")
        self.assertEqual(float(layer1["size"]), 255.0)
        self.assertEqual(int(layer1["order"]), 4)
        self.assertEqual(float(layer1["rotation"]), 30.0)
        self.assertEqual(layer1["blend_mode"], "Additivus")

        # Verify automatic accusative chaining in parsed steps
        bindings = parse_case_binding_chain(order_a)
        self.assertIn(bindings[0].accusative_shape, ("florem", "FlosVitae"))
        self.assertIn(bindings[1].chained_shape, ("florem", "FlosVitae"))
        self.assertIn(bindings[2].chained_shape, ("florem", "FlosVitae"))
        self.assertIn(bindings[3].chained_shape, ("florem", "FlosVitae"))

    def test_04_bilingual_latin_error_messages_with_english_gloss(self) -> None:
        """Verify all validation errors are emitted in Latin with an English [Gloss: ...]."""
        # 1. Foreign Python keyword
        bad_kw_src = (
            "Principio, Faber strato primo import florem per Circinum delineat.\n"
            "NOTE: Forbidden Python keyword test.\n"
        )
        res_kw = validate_geometria_program(bad_kw_src)
        self.assertFalse(res_kw["valid"])
        self.assertTrue(any("Error" in e and "[Gloss:" in e for e in res_kw["errors"]))

        # 2. Raw expression / hex literal / Arabic number escape hatch
        bad_expr_src = (
            'Principio, Faber strato primo florem "#d4af37" 220 per Circinum delineat.\n'
            "NOTE: Forbidden raw literal test.\n"
        )
        res_expr = validate_geometria_program(bad_expr_src)
        self.assertFalse(res_expr["valid"])
        self.assertTrue(any("Error" in e and "[Gloss:" in e for e in res_expr["errors"]))

        # 3. Wrong case on shape (nominative 'flos' instead of accusative 'florem')
        bad_shape_case = (
            "Principio, Faber strato primo flos per Circinum delineat.\n"
            "NOTE: Wrong case on shape test.\n"
        )
        res_shape = validate_geometria_program(bad_shape_case)
        self.assertFalse(res_shape["valid"])
        self.assertTrue(
            any("Error Casus" in e and "florem" in e and "[Gloss:" in e for e in res_shape["errors"]),
            f"Expected Error Casus with 'florem' suggestion, got: {res_shape['errors']}",
        )

        # 4. Wrong case on target layer (accusative 'stratum' instead of dative 'strato')
        bad_layer_case = (
            "Principio, Faber stratum primum florem per Circinum delineat.\n"
            "NOTE: Wrong case on target layer test.\n"
        )
        res_layer = validate_geometria_program(bad_layer_case)
        self.assertFalse(res_layer["valid"])
        self.assertTrue(
            any("Error Casus" in e and "strato" in e and "[Gloss:" in e for e in res_layer["errors"]),
            f"Expected Error Casus with 'strato' suggestion, got: {res_layer['errors']}",
        )

        # 5. Wrong verb mood on conditional ('Si' with indicative 'deficit' / 'nuntiat')
        bad_mood = (
            "Principio, Faber strato primo florem per Circinum delineat.\n"
            "NOTE: Draw Flower of Life onto layer one.\n"
            "Si machina deficit, Faber errorem Magistro nuntiat.\n"
            "NOTE: Wrong indicative mood inside conditional guard.\n"
        )
        res_mood = validate_geometria_program(bad_mood)
        self.assertFalse(res_mood["valid"])
        self.assertTrue(
            any("Error Modi" in e and "[Gloss:" in e for e in res_mood["errors"]),
            f"Expected Error Modi with English gloss, got: {res_mood['errors']}",
        )

        # 6. Missing NOTE line (Human Audit Rule)
        missing_note = "Principio, Faber strato primo florem per Circinum delineat.\n"
        res_note = validate_geometria_program(missing_note)
        self.assertFalse(res_note["valid"])
        self.assertTrue(
            any("Error Regulae Auditus" in e and "[Gloss:" in e for e in res_note["errors"]),
            f"Expected Error Regulae Auditus with English gloss, got: {res_note['errors']}",
        )

    def test_05_render_all_eight_sacred_geometry_shapes_and_hidden_layer(self) -> None:
        """Verify all 8 SACRED_SHAPES render valid SVG and 'lumine occulto' hides a layer."""
        expected_shapes = (
            "FlosVitae",
            "SemenVitae",
            "CubusMetatronis",
            "SriYantra",
            "StellaOctangula",
            "ArborVitae",
            "TorusSacer",
            "VesicaPiscis",
        )
        self.assertEqual(tuple(SACRED_SHAPES), expected_shapes)
        self.assertAlmostEqual(PHI, 1.6180339887, places=5)
        self.assertIn("Additivus", BLEND_MODES)

        for idx, shape_name in enumerate(SACRED_SHAPES, start=1):
            layer = LayerConfig(
                index=idx,
                name=f"Stratum {idx}",
                shape=shape_name,
                color="#d4af37",
                size=180.0 + idx * 10.0,
                stroke_width=2.0,
                order=3,
                rotation=idx * 15.0,
                opacity=0.9,
                blend_mode="Additivus",
                visible=True,
            )
            markup = render_shape_svg_elements(layer)
            self.assertTrue(markup.strip())
            self.assertIn(f'data-shape="{shape_name}"', markup)

        # Hidden layer via pure Latin case-ending binding ('lumine occulto')
        hidden_lcx = (
            "Principio, Faber strato primo florem aureum per Circinum delineat.\n"
            "NOTE: Builder draws golden Flower of Life onto layer one via compass.\n"
            "Faber strato secundo cubum caeruleum per Regulam delineat.\n"
            "NOTE: Builder draws cyan Metatron Cube onto layer two via straightedge.\n"
            "Pictor strato secundo lumine occulto per Pennicillum pingit.\n"
            "NOTE: Painter hides layer two using occult light opacity via brush.\n"
            "Magister opus probat, Amen.\n"
            "NOTE: Supervisor approves the completed work.\n"
        )
        res_hidden = run_geometria_workflow(source_text=hidden_lcx)
        self.assertTrue(res_hidden["layers"][0]["visible"])
        self.assertFalse(res_hidden["layers"][1]["visible"])
        self.assertIn('<g id="stratum-1"', res_hidden["svg"])
        self.assertNotIn('<g id="stratum-2"', res_hidden["svg"])

    def test_06_bidirectional_generate_lcx_from_layers_is_pure_case_binding(self) -> None:
        """Verify generate_lcx_from_layers produces pure case-ending Latin without Python keywords."""
        layers = [
            LayerConfig(
                index=1,
                name="Stratum I",
                shape="CubusMetatronis",
                color="#38bdf8",
                size=255.0,
                stroke_width=2.0,
                order=4,
                rotation=30.0,
                opacity=0.9,
                blend_mode="Additivus",
                visible=True,
            ),
            LayerConfig(
                index=2,
                name="Stratum II",
                shape="SriYantra",
                color="#f43f5e",
                size=205.0,
                stroke_width=3.2,
                order=3,
                rotation=45.0,
                opacity=1.0,
                blend_mode="Tegumentum",
                visible=True,
            ),
            LayerConfig(
                index=3,
                name="Stratum III",
                shape="VesicaPiscis",
                color="#a855f7",
                size=145.0,
                stroke_width=1.4,
                order=2,
                rotation=90.0,
                opacity=0.72,
                blend_mode="Multiplicatus",
                visible=True,
            ),
        ]
        generated_lcx = generate_lcx_from_layers(layers)

        # Must contain zero Python keywords across the entire generated text
        self.assertEqual(check_no_python_keywords(generated_lcx, strict_notes=True), [])
        tokens = _extract_all_word_tokens(generated_lcx)
        lower_kw = {k.lower() for k in FORBIDDEN_PYTHON_KEYWORDS}
        self.assertEqual([t for t in tokens if t in FORBIDDEN_PYTHON_KEYWORDS or t.lower() in lower_kw], [])

        val_res = validate_geometria_program(generated_lcx, strict_notes=True)
        self.assertTrue(val_res["valid"], f"Generated .lcx failed validation: {val_res['errors']}")

        rt_res = run_geometria_workflow(source_text=generated_lcx)
        self.assertEqual(len(rt_res["layers"]), 3)
        self.assertEqual(rt_res["layers"][0]["shape"], "CubusMetatronis")
        self.assertEqual(rt_res["layers"][0]["color"].lower(), "#38bdf8")
        self.assertEqual(rt_res["layers"][1]["shape"], "SriYantra")
        self.assertEqual(rt_res["layers"][1]["color"].lower(), "#f43f5e")
        self.assertEqual(rt_res["layers"][2]["shape"], "VesicaPiscis")
        self.assertEqual(rt_res["layers"][2]["color"].lower(), "#a855f7")

    def test_07_cli_subprocess_execution_on_all_three_examples(self) -> None:
        """Verify geometria_sacra.py CLI executes all 3 example programs end-to-end."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            for idx, ex_path in enumerate(self.example_paths, start=1):
                out_svg = Path(tmp_dir) / f"example_{idx}.svg"
                cmd = [
                    sys.executable,
                    str(self.cli_path),
                    "--workflow",
                    str(ex_path),
                    "--output",
                    str(out_svg),
                    "--json",
                ]
                proc = subprocess.run(
                    cmd,
                    cwd=str(ROOT_DIR),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"CLI failed on {ex_path.name}: stderr={proc.stderr} stdout={proc.stdout}",
                )
                payload = json.loads(proc.stdout)
                self.assertTrue(payload["valid"])
                self.assertGreaterEqual(len(payload["layers"]), 3)
                self.assertTrue(out_svg.is_file())
                self.assertTrue(out_svg.read_text(encoding="utf-8").lstrip().startswith("<svg"))

    def test_08_geometria_sacra_html_studio_pure_case_bindings(self) -> None:
        """Verify geometria_sacra.html contains all 8 shapes, case-ending bindings, and Latin gloss errors."""
        self.assertTrue(self.html_path.is_file())
        html = self.html_path.read_text(encoding="utf-8")

        for shape in SACRED_SHAPES:
            self.assertIn(shape, html, f"Missing sacred shape {shape} in geometria_sacra.html")

        for term in (
            "strato",
            "primo",
            "secundo",
            "per Circinum",
            "colore aureo",
            "florem",
            "cubum",
            "mandalam",
            "Error Barbarismi",
            "Error Casus",
            "[Gloss:",
        ):
            self.assertIn(term, html, f"Missing case-binding / bilingual error term '{term}' in geometria_sacra.html")


if __name__ == "__main__":
    unittest.main()
