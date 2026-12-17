#!/usr/bin/env python3
"""Geometria Sacra — Pure Lingua Codex Case-Ending Binding Sacred Geometry Runtime.

Self-contained Classical Latin sacred geometry engine where every layer,
shape, pigment color, radius scale, recursion order, rotation angle, stroke
thickness, opacity, and blend mode is expressed strictly through Latin case
endings and verb moods:
- Nominative (`casus nominativus`): Acting agent (`Magister`, `Faber`, `Pictor`,
  `Explorator`, `Probator`, `Scriba`, `Servus`).
- Accusative (`casus accusativus`): Sacred geometry shape (`florem`, `semen`,
  `cubum`, `mandalam`, `stellam`, `arborem`, `torum`, `vesicam`), automatically
  chained forward to subsequent statements when omitted.
- Dative (`casus dativus`): Target composite layer (`strato primo` .. `strato sexto`,
  `fundamento`, `craticulae`) or recipient agent (`Fabro`, `Pictori`, `Probatori`,
  `Scribae`, `Magistro`).
- Ablative (`casus ablativus`): Instrument/tool (`per Circinum`, `per Regulam`,
  `per Pennicillum`, `per Sectionem`, `per Rotationem`, `per Scalam`,
  `per Fulgorem`, `per Umbram`, `per Tegumentum`, `per Differentiam`) and
  morphological modifiers (`colore <abl>`, `magnitudine <abl>`, `ordine <abl>`,
  `angulo <abl>`, `linea <abl>`, `lumine <abl>`).
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field
import json
import keyword
import math
from pathlib import Path
import re
import sys
from typing import Any, Optional

# Add-on lives in addons/geometria/; the repo root holds lingua_codex/ and examples/.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lingua_codex import (
    AGENTS,
    NOUNS,
    PARTICLES,
    TOOLS,
    VERBS,
    ParseStep,
    classify_token,
    execute_workflow,
    lint_program,
    lint_workflow,
    resolve_token_identity,
    suggest_fix_for_token,
)

SACRED_SHAPES: tuple[str, ...] = (
    "FlosVitae",
    "SemenVitae",
    "CubusMetatronis",
    "SriYantra",
    "StellaOctangula",
    "ArborVitae",
    "TorusSacer",
    "VesicaPiscis",
)

BLEND_MODES: dict[str, str] = {
    "Normalis": "normal",
    "Additivus": "screen",
    "Multiplicatus": "multiply",
    "Tegumentum": "screen",
    "Superpositus": "overlay",
    "Differentia": "difference",
}

PHI: float = (1.0 + math.sqrt(5.0)) / 2.0

EXAMPLE_PROGRAMS: tuple[str, ...] = (
    "examples/flos-vitae-aureus.lcx",
    "examples/cubus-metatronis-sacer.lcx",
    "examples/mandala-torus-cosmicus.lcx",
)

_ROMAN_NUMERALS: tuple[str, ...] = (
    "I",
    "II",
    "III",
    "IV",
    "V",
    "VI",
    "VII",
    "VIII",
    "IX",
    "X",
    "XI",
    "XII",
)

_DEFAULT_PALETTE: tuple[str, ...] = (
    "#d4af37",  # Primary Hermetic Gold (aureo)
    "#38bdf8",  # Celestial Cyan (caeruleo)
    "#a855f7",  # Aether Violet (purpureo)
    "#10b981",  # Hermetic Emerald (smaragdino)
    "#f43f5e",  # Alchemical Rose (rubro)
    "#f59e0b",  # Solar Amber Copper (cupreo)
)

# --- Morphological Case-Ending Mappings ---

SHAPE_LEMMA_TO_CANONICAL: dict[str, str] = {
    "flos": "FlosVitae",
    "florem": "FlosVitae",
    "flores": "FlosVitae",
    "semen": "SemenVitae",
    "semina": "SemenVitae",
    "cubus": "CubusMetatronis",
    "cubum": "CubusMetatronis",
    "cubos": "CubusMetatronis",
    "mandala": "SriYantra",
    "mandalam": "SriYantra",
    "mandalas": "SriYantra",
    "stella": "StellaOctangula",
    "stellam": "StellaOctangula",
    "stellas": "StellaOctangula",
    "arbor": "ArborVitae",
    "arborem": "ArborVitae",
    "arbores": "ArborVitae",
    "torus": "TorusSacer",
    "torum": "TorusSacer",
    "toros": "TorusSacer",
    "vesica": "VesicaPiscis",
    "vesicam": "VesicaPiscis",
    "vesicas": "VesicaPiscis",
}

CANONICAL_TO_ACCUSATIVE_SHAPE: dict[str, str] = {
    "FlosVitae": "florem",
    "SemenVitae": "semen",
    "CubusMetatronis": "cubum",
    "SriYantra": "mandalam",
    "StellaOctangula": "stellam",
    "ArborVitae": "arborem",
    "TorusSacer": "torum",
    "VesicaPiscis": "vesicam",
}

NOMINATIVE_SHAPE_SURFACES: dict[str, str] = {
    "flos": "florem",
    "cubus": "cubum",
    "mandala": "mandalam",
    "stella": "stellam",
    "arbor": "arborem",
    "torus": "torum",
    "vesica": "vesicam",
}

NON_DATIVE_LAYER_SURFACES: set[str] = {
    "stratum",
    "strata",
    "strati",
    "stratorum",
}

DATIVE_ORDINAL_TO_INDEX: dict[str, int] = {
    "primo": 1,
    "prima": 1,
    "primum": 1,
    "secundo": 2,
    "secunda": 2,
    "secundum": 2,
    "tertio": 3,
    "tertia": 3,
    "tertium": 3,
    "quarto": 4,
    "quarta": 4,
    "quartum": 4,
    "quinto": 5,
    "quinta": 5,
    "quintum": 5,
    "sexto": 6,
    "sexta": 6,
    "sextum": 6,
}

INDEX_TO_DATIVE_ORDINAL: dict[int, str] = {
    1: "primo",
    2: "secundo",
    3: "tertio",
    4: "quarto",
    5: "quinto",
    6: "sexto",
}

COLOR_MODIFIER_TO_HEX: dict[str, str] = {
    "aureo": "#d4af37",
    "aurea": "#d4af37",
    "aureum": "#d4af37",
    "auream": "#d4af37",
    "caeruleo": "#38bdf8",
    "caerulea": "#38bdf8",
    "caeruleum": "#38bdf8",
    "caeruleam": "#38bdf8",
    "purpureo": "#a855f7",
    "purpurea": "#a855f7",
    "purpureum": "#a855f7",
    "purpuream": "#a855f7",
    "smaragdino": "#10b981",
    "smaragdina": "#10b981",
    "smaragdinum": "#10b981",
    "smaragdinam": "#10b981",
    "rubro": "#f43f5e",
    "rubra": "#f43f5e",
    "rubrum": "#f43f5e",
    "rubram": "#f43f5e",
    "argenteo": "#e2e8f0",
    "argentea": "#e2e8f0",
    "argenteum": "#e2e8f0",
    "argenteam": "#e2e8f0",
    "cupreo": "#f59e0b",
    "cuprea": "#f59e0b",
    "cupreum": "#f59e0b",
    "cupream": "#f59e0b",
    "obscuro": "#090b10",
    "obscura": "#090b10",
    "obscurum": "#090b10",
    "obscuram": "#090b10",
}

HEX_TO_ABLATIVE_COLOR: dict[str, str] = {
    "#d4af37": "aureo",
    "#38bdf8": "caeruleo",
    "#a855f7": "purpureo",
    "#10b981": "smaragdino",
    "#f43f5e": "rubro",
    "#e2e8f0": "argenteo",
    "#f59e0b": "cupreo",
    "#090b10": "obscuro",
}

SIZE_MODIFIER_TO_PIXELS: dict[str, float] = {
    "maxima": 310.0,
    "maximo": 310.0,
    "maximum": 310.0,
    "maximam": 310.0,
    "magna": 255.0,
    "magno": 255.0,
    "magnum": 255.0,
    "magnam": 255.0,
    "media": 205.0,
    "medio": 205.0,
    "medium": 205.0,
    "mediam": 205.0,
    "parva": 145.0,
    "parvo": 145.0,
    "parvum": 145.0,
    "parvam": 145.0,
    "minima": 95.0,
    "minimo": 95.0,
    "minimum": 95.0,
    "minimam": 95.0,
}

ORDER_MODIFIER_TO_INT: dict[str, int] = {
    "primo": 1,
    "prima": 1,
    "secundo": 2,
    "secunda": 2,
    "tertio": 3,
    "tertia": 3,
    "quarto": 4,
    "quarta": 4,
    "quinto": 5,
    "quinta": 5,
    "sexto": 6,
    "sexta": 6,
}

ROTATION_MODIFIER_TO_DEGREES: dict[str, float] = {
    "nullo": 0.0,
    "nulla": 0.0,
    "primo": 15.0,
    "prima": 15.0,
    "secundo": 30.0,
    "secunda": 30.0,
    "tertio": 45.0,
    "tertia": 45.0,
    "quarto": 60.0,
    "quarta": 60.0,
    "quinto": 90.0,
    "quinta": 90.0,
    "sexto": 180.0,
    "sexta": 180.0,
}

STROKE_MODIFIER_TO_WIDTH: dict[str, float] = {
    "subtili": 0.9,
    "tenui": 1.4,
    "media": 2.0,
    "medio": 2.0,
    "crassa": 3.2,
    "crasso": 3.2,
    "densa": 4.5,
    "denso": 4.5,
}

LUMEN_MODIFIER_TO_OPACITY: dict[str, tuple[float, bool]] = {
    "pleno": (1.0, True),
    "plena": (1.0, True),
    "claro": (0.90, True),
    "clara": (0.90, True),
    "medio": (0.72, True),
    "media": (0.72, True),
    "tenui": (0.50, True),
    "occulto": (0.0, False),
    "occulta": (0.0, False),
}

TOOL_TO_BLEND_MODE: dict[str, tuple[str, bool]] = {
    "fulgorem": ("Additivus", True),
    "fulgore": ("Additivus", True),
    "umbram": ("Multiplicatus", False),
    "umbra": ("Multiplicatus", False),
    "tegumentum": ("Tegumentum", True),
    "tegumento": ("Tegumentum", True),
    "differentiam": ("Differentia", False),
    "differentia": ("Differentia", False),
    "pennicillum": ("Normalis", False),
    "pennicillo": ("Normalis", False),
}

CASE_NAMES_LATIN: dict[str, tuple[str, str]] = {
    "nominative": ("nominativo", "nominative"),
    "accusative": ("accusativo", "accusative"),
    "dative": ("dativo", "dative"),
    "genitive": ("genitivo", "genitive"),
    "ablative": ("ablativo", "ablative"),
    "unknown": ("ignoto", "unknown"),
}

MOOD_NAMES_LATIN: dict[str, tuple[str, str]] = {
    "indicative": ("indicativo", "indicative"),
    "subjunctive": ("coniunctivo", "subjunctive"),
    "imperative": ("imperativo", "imperative"),
    "infinitive": ("infinitivo", "infinitive"),
    "unknown": ("ignoto", "unknown"),
}

_FORBIDDEN_PYTHON_KEYWORDS: set[str] = {kw.lower() for kw in keyword.kwlist} | {
    "eval",
    "exec",
    "self",
    "__import__",
    "python",
    "pythonem",
}


class LinguaCodexError(ValueError):
    """Bilingual Classical Latin + English `[Gloss: ...]` validation or runtime error."""


@dataclass
class LayerConfig:
    """Configuration for a single GIMP-style sacred geometry composite layer (`stratum`)."""

    index: int
    name: str
    shape: str = "FlosVitae"
    color: str = "#d4af37"
    fill_color: str = "none"
    size: float = 205.0
    stroke_width: float = 2.0
    order: int = 3
    rotation: float = 0.0
    opacity: float = 0.9
    blend_mode: str = "Additivus"
    visible: bool = True
    offset_x: float = 0.0
    offset_y: float = 0.0
    glow: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Serialize this layer configuration to a dictionary."""
        return asdict(self)


@dataclass
class CaseBindingStep:
    """Morphological case-ending bindings extracted from a single Lingua Codex statement."""

    line_number: int
    latin: str
    note: Optional[str] = None
    nominative_agent: Optional[str] = None
    accusative_shape: Optional[str] = None
    chained_shape: Optional[str] = None
    dative_layer: Optional[int] = None
    dative_target: Optional[str] = None
    dative_recipient: Optional[str] = None
    ablative_tool: Optional[str] = None
    ablative_modifiers: dict[str, Any] = field(default_factory=dict)
    verb: Optional[str] = None
    verb_lemma: Optional[str] = None
    mood: str = "unknown"
    is_conditional: bool = False
    is_error_report: bool = False
    has_retry: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize this case-binding step to a dictionary."""
        return asdict(self)


def _normalize_opacity(value: Any, default: float = 0.9) -> float:
    """Normalize an opacity value (either 0..1 float or 0..100 percentage) into 0.0..1.0."""
    try:
        val = float(value)
    except (TypeError, ValueError):
        return default
    if val > 1.0:
        val = val / 100.0
    return round(max(0.0, min(1.0, val)), 4)


def _closest_size_ablative(size: float) -> str:
    candidates = [
        (310.0, "maxima"),
        (255.0, "magna"),
        (205.0, "media"),
        (145.0, "parva"),
        (95.0, "minima"),
    ]
    return min(candidates, key=lambda item: abs(item[0] - float(size)))[1]


def _closest_stroke_ablative(stroke_width: float) -> str:
    candidates = [
        (0.9, "subtili"),
        (1.4, "tenui"),
        (2.0, "media"),
        (3.2, "crassa"),
        (4.5, "densa"),
    ]
    return min(candidates, key=lambda item: abs(item[0] - float(stroke_width)))[1]


def _closest_rotation_ablative(rotation: float) -> str:
    norm_rot = float(rotation) % 360.0
    candidates = [
        (0.0, "nullo"),
        (15.0, "primo"),
        (30.0, "secundo"),
        (45.0, "tertio"),
        (60.0, "quarto"),
        (90.0, "quinto"),
        (180.0, "sexto"),
    ]
    return min(candidates, key=lambda item: abs(item[0] - norm_rot))[1]


def _closest_opacity_ablative(opacity: float, visible: bool = True) -> str:
    if not visible or opacity <= 0.05:
        return "occulto"
    norm_op = _normalize_opacity(opacity)
    candidates = [
        (1.0, "pleno"),
        (0.90, "claro"),
        (0.72, "medio"),
        (0.50, "tenui"),
    ]
    return min(candidates, key=lambda item: abs(item[0] - norm_op))[1]


def _closest_color_ablative(hex_color: str) -> str:
    low = hex_color.strip().lower()
    if low in HEX_TO_ABLATIVE_COLOR:
        return HEX_TO_ABLATIVE_COLOR[low]
    return "aureo"


def check_no_python_keywords(source: str, strict_notes: bool = True) -> list[str]:
    """Scan `source` for forbidden Python keywords (`keyword.kwlist`, `eval`, `exec`, `python`).

    Returns a list of bilingual Latin + English `[Gloss: ...]` error messages.
    """
    errors: list[str] = []
    for idx, raw_line in enumerate(source.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        is_note = stripped.upper().startswith("NOTE:")
        if is_note and not strict_notes:
            continue
        scan_text = stripped[5:].strip() if is_note else stripped
        for match in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", scan_text):
            word = match.group(0)
            if word.lower() in _FORBIDDEN_PYTHON_KEYWORDS:
                errors.append(
                    f"Error Barbarismi (Versus {idx}): Vocabulum alienum '{word}' interdictum est; "
                    f"Lingua Codex pura sine verbis Pythonicis requiritur. "
                    f"[Gloss: Barbarism Error (Line {idx}): Foreign keyword '{word}' is forbidden; "
                    f"pure Lingua Codex without Python keywords is required.]"
                )
    return errors


def validate_all_example_files(examples_dir: Optional[Path] = None) -> dict[str, Any]:
    """Verify that all sacred geometry `.lcx` programs contain zero Python keywords and valid bindings."""
    root = REPO_ROOT
    ex_dir = Path(examples_dir) if examples_dir is not None else (root / "examples")
    sacred_files = [
        root / "examples" / "flos-vitae-aureus.lcx",
        root / "examples" / "cubus-metatronis-sacer.lcx",
        root / "examples" / "mandala-torus-cosmicus.lcx",
        root / "examples" / "geometria-sacra.lcx",
    ]
    checked: list[str] = []
    all_errors: list[str] = []

    for path in sacred_files:
        if not path.is_file():
            continue
        src = path.read_text(encoding="utf-8")
        val_res = validate_geometria_program(src, strict_notes=True)
        if not val_res["valid"]:
            for e in val_res["errors"]:
                all_errors.append(f"{path.name}: {e}")
        checked.append(path.name)

    if ex_dir.is_dir():
        for lcx_path in sorted(ex_dir.rglob("*.lcx")):
            if lcx_path in sacred_files:
                continue
            src = lcx_path.read_text(encoding="utf-8")
            # Check Latin lines for Python keywords across all workspace .lcx examples
            for idx, raw_line in enumerate(src.splitlines(), start=1):
                stripped = raw_line.strip()
                if not stripped or stripped.upper().startswith("NOTE:") or stripped.startswith("#"):
                    continue
                cleaned = re.sub(r'"[^"]*"|\'[^\']*\'', "", stripped)
                for match in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", cleaned):
                    tok = match.group(0)
                    if tok.lower() in ({kw.lower() for kw in keyword.kwlist} - {"in"}):
                        all_errors.append(
                            f"{lcx_path.name} (Line {idx}): Error Barbarismi: '{tok}' [Gloss: Foreign Python keyword '{tok}']"
                        )

    if all_errors:
        raise LinguaCodexError("\n".join(all_errors))

    return {
        "valid": True,
        "checked_files": checked,
        "errors": [],
    }


def _is_known_latin_word(word: str) -> bool:
    """Return True if `word` is a recognized Latin word in the Lingua Codex lexicon or Flector."""
    clean = word.strip().strip(".,;:!?()[]{}\"'")
    if not clean:
        return False
    low = clean.lower()
    for table in (AGENTS, TOOLS, VERBS, NOUNS, PARTICLES):
        if clean in table or any(k.lower() == low for k in table):
            return True
    return resolve_token_identity(clean) is not None


def validate_geometria_program(
    source: str,
    strict_notes: bool = False,
) -> dict[str, Any]:
    """Validate a pure case-ending binding sacred geometry program.

    Returns `{"valid": bool, "errors": list[str], "bindings": list[CaseBindingStep]}`.
    Every error message is emitted in Classical Latin with an English `[Gloss: ...]`.
    """
    errors: list[str] = []

    # 1. Check forbidden Python keywords / barbarisms
    errors.extend(check_no_python_keywords(source, strict_notes=strict_notes))

    raw_lines = source.splitlines()
    idx = 0
    total = len(raw_lines)
    statement_count = 0

    while idx < total:
        raw_line = raw_lines[idx]
        stripped = raw_line.strip()

        if not stripped or stripped.startswith(("#", "```", "---", "<!--", ">", "|")):
            idx += 1
            continue

        if stripped.upper().startswith("NOTE:"):
            errors.append(
                f"Error Regulae Auditus (Versus {idx + 1}): Nota 'NOTE:' sine sententia Latina praecedenti reperta est. "
                f"[Gloss: Human Audit Rule Error (Line {idx + 1}): Orphan 'NOTE:' line has no preceding Latin statement.]"
            )
            idx += 1
            continue

        line_num = idx + 1
        statement_count += 1
        latin_line = stripped
        note_line: Optional[str] = None

        if idx + 1 < total and raw_lines[idx + 1].strip().upper().startswith("NOTE:"):
            note_line = raw_lines[idx + 1].strip()[5:].strip()
            if not note_line:
                errors.append(
                    f"Error Regulae Auditus (Versus {idx + 2}): Nota 'NOTE:' vacua est; explicatio Anglica requiritur. "
                    f"[Gloss: Human Audit Rule Error (Line {idx + 2}): 'NOTE:' line is empty; a plain-English explanation is required.]"
                )
            idx += 2
        else:
            errors.append(
                f"Error Regulae Auditus (Versus {line_num}): Sententia Latina '{latin_line}' sine nota explicativa 'NOTE:' scripta est. "
                f"[Gloss: Human Audit Rule Error (Line {line_num}): Latin statement '{latin_line}' is missing its mandatory 'NOTE:' explanation line.]"
            )
            idx += 1

        # 2. Check for raw literals, hex strings, numbers, or assignment operators (`=`, `"..."`, digits)
        raw_lit_match = re.search(r'"[^"]*"|\'[^\']*\'|#[0-9A-Fa-f]{3,8}|\b\d+(?:\.\d+)?\b|[=+*/<>]', latin_line)
        if raw_lit_match:
            bad_lit = raw_lit_match.group(0)
            errors.append(
                f"Error Syntaxis Alienae (Versus {line_num}): Expressio cruda aut nota aliena '{bad_lit}' vetita est; "
                f"omnes operationes per casus Latinos declarari debent. "
                f"[Gloss: Foreign Syntax Error (Line {line_num}): Raw expression or literal '{bad_lit}' is forbidden; "
                f"all operations must be expressed through Latin case endings.]"
            )
            continue

        words = [
            w.strip(".,;:!?()[]{}\"'")
            for w in latin_line.replace(",", " , ").split()
            if w.strip(".,;:!?()[]{}\"'")
        ]
        if not words:
            continue

        lower_words = [w.lower() for w in words]

        # 3. Check all tokens exist in the Latin lexicon
        unknown_on_line = False
        for w in words:
            if not _is_known_latin_word(w):
                unknown_on_line = True
                errors.append(
                    f"Error Lexici (Versus {line_num}): Vocabulum '{w}' in lexico Latino non invenitur. "
                    f"[Gloss: Lexicon Error (Line {line_num}): Word '{w}' is not found in the Latin lexicon.]"
                )

        if unknown_on_line:
            continue

        # Special Vulgate formulas (`Et vidit Probator quod esset bonum.`, `Amen.`)
        joined_low = " ".join(lower_words)
        if (
            joined_low == "amen"
            or ("vidit" in lower_words and "quod" in lower_words and "esset" in lower_words)
            or ("vespere" in lower_words and "mane" in lower_words and "dies" in lower_words)
        ):
            continue

        # 4. Morphological Case & Mood validation
        nom_agents: list[tuple[int, str]] = []
        dat_agents: list[tuple[int, str]] = []
        acc_agents: list[tuple[int, str]] = []
        verbs_found: list[tuple[int, str, str, str]] = []  # (idx, surface, lemma, mood)

        for i, (w, lw) in enumerate(zip(words, lower_words)):
            ag_entry = AGENTS.get(w) or next((v for k, v in AGENTS.items() if k.lower() == lw), None)
            if ag_entry:
                c = ag_entry["case"]
                if c == "nominative":
                    nom_agents.append((i, w))
                elif c == "dative":
                    dat_agents.append((i, w))
                elif c == "accusative":
                    acc_agents.append((i, w))

            v_entry = VERBS.get(w) or next((v for k, v in VERBS.items() if k.lower() == lw), None)
            if v_entry:
                verbs_found.append((i, w, str(v_entry["lemma"]), str(v_entry["mood"])))
            else:
                ident = resolve_token_identity(w)
                if ident and ident.get("pos") == "verb":
                    verbs_found.append((i, w, str(ident["lemma"]), str(ident["mood"])))

        if not verbs_found:
            errors.append(
                f"Error Syntaxis (Versus {line_num}): Nullum verbum temporale in sententia '{latin_line}' invenitur. "
                f"[Gloss: Syntax Error (Line {line_num}): No finite Latin verb found in statement '{latin_line}'.]"
            )
            continue

        is_conditional = "si" in lower_words
        is_error_report = "errorem" in lower_words
        _, main_v_word, main_v_lemma, main_v_mood = verbs_found[-1]

        # 4a. Acting subject case check (e.g. `Fabrum` or `Pictorem` instead of nominative `Faber` / `Pictor`)
        if not nom_agents and acc_agents and main_v_mood != "imperative":
            bad_tok = acc_agents[0][1]
            fix = suggest_fix_for_token(bad_tok, expected_case="nominative")
            exp_form = fix["expected_form"] if fix else "Faber"
            errors.append(
                f"Error Casus (Versus {line_num}): Vocabulum '{bad_tok}' in casu accusativo positum est, "
                f"sed casus nominativus '{exp_form}' pro agente requiritur. "
                f"[Gloss: Case Error (Line {line_num}): Word '{bad_tok}' is in the accusative case, "
                f"but nominative case '{exp_form}' is required for the acting agent.]"
            )

        if not nom_agents and len(dat_agents) == 1 and not is_conditional and main_v_mood != "imperative":
            bad_tok = dat_agents[0][1]
            fix = suggest_fix_for_token(bad_tok, expected_case="nominative")
            exp_form = fix["expected_form"] if fix else "Faber"
            errors.append(
                f"Error Casus (Versus {line_num}): Vocabulum '{bad_tok}' in casu dativo positum est, "
                f"sed casus nominativus '{exp_form}' pro agente requiritur. "
                f"[Gloss: Case Error (Line {line_num}): Word '{bad_tok}' is in the dative case, "
                f"but nominative case '{exp_form}' is required for the acting agent.]"
            )

        # Two nominative agents (`Pictor tabulam Magister tradit.`) -> second must be dative
        if len(nom_agents) >= 2 and not dat_agents:
            bad_tok = nom_agents[1][1]
            fix = suggest_fix_for_token(bad_tok, expected_case="dative")
            exp_form = fix["expected_form"] if fix else "Magistro"
            errors.append(
                f"Error Casus (Versus {line_num}): Vocabulum '{bad_tok}' in casu nominativo positum est, "
                f"sed casus dativus '{exp_form}' pro recipiente requiritur. "
                f"[Gloss: Case Error (Line {line_num}): Word '{bad_tok}' is in the nominative case, "
                f"but dative case '{exp_form}' is required for the recipient.]"
            )

        # 4b. Direct object shape case check (e.g. nominative `flos`, `cubus`, `stella`, `arbor`, `torus`, `mandala`, `vesica`)
        if not is_conditional:
            for i, (w, lw) in enumerate(zip(words, lower_words)):
                if lw in NOMINATIVE_SHAPE_SURFACES:
                    exp_acc = NOMINATIVE_SHAPE_SURFACES[lw]
                    errors.append(
                        f"Error Casus (Versus {line_num}): Vocabulum '{w}' in casu nominativo positum est, "
                        f"sed casus accusativus '{exp_acc}' pro obiecto formae sacrae requiritur. "
                        f"[Gloss: Case Error (Line {line_num}): Word '{w}' is in the nominative case, "
                        f"but accusative case '{exp_acc}' is required for the sacred shape object.]"
                    )

        # 4c. Target layer case check: if `stratum` / `strata` / `strati` is followed by an ordinal (`primo`..`sexto`)
        # or used with a layer-targeting geometry verb (`delineare`, `inscribere`, `pingere`, `vertere`, `scalare`, `ornare`),
        # it MUST be dative `strato`!
        geometry_layer_verbs = {"delineare", "inscribere", "pingere", "vertere", "scalare", "ornare"}
        for i, (w, lw) in enumerate(zip(words, lower_words)):
            if lw in NON_DATIVE_LAYER_SURFACES:
                next_is_ordinal = (i + 1 < len(lower_words)) and (lower_words[i + 1] in DATIVE_ORDINAL_TO_INDEX)
                if next_is_ordinal or main_v_lemma in geometry_layer_verbs:
                    ident = resolve_token_identity(w)
                    actual_case = str(ident.get("case", "accusative")) if ident else "accusative"
                    lat_c, en_c = CASE_NAMES_LATIN.get(actual_case, ("accusativo", "accusative"))
                    errors.append(
                        f"Error Casus (Versus {line_num}): Vocabulum '{w}' in casu {lat_c} positum est, "
                        f"sed casus dativus 'strato' pro strato destinato requiritur. "
                        f"[Gloss: Case Error (Line {line_num}): Word '{w}' is in the {en_c} case, "
                        f"but dative case 'strato' is required for the target layer.]"
                    )

        # 4d. Preposition `per` tool case check
        for i, lw in enumerate(lower_words):
            if lw == "per" and i + 1 < len(words):
                tool_w = words[i + 1]
                tool_id = resolve_token_identity(tool_w)
                if tool_id and tool_id.get("pos") in ("noun", "particle"):
                    t_case = str(tool_id.get("case", ""))
                    if t_case not in ("accusative", "ablative"):
                        fix = suggest_fix_for_token(tool_w, expected_case="accusative")
                        exp_form = fix["expected_form"] if fix else tool_w
                        lat_c, en_c = CASE_NAMES_LATIN.get(t_case, ("nominativo", "nominative"))
                        errors.append(
                            f"Error Casus (Versus {line_num}): Instrumentum '{tool_w}' post 'per' in casu {lat_c} positum est, "
                            f"sed casus accusativus '{exp_form}' requiritur. "
                            f"[Gloss: Case Error (Line {line_num}): Tool '{tool_w}' after 'per' is in the {en_c} case, "
                            f"but accusative case '{exp_form}' is required.]"
                        )

        # 4e. Verb Mood Consistency Check
        if is_conditional or is_error_report:
            for _, v_w, _, v_m in verbs_found:
                if v_m != "subjunctive":
                    fix = suggest_fix_for_token(v_w, expected_mood="subjunctive", person=3)
                    exp_v = fix["expected_form"] if fix else v_w
                    lat_m, en_m = MOOD_NAMES_LATIN.get(v_m, ("indicativo", "indicative"))
                    errors.append(
                        f"Error Modi (Versus {line_num}): Verbum '{v_w}' in modo {lat_m} positum est, "
                        f"sed modus coniunctivus '{exp_v}' exspectabatur. "
                        f"[Gloss: Mood Error (Line {line_num}): Verb '{v_w}' is in the {en_m} mood, "
                        f"but subjunctive mood '{exp_v}' was expected.]"
                    )
        elif nom_agents and nom_agents[0][1].lower() == "magister" and dat_agents and main_v_lemma not in {"tradere", "reddere", "probare"}:
            if main_v_mood != "subjunctive":
                fix = suggest_fix_for_token(main_v_word, expected_mood="subjunctive", person=3)
                exp_v = fix["expected_form"] if fix else main_v_word
                lat_m, en_m = MOOD_NAMES_LATIN.get(main_v_mood, ("indicativo", "indicative"))
                errors.append(
                    f"Error Modi (Versus {line_num}): Verbum '{main_v_word}' in modo {lat_m} positum est, "
                    f"sed modus coniunctivus '{exp_v}' pro mandato Magistri exspectabatur. "
                    f"[Gloss: Mood Error (Line {line_num}): Verb '{main_v_word}' is in the {en_m} mood, "
                    f"but subjunctive mood '{exp_v}' was expected for a supervisor delegation.]"
                )
        elif not nom_agents and main_v_mood != "imperative":
            fix = suggest_fix_for_token(main_v_word, expected_mood="imperative", person=2)
            exp_v = fix["expected_form"] if fix else main_v_word
            lat_m, en_m = MOOD_NAMES_LATIN.get(main_v_mood, ("indicativo", "indicative"))
            errors.append(
                f"Error Modi (Versus {line_num}): Verbum '{main_v_word}' in modo {lat_m} positum est, "
                f"sed modus imperativus '{exp_v}' sine agente nominativo exspectabatur. "
                f"[Gloss: Mood Error (Line {line_num}): Verb '{main_v_word}' is in the {en_m} mood, "
                f"but imperative mood '{exp_v}' was expected when no nominative agent is present.]"
            )
        elif nom_agents and main_v_lemma in {"tradere", "reddere", "probare"} and main_v_mood != "indicative":
            fix = suggest_fix_for_token(main_v_word, expected_mood="indicative", person=3)
            exp_v = fix["expected_form"] if fix else main_v_word
            lat_m, en_m = MOOD_NAMES_LATIN.get(main_v_mood, ("coniunctivo", "subjunctive"))
            errors.append(
                f"Error Modi (Versus {line_num}): Verbum '{main_v_word}' in modo {lat_m} positum est, "
                f"sed modus indicativus '{exp_v}' exspectabatur. "
                f"[Gloss: Mood Error (Line {line_num}): Verb '{main_v_word}' is in the {en_m} mood, "
                f"but indicative mood '{exp_v}' was expected.]"
            )

    if statement_count == 0:
        errors.append(
            "Error Vacuitatis (Versus 1): Nullae sententiae Latinae in programmate inventae sunt. "
            "[Gloss: Empty Program Error (Line 1): No Latin statements were found in the program.]"
        )

    bindings = parse_case_binding_chain(source) if not errors else []
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "bindings": bindings,
    }


def parse_case_binding_chain(source: str) -> list[CaseBindingStep]:
    """Parse free-word-order Lingua Codex sentences into a chain of `CaseBindingStep` objects.

    Automatically chains the accusative sacred shape (`florem`, `cubum`, `mandalam`,
    `stellam`, `arborem`, `torum`, `vesicam`, `semen`) and active dative target layer
    (`strato primo` .. `strato sexto`) across consecutive steps.
    """
    raw_lines = source.splitlines()
    steps: list[CaseBindingStep] = []

    chained_shape: Optional[str] = None
    active_layer: int = 1
    last_actor: Optional[str] = None

    idx = 0
    total = len(raw_lines)
    while idx < total:
        stripped = raw_lines[idx].strip()
        if not stripped or stripped.startswith(("#", "```", "---", "<!--", ">", "|")):
            idx += 1
            continue
        if stripped.upper().startswith("NOTE:"):
            idx += 1
            continue

        line_num = idx + 1
        latin_line = stripped
        note_line: Optional[str] = None
        if idx + 1 < total and raw_lines[idx + 1].strip().upper().startswith("NOTE:"):
            note_line = raw_lines[idx + 1].strip()[5:].strip()
            idx += 2
        else:
            idx += 1

        words = [
            w.strip(".,;:!?()[]{}\"'")
            for w in latin_line.replace(",", " , ").split()
            if w.strip(".,;:!?()[]{}\"'")
        ]
        lower_words = [w.lower() for w in words]

        is_conditional = "si" in lower_words
        is_error_report = "errorem" in lower_words
        has_retry = is_conditional and any(k in lower_words for k in ("iterum", "conetur", "conatur"))

        nominative_agent: Optional[str] = None
        dative_recipient: Optional[str] = None
        dative_layer: Optional[int] = None
        dative_target: Optional[str] = None
        accusative_shape: Optional[str] = None
        ablative_tool: Optional[str] = None
        ablative_modifiers: dict[str, Any] = {}
        verb_surface: Optional[str] = None
        verb_lemma: Optional[str] = None
        mood: str = "unknown"

        # 1. Extract Nominative & Dative Agents and Verb
        for w, lw in zip(words, lower_words):
            ag_entry = AGENTS.get(w) or next((v for k, v in AGENTS.items() if k.lower() == lw), None)
            if ag_entry:
                if ag_entry["case"] == "nominative" and nominative_agent is None:
                    nominative_agent = str(ag_entry["canonical"])
                elif ag_entry["case"] == "dative" and dative_recipient is None:
                    dative_recipient = w

            v_entry = VERBS.get(w) or next((v for k, v in VERBS.items() if k.lower() == lw), None)
            if v_entry:
                verb_surface = w
                verb_lemma = str(v_entry["lemma"])
                mood = str(v_entry["mood"])
            else:
                ident = resolve_token_identity(w)
                if ident and ident.get("pos") == "verb":
                    verb_surface = w
                    verb_lemma = str(ident["lemma"])
                    mood = str(ident["mood"])

        if nominative_agent is None and is_conditional and last_actor is not None:
            nominative_agent = last_actor

        # 2. Extract Dative Target Layer (`strato primo` .. `strato sexto`, `strato`, `fundamento`, `craticulae`)
        for i, lw in enumerate(lower_words):
            if lw in ("strato", "stratis"):
                dative_target = words[i]
                # Look adjacent (after or before) for dative ordinal (`primo`, `secundo`, `tertio`, `quarto`, `quinto`, `sexto`)
                found_ord: Optional[int] = None
                if i + 1 < len(lower_words) and lower_words[i + 1] in DATIVE_ORDINAL_TO_INDEX:
                    prev_head = lower_words[i - 1] if i > 0 else ""
                    if prev_head not in ("ordine", "angulo"):
                        found_ord = DATIVE_ORDINAL_TO_INDEX[lower_words[i + 1]]
                if found_ord is None and i > 0 and lower_words[i - 1] in DATIVE_ORDINAL_TO_INDEX:
                    prev2 = lower_words[i - 2] if i > 1 else ""
                    if prev2 not in ("ordine", "angulo"):
                        found_ord = DATIVE_ORDINAL_TO_INDEX[lower_words[i - 1]]
                dative_layer = found_ord if found_ord is not None else active_layer
            elif lw == "fundamento":
                dative_target = words[i]
            elif lw in ("craticulae", "craticulam", "craticula"):
                if dative_target is None:
                    dative_target = "craticulae"

        if dative_layer is not None:
            active_layer = dative_layer

        # 3. Extract Accusative Sacred Geometry Shape
        for i, lw in enumerate(lower_words):
            if lw in SHAPE_LEMMA_TO_CANONICAL:
                accusative_shape = SHAPE_LEMMA_TO_CANONICAL[lw]
                break

        effective_chained_shape = chained_shape
        if accusative_shape is not None:
            chained_shape = accusative_shape
        elif effective_chained_shape is not None and not is_error_report:
            accusative_shape = effective_chained_shape

        if dative_layer is None and verb_lemma in {"delineare", "inscribere", "pingere", "vertere", "scalare", "ornare"}:
            if dative_target not in ("fundamento", "craticulae"):
                dative_layer = active_layer

        # 4. Extract Ablative Tool (`per <Tool>` or standalone ablative tool)
        for i, lw in enumerate(lower_words):
            if lw == "per" and i + 1 < len(words):
                ablative_tool = words[i + 1]
                t_low = lower_words[i + 1]
                if t_low in TOOL_TO_BLEND_MODE:
                    b_mode, glow_flag = TOOL_TO_BLEND_MODE[t_low]
                    ablative_modifiers["blend_mode"] = b_mode
                    ablative_modifiers["glow"] = glow_flag
            elif lw in TOOL_TO_BLEND_MODE and ablative_tool is None:
                ablative_tool = words[i]
                b_mode, glow_flag = TOOL_TO_BLEND_MODE[lw]
                ablative_modifiers["blend_mode"] = b_mode
                ablative_modifiers["glow"] = glow_flag
            elif lw in {"circino", "regula", "sectione", "rotatione", "scala"} and ablative_tool is None:
                ablative_tool = words[i]

        # 5. Extract Ablative & Accusative Property Modifiers (free word order)
        consumed_indices: set[int] = set()
        for i, lw in enumerate(lower_words):
            if lw == "colore" and i + 1 < len(lower_words) and lower_words[i + 1] in COLOR_MODIFIER_TO_HEX:
                ablative_modifiers["color"] = COLOR_MODIFIER_TO_HEX[lower_words[i + 1]]
                consumed_indices.update({i, i + 1})
            elif lw == "colore" and i > 0 and lower_words[i - 1] in COLOR_MODIFIER_TO_HEX:
                ablative_modifiers["color"] = COLOR_MODIFIER_TO_HEX[lower_words[i - 1]]
                consumed_indices.update({i - 1, i})
            elif lw == "magnitudine" and i + 1 < len(lower_words) and lower_words[i + 1] in SIZE_MODIFIER_TO_PIXELS:
                ablative_modifiers["size"] = SIZE_MODIFIER_TO_PIXELS[lower_words[i + 1]]
                consumed_indices.update({i, i + 1})
            elif lw == "magnitudine" and i > 0 and lower_words[i - 1] in SIZE_MODIFIER_TO_PIXELS:
                ablative_modifiers["size"] = SIZE_MODIFIER_TO_PIXELS[lower_words[i - 1]]
                consumed_indices.update({i - 1, i})
            elif lw == "ordine" and i + 1 < len(lower_words) and lower_words[i + 1] in ORDER_MODIFIER_TO_INT:
                ablative_modifiers["order"] = ORDER_MODIFIER_TO_INT[lower_words[i + 1]]
                consumed_indices.update({i, i + 1})
            elif lw == "ordine" and i > 0 and lower_words[i - 1] in ORDER_MODIFIER_TO_INT:
                ablative_modifiers["order"] = ORDER_MODIFIER_TO_INT[lower_words[i - 1]]
                consumed_indices.update({i - 1, i})
            elif lw == "angulo" and i + 1 < len(lower_words) and lower_words[i + 1] in ROTATION_MODIFIER_TO_DEGREES:
                ablative_modifiers["rotation"] = ROTATION_MODIFIER_TO_DEGREES[lower_words[i + 1]]
                consumed_indices.update({i, i + 1})
            elif lw == "angulo" and i > 0 and lower_words[i - 1] in ROTATION_MODIFIER_TO_DEGREES:
                ablative_modifiers["rotation"] = ROTATION_MODIFIER_TO_DEGREES[lower_words[i - 1]]
                consumed_indices.update({i - 1, i})
            elif lw == "linea" and i + 1 < len(lower_words) and lower_words[i + 1] in STROKE_MODIFIER_TO_WIDTH:
                ablative_modifiers["stroke_width"] = STROKE_MODIFIER_TO_WIDTH[lower_words[i + 1]]
                consumed_indices.update({i, i + 1})
            elif lw == "linea" and i > 0 and lower_words[i - 1] in STROKE_MODIFIER_TO_WIDTH:
                ablative_modifiers["stroke_width"] = STROKE_MODIFIER_TO_WIDTH[lower_words[i - 1]]
                consumed_indices.update({i - 1, i})
            elif lw == "lumine" and i + 1 < len(lower_words) and lower_words[i + 1] in LUMEN_MODIFIER_TO_OPACITY:
                op_val, vis_val = LUMEN_MODIFIER_TO_OPACITY[lower_words[i + 1]]
                ablative_modifiers["opacity"] = op_val
                ablative_modifiers["visible"] = vis_val
                consumed_indices.update({i, i + 1})
            elif lw == "lumine" and i > 0 and lower_words[i - 1] in LUMEN_MODIFIER_TO_OPACITY:
                op_val, vis_val = LUMEN_MODIFIER_TO_OPACITY[lower_words[i - 1]]
                ablative_modifiers["opacity"] = op_val
                ablative_modifiers["visible"] = vis_val
                consumed_indices.update({i - 1, i})

        # Standalone accusative/ablative color or size adjectives directly modifying the shape
        for i, lw in enumerate(lower_words):
            if i in consumed_indices:
                continue
            if lw in COLOR_MODIFIER_TO_HEX and "color" not in ablative_modifiers:
                ablative_modifiers["color"] = COLOR_MODIFIER_TO_HEX[lw]
            elif lw in SIZE_MODIFIER_TO_PIXELS and "size" not in ablative_modifiers:
                # Only treat `media`/`medio` as size if not attached to `linea` or `lumine`
                if lw not in ("media", "medio"):
                    ablative_modifiers["size"] = SIZE_MODIFIER_TO_PIXELS[lw]

        if nominative_agent is not None:
            last_actor = nominative_agent

        steps.append(
            CaseBindingStep(
                line_number=line_num,
                latin=latin_line,
                note=note_line,
                nominative_agent=nominative_agent,
                accusative_shape=accusative_shape,
                chained_shape=effective_chained_shape,
                dative_layer=dative_layer,
                dative_target=dative_target,
                dative_recipient=dative_recipient,
                ablative_tool=ablative_tool,
                ablative_modifiers=ablative_modifiers,
                verb=verb_surface,
                verb_lemma=verb_lemma,
                mood=mood,
                is_conditional=is_conditional,
                is_error_report=is_error_report,
                has_retry=has_retry,
            )
        )

    return steps


def build_layers_from_bindings(
    bindings: list[CaseBindingStep],
) -> tuple[list[LayerConfig], dict[str, Any]]:
    """Execute a parsed chain of `CaseBindingStep` objects to construct multi-layer `LayerConfig` state."""
    layer_map: dict[int, LayerConfig] = {}
    canvas_meta: dict[str, Any] = {
        "bg_color": "#090b10",
        "show_grid": True,
    }

    def _ensure_layer(idx: int, default_shape: str = "FlosVitae") -> LayerConfig:
        if idx not in layer_map:
            roman = _ROMAN_NUMERALS[(idx - 1) % len(_ROMAN_NUMERALS)]
            default_col = _DEFAULT_PALETTE[(idx - 1) % len(_DEFAULT_PALETTE)]
            default_size = round(255.0 * (PHI ** -((idx - 1) * 0.28)), 2)
            layer_map[idx] = LayerConfig(
                index=idx,
                name=f"Stratum {roman} · {default_shape}",
                shape=default_shape,
                color=default_col,
                fill_color="none",
                size=default_size,
                stroke_width=2.0,
                order=3,
                rotation=0.0,
                opacity=0.90,
                blend_mode="Additivus",
                visible=True,
                glow=True,
            )
        return layer_map[idx]

    for step in bindings:
        if step.is_conditional or step.is_error_report:
            continue

        mods = step.ablative_modifiers

        # Canvas foundation (`fundamento`) or Golden Ratio grid (`craticulae`) bindings
        if step.dative_target == "fundamento":
            if "color" in mods:
                canvas_meta["bg_color"] = str(mods["color"])
            if "visible" in mods:
                canvas_meta["show_grid"] = bool(mods["visible"])
            continue

        if step.dative_target == "craticulae" and step.dative_layer is None:
            if "visible" in mods:
                canvas_meta["show_grid"] = bool(mods["visible"])
            continue

        target_idx = step.dative_layer
        if target_idx is None:
            if step.accusative_shape in SACRED_SHAPES and step.verb_lemma in {
                "delineare",
                "inscribere",
                "pingere",
                "vertere",
                "scalare",
                "ornare",
            }:
                target_idx = 1
            else:
                continue

        shape_name = step.accusative_shape if step.accusative_shape in SACRED_SHAPES else "FlosVitae"
        lyr = _ensure_layer(target_idx, default_shape=shape_name)

        if step.accusative_shape in SACRED_SHAPES and step.verb_lemma in {"delineare", "inscribere"}:
            lyr.shape = step.accusative_shape
            roman = _ROMAN_NUMERALS[(target_idx - 1) % len(_ROMAN_NUMERALS)]
            lyr.name = f"Stratum {roman} · {lyr.shape}"
        elif step.accusative_shape in SACRED_SHAPES and lyr.shape not in SACRED_SHAPES:
            lyr.shape = step.accusative_shape

        if "color" in mods:
            lyr.color = str(mods["color"])
        if "size" in mods:
            lyr.size = float(mods["size"])
        if "order" in mods:
            lyr.order = int(mods["order"])
        if "rotation" in mods:
            lyr.rotation = float(mods["rotation"])
        if "stroke_width" in mods:
            lyr.stroke_width = float(mods["stroke_width"])
        if "opacity" in mods:
            lyr.opacity = _normalize_opacity(mods["opacity"])
        if "visible" in mods:
            lyr.visible = bool(mods["visible"])
        if "blend_mode" in mods:
            lyr.blend_mode = str(mods["blend_mode"])
        if "glow" in mods:
            lyr.glow = bool(mods["glow"])

    if not layer_map:
        _ensure_layer(1, "FlosVitae")

    ordered_layers = [layer_map[k] for k in sorted(layer_map.keys())]
    return ordered_layers, canvas_meta


def extract_lcx_variables(source: str) -> dict[str, Any]:
    """Derive effective sacred geometry parameters directly from the Latin case-ending binding chain."""
    bindings = parse_case_binding_chain(source)
    layers, canvas_meta = build_layers_from_bindings(bindings)
    primary = layers[0] if layers else LayerConfig(index=1, name="Stratum I · FlosVitae")

    variables: dict[str, Any] = {
        "forma": primary.shape,
        "color": primary.color,
        "secundus": layers[1].color if len(layers) > 1 else "#38bdf8",
        "tertius": layers[2].color if len(layers) > 2 else "#a855f7",
        "quartus": layers[3].color if len(layers) > 3 else "#10b981",
        "fundus": canvas_meta.get("bg_color", "#090b10"),
        "magnitudo": primary.size,
        "crassitudo": primary.stroke_width,
        "ordo": primary.order,
        "rotatio": primary.rotation,
        "opacitas": int(round(primary.opacity * 100.0)),
        "strata": len(layers),
        "mixtura": primary.blend_mode,
        "visibilis": any(l.visible for l in layers),
        "craticula": bool(canvas_meta.get("show_grid", True)),
    }

    for lyr in layers:
        idx = lyr.index
        variables[f"forma_{idx}"] = lyr.shape
        variables[f"color_{idx}"] = lyr.color
        variables[f"magnitudo_{idx}"] = lyr.size
        variables[f"crassitudo_{idx}"] = lyr.stroke_width
        variables[f"ordo_{idx}"] = lyr.order
        variables[f"rotatio_{idx}"] = lyr.rotation
        variables[f"opacitas_{idx}"] = lyr.opacity
        variables[f"mixtura_{idx}"] = lyr.blend_mode
        variables[f"visibilis_{idx}"] = lyr.visible
        variables[f"nomen_{idx}"] = lyr.name

    return variables


def build_layers_from_variables(
    variables: dict[str, Any],
    custom_layers: Optional[list[dict[str, Any]]] = None,
) -> list[LayerConfig]:
    """Construct an ordered list of `LayerConfig` objects from derived parameters or custom layer dicts."""
    if custom_layers is not None:
        result: list[LayerConfig] = []
        for idx, item in enumerate(custom_layers, start=1):
            layer_idx = int(item.get("index", idx))
            shape_val = str(item.get("shape", "FlosVitae"))
            if shape_val not in SACRED_SHAPES:
                shape_val = "FlosVitae"
            blend_val = str(item.get("blend_mode", "Additivus"))
            if blend_val not in BLEND_MODES:
                blend_val = "Additivus"
            result.append(
                LayerConfig(
                    index=layer_idx,
                    name=str(item.get("name", f"Stratum {_ROMAN_NUMERALS[(layer_idx - 1) % len(_ROMAN_NUMERALS)]}")),
                    shape=shape_val,
                    color=str(item.get("color", _DEFAULT_PALETTE[(layer_idx - 1) % len(_DEFAULT_PALETTE)])),
                    fill_color=str(item.get("fill_color", "none")),
                    size=max(20.0, float(item.get("size", 220.0))),
                    stroke_width=max(0.25, float(item.get("stroke_width", 2.0))),
                    order=max(1, min(6, int(item.get("order", 3)))),
                    rotation=float(item.get("rotation", 0.0)),
                    opacity=_normalize_opacity(item.get("opacity", 0.9)),
                    blend_mode=blend_val,
                    visible=bool(item.get("visible", True)),
                    offset_x=float(item.get("offset_x", 0.0)),
                    offset_y=float(item.get("offset_y", 0.0)),
                    glow=bool(item.get("glow", True)),
                )
            )
        return result

    raw_strata = variables.get("strata", 4)
    try:
        strata = max(1, min(12, int(raw_strata)))
    except (TypeError, ValueError):
        strata = 4

    primary_shape = str(variables.get("forma", "FlosVitae"))
    if primary_shape not in SACRED_SHAPES:
        primary_shape = "FlosVitae"
    base_shape_idx = SACRED_SHAPES.index(primary_shape)

    c1 = str(variables.get("color", "#d4af37"))
    c2 = str(variables.get("secundus", "#38bdf8"))
    c3 = str(variables.get("tertius", "#a855f7"))
    c4 = str(variables.get("quartus", "#10b981"))
    palette = [c1, c2, c3, c4, "#f43f5e", "#f59e0b"]

    try:
        base_size = max(25.0, float(variables.get("magnitudo", 220.0)))
    except (TypeError, ValueError):
        base_size = 220.0

    try:
        base_stroke = max(0.3, float(variables.get("crassitudo", 2.0)))
    except (TypeError, ValueError):
        base_stroke = 2.0

    try:
        base_order = max(1, min(6, int(variables.get("ordo", 3))))
    except (TypeError, ValueError):
        base_order = 3

    try:
        base_rotation = float(variables.get("rotatio", 0.0))
    except (TypeError, ValueError):
        base_rotation = 0.0

    base_opacity = _normalize_opacity(variables.get("opacitas", 90), default=0.9)

    base_blend = str(variables.get("mixtura", "Additivus"))
    if base_blend not in BLEND_MODES:
        base_blend = "Additivus"

    raw_vis = variables.get("visibilis", True)
    if isinstance(raw_vis, str):
        base_visible = raw_vis.strip().lower() not in ("falsum", "false", "0", "no")
    else:
        base_visible = bool(raw_vis)

    layers: list[LayerConfig] = []
    for i in range(strata):
        layer_num = i + 1
        roman = _ROMAN_NUMERALS[i % len(_ROMAN_NUMERALS)]

        if i == 0:
            default_shape = primary_shape
            default_color = c1
            default_size = base_size
            default_stroke = base_stroke
            default_order = base_order
            default_rot = base_rotation
            default_op = base_opacity
        else:
            default_shape = SACRED_SHAPES[(base_shape_idx + i) % len(SACRED_SHAPES)]
            default_color = palette[i % len(palette)]
            default_size = round(base_size * (PHI ** -(i * 0.35)), 2)
            default_stroke = round(max(0.6, base_stroke * (0.88 ** i)), 2)
            default_order = max(1, min(6, base_order - (i // 2)))
            default_rot = round((base_rotation + i * 15.0) % 360.0, 2)
            default_op = round(max(0.18, min(1.0, base_opacity * (0.92 ** i))), 3)

        shape_val = str(variables.get(f"forma_{layer_num}", default_shape))
        if shape_val not in SACRED_SHAPES:
            shape_val = default_shape

        color_val = str(variables.get(f"color_{layer_num}", default_color))
        fill_val = str(variables.get(f"impletio_{layer_num}", "none"))

        try:
            size_val = max(20.0, float(variables.get(f"magnitudo_{layer_num}", default_size)))
        except (TypeError, ValueError):
            size_val = default_size

        try:
            stroke_val = max(0.25, float(variables.get(f"crassitudo_{layer_num}", default_stroke)))
        except (TypeError, ValueError):
            stroke_val = default_stroke

        try:
            order_val = max(1, min(6, int(variables.get(f"ordo_{layer_num}", default_order))))
        except (TypeError, ValueError):
            order_val = default_order

        try:
            rot_val = float(variables.get(f"rotatio_{layer_num}", default_rot))
        except (TypeError, ValueError):
            rot_val = default_rot

        op_val = _normalize_opacity(variables.get(f"opacitas_{layer_num}", default_op), default=default_op)

        blend_val = str(variables.get(f"mixtura_{layer_num}", base_blend))
        if blend_val not in BLEND_MODES:
            blend_val = base_blend

        vis_raw = variables.get(f"visibilis_{layer_num}", base_visible)
        if isinstance(vis_raw, str):
            vis_val = vis_raw.strip().lower() not in ("falsum", "false", "0", "no")
        else:
            vis_val = bool(vis_raw)

        name_val = str(variables.get(f"nomen_{layer_num}", f"Stratum {roman} · {shape_val}"))

        layers.append(
            LayerConfig(
                index=layer_num,
                name=name_val,
                shape=shape_val,
                color=color_val,
                fill_color=fill_val,
                size=size_val,
                stroke_width=stroke_val,
                order=order_val,
                rotation=rot_val,
                opacity=op_val,
                blend_mode=blend_val,
                visible=vis_val,
                offset_x=float(variables.get(f"offset_x_{layer_num}", 0.0)),
                offset_y=float(variables.get(f"offset_y_{layer_num}", 0.0)),
                glow=bool(variables.get(f"glow_{layer_num}", True)),
            )
        )

    return layers


def _hex_points(cx: float, cy: float, radius: float, start_deg: float = -90.0) -> list[tuple[float, float]]:
    """Return 6 regular hexagon vertices around `(cx, cy)`."""
    pts: list[tuple[float, float]] = []
    for k in range(6):
        ang = math.radians(start_deg + k * 60.0)
        pts.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang)))
    return pts


def _fmt_points(pts: list[tuple[float, float]]) -> str:
    """Format a list of `(x, y)` tuples as an SVG `points` attribute string."""
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def _render_flos_vitae(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `FlosVitae` (Flower of Life) hexagonal circle lattice of order `layer.order`."""
    elems: list[str] = []
    order = max(1, min(5, int(layer.order)))
    r = layer.size / float(order + 1)
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color

    e1 = (r, 0.0)
    e2 = (0.5 * r, (math.sqrt(3.0) / 2.0) * r)

    centers: list[tuple[float, float]] = []
    for q in range(-order, order + 1):
        for s in range(-order, order + 1):
            if abs(q + s) <= order:
                px = cx + q * e1[0] + s * e2[0]
                py = cy + q * e1[1] + s * e2[1]
                centers.append((px, py))

    outer_r = r * (order + 1)
    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{outer_r:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.4:.2f}" fill="none" />'
    )
    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{outer_r * 1.045:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 0.75:.2f}" stroke-dasharray="6 4" fill="none" />'
    )

    for px, py in centers:
        elems.append(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{r:.2f}" '
            f'stroke="{col}" stroke-width="{sw:.2f}" fill="{fill}" />'
        )

    hex_pts = _hex_points(cx, cy, outer_r, start_deg=-90.0)
    elems.append(
        f'<polygon points="{_fmt_points(hex_pts)}" stroke="{col}" '
        f'stroke-width="{sw * 0.7:.2f}" stroke-opacity="0.55" fill="none" />'
    )
    for vx, vy in _hex_points(cx, cy, r, start_deg=0.0):
        elems.append(
            f'<line x1="{cx:.2f}" y1="{cy:.2f}" x2="{vx:.2f}" y2="{vy:.2f}" '
            f'stroke="{col}" stroke-width="{sw * 0.6:.2f}" stroke-opacity="0.45" />'
        )
    return elems


def _render_semen_vitae(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `SemenVitae` (Seed of Life: 7 Genesis circles + outer ring + inscribed hexagram)."""
    elems: list[str] = []
    r = layer.size * 0.5
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color

    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{layer.size:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.35:.2f}" fill="none" />'
    )
    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{layer.size * 1.04:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 0.65:.2f}" fill="none" />'
    )

    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.15:.2f}" fill="{fill}" />'
    )

    ring_pts = _hex_points(cx, cy, r, start_deg=-90.0)
    for px, py in ring_pts:
        elems.append(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{r:.2f}" '
            f'stroke="{col}" stroke-width="{sw:.2f}" fill="{fill}" />'
        )

    outer_pts = _hex_points(cx, cy, layer.size, start_deg=-90.0)
    tri_up = [outer_pts[0], outer_pts[2], outer_pts[4]]
    tri_dn = [outer_pts[1], outer_pts[3], outer_pts[5]]
    elems.append(
        f'<polygon points="{_fmt_points(tri_up)}" stroke="{col}" '
        f'stroke-width="{sw * 0.75:.2f}" stroke-opacity="0.6" fill="none" />'
    )
    elems.append(
        f'<polygon points="{_fmt_points(tri_dn)}" stroke="{col}" '
        f'stroke-width="{sw * 0.75:.2f}" stroke-opacity="0.6" fill="none" />'
    )
    return elems


def _render_cubus_metatronis(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `CubusMetatronis` (Metatron's Cube: 13 Fruit of Life circles + all 78 connecting lines)."""
    elems: list[str] = []
    r_node = layer.size / 5.0
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color

    centers: list[tuple[float, float]] = [(cx, cy)]
    for k in range(6):
        ang = math.radians(-90.0 + k * 60.0)
        centers.append((cx + 2.0 * r_node * math.cos(ang), cy + 2.0 * r_node * math.sin(ang)))
    for k in range(6):
        ang = math.radians(-90.0 + k * 60.0)
        centers.append((cx + 4.0 * r_node * math.cos(ang), cy + 4.0 * r_node * math.sin(ang)))

    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{layer.size:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.15:.2f}" stroke-opacity="0.7" fill="none" />'
    )

    for i in range(len(centers)):
        x1, y1 = centers[i]
        for j in range(i + 1, len(centers)):
            x2, y2 = centers[j]
            elems.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{col}" stroke-width="{sw * 0.65:.2f}" stroke-opacity="0.62" />'
            )

    for px, py in centers:
        elems.append(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{r_node:.2f}" '
            f'stroke="{col}" stroke-width="{sw * 1.1:.2f}" fill="{fill}" />'
        )
        elems.append(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{max(2.0, sw * 1.3):.2f}" '
            f'fill="{col}" stroke="none" />'
        )

    return elems


def _render_sri_yantra(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `SriYantra` (Bhupura gate, 16-petal & 8-petal lotus rings, 9 interlocking triangles, Bindu)."""
    elems: list[str] = []
    R = layer.size
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color

    sq_half = R * 1.02
    elems.append(
        f'<rect x="{cx - sq_half:.2f}" y="{cy - sq_half:.2f}" '
        f'width="{2.0 * sq_half:.2f}" height="{2.0 * sq_half:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.25:.2f}" fill="none" />'
    )
    inner_sq = R * 0.96
    elems.append(
        f'<rect x="{cx - inner_sq:.2f}" y="{cy - inner_sq:.2f}" '
        f'width="{2.0 * inner_sq:.2f}" height="{2.0 * inner_sq:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 0.7:.2f}" stroke-opacity="0.65" fill="none" />'
    )
    for ring_scale in (0.92, 0.80, 0.67):
        elems.append(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{R * ring_scale:.2f}" '
            f'stroke="{col}" stroke-width="{sw * 0.9:.2f}" fill="none" />'
        )

    for num_petals, r_inner, r_outer in ((16, R * 0.80, R * 0.92), (8, R * 0.67, R * 0.80)):
        step_deg = 360.0 / num_petals
        for k in range(num_petals):
            a1 = math.radians(k * step_deg)
            a_mid = math.radians((k + 0.5) * step_deg)
            a2 = math.radians((k + 1.0) * step_deg)
            x1, y1 = cx + r_inner * math.cos(a1), cy + r_inner * math.sin(a1)
            xm, ym = cx + r_outer * math.cos(a_mid), cy + r_outer * math.sin(a_mid)
            x2, y2 = cx + r_inner * math.cos(a2), cy + r_inner * math.sin(a2)
            c1x, c1y = cx + r_outer * 0.96 * math.cos(a1 + step_deg * 0.004), cy + r_outer * 0.96 * math.sin(a1 + step_deg * 0.004)
            c2x, c2y = cx + r_outer * 0.96 * math.cos(a2 - step_deg * 0.004), cy + r_outer * 0.96 * math.sin(a2 - step_deg * 0.004)
            elems.append(
                f'<path d="M {x1:.2f} {y1:.2f} Q {c1x:.2f} {c1y:.2f} {xm:.2f} {ym:.2f} '
                f'Q {c2x:.2f} {c2y:.2f} {x2:.2f} {y2:.2f}" '
                f'stroke="{col}" stroke-width="{sw * 0.75:.2f}" fill="{fill}" />'
            )

    t_r = R * 0.65
    upward_specs = [
        (-0.98, 0.52, 0.86),
        (-0.74, 0.36, 0.70),
        (-0.50, 0.22, 0.50),
        (-0.28, 0.10, 0.28),
    ]
    downward_specs = [
        (0.98, -0.58, 0.88),
        (0.78, -0.40, 0.72),
        (0.56, -0.26, 0.54),
        (0.36, -0.14, 0.36),
        (0.18, -0.07, 0.18),
    ]

    for apex_y, base_y, half_w in upward_specs:
        pts = [
            (cx, cy + apex_y * t_r),
            (cx - half_w * t_r, cy + base_y * t_r),
            (cx + half_w * t_r, cy + base_y * t_r),
        ]
        elems.append(
            f'<polygon points="{_fmt_points(pts)}" stroke="{col}" '
            f'stroke-width="{sw:.2f}" fill="{fill}" />'
        )

    for apex_y, base_y, half_w in downward_specs:
        pts = [
            (cx, cy + apex_y * t_r),
            (cx - half_w * t_r, cy + base_y * t_r),
            (cx + half_w * t_r, cy + base_y * t_r),
        ]
        elems.append(
            f'<polygon points="{_fmt_points(pts)}" stroke="{col}" '
            f'stroke-width="{sw:.2f}" fill="{fill}" />'
        )

    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{max(3.5, sw * 2.0):.2f}" '
        f'fill="{col}" stroke="{col}" stroke-width="{sw * 0.5:.2f}" />'
    )
    return elems


def _render_stella_octangula(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `StellaOctangula` (Merkaba / Star Tetrahedron 3D projection + Golden Ratio inner geometry)."""
    elems: list[str] = []
    R = layer.size
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color

    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{R:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.15:.2f}" fill="none" />'
    )
    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{R / PHI:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 0.7:.2f}" stroke-dasharray="5 4" fill="none" />'
    )

    up_pts = _hex_points(cx, cy, R, start_deg=-90.0)
    sun_tri = [up_pts[0], up_pts[2], up_pts[4]]
    sun_center = (cx, cy + R * 0.22)
    elems.append(
        f'<polygon points="{_fmt_points(sun_tri)}" stroke="{col}" '
        f'stroke-width="{sw * 1.3:.2f}" fill="{fill}" />'
    )
    for vx, vy in sun_tri:
        elems.append(
            f'<line x1="{sun_center[0]:.2f}" y1="{sun_center[1]:.2f}" '
            f'x2="{vx:.2f}" y2="{vy:.2f}" stroke="{col}" stroke-width="{sw * 0.9:.2f}" />'
        )

    earth_tri = [up_pts[3], up_pts[1], up_pts[5]]
    earth_center = (cx, cy - R * 0.22)
    elems.append(
        f'<polygon points="{_fmt_points(earth_tri)}" stroke="{col}" '
        f'stroke-width="{sw * 1.3:.2f}" fill="{fill}" />'
    )
    for vx, vy in earth_tri:
        elems.append(
            f'<line x1="{earth_center[0]:.2f}" y1="{earth_center[1]:.2f}" '
            f'x2="{vx:.2f}" y2="{vy:.2f}" stroke="{col}" stroke-width="{sw * 0.9:.2f}" />'
        )

    elems.append(
        f'<polygon points="{_fmt_points(up_pts)}" stroke="{col}" '
        f'stroke-width="{sw * 0.75:.2f}" stroke-opacity="0.6" fill="none" />'
    )
    core_pts = _hex_points(cx, cy, R / math.sqrt(3.0), start_deg=-60.0)
    elems.append(
        f'<polygon points="{_fmt_points(core_pts)}" stroke="{col}" '
        f'stroke-width="{sw * 0.8:.2f}" stroke-opacity="0.75" fill="none" />'
    )

    for vx, vy in up_pts + [sun_center, earth_center]:
        elems.append(
            f'<circle cx="{vx:.2f}" cy="{vy:.2f}" r="{max(2.5, sw * 1.4):.2f}" '
            f'fill="{col}" stroke="none" />'
        )
    return elems


def _render_arbor_vitae(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `ArborVitae` (Kabbalistic Tree of Life: 10 Sephirot + Daath + 22 connecting paths)."""
    elems: list[str] = []
    R = layer.size
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color
    col_x = R * 0.52
    node_r = R * 0.125

    sephirot: dict[str, tuple[float, float]] = {
        "Kether": (cx, cy - R * 0.90),
        "Chokmah": (cx + col_x, cy - R * 0.62),
        "Binah": (cx - col_x, cy - R * 0.62),
        "Daath": (cx, cy - R * 0.42),
        "Chesed": (cx + col_x, cy - R * 0.16),
        "Geburah": (cx - col_x, cy - R * 0.16),
        "Tiphereth": (cx, cy + R * 0.08),
        "Netzach": (cx + col_x, cy + R * 0.36),
        "Hod": (cx - col_x, cy + R * 0.36),
        "Yesod": (cx, cy + R * 0.60),
        "Malkuth": (cx, cy + R * 0.90),
    }

    paths: list[tuple[str, str]] = [
        ("Kether", "Chokmah"),
        ("Kether", "Binah"),
        ("Kether", "Tiphereth"),
        ("Chokmah", "Binah"),
        ("Chokmah", "Tiphereth"),
        ("Chokmah", "Chesed"),
        ("Binah", "Tiphereth"),
        ("Binah", "Geburah"),
        ("Chesed", "Geburah"),
        ("Chesed", "Tiphereth"),
        ("Chesed", "Netzach"),
        ("Geburah", "Tiphereth"),
        ("Geburah", "Hod"),
        ("Tiphereth", "Netzach"),
        ("Tiphereth", "Yesod"),
        ("Tiphereth", "Hod"),
        ("Netzach", "Hod"),
        ("Netzach", "Yesod"),
        ("Netzach", "Malkuth"),
        ("Hod", "Yesod"),
        ("Hod", "Malkuth"),
        ("Yesod", "Malkuth"),
    ]

    for s_from, s_to in paths:
        x1, y1 = sephirot[s_from]
        x2, y2 = sephirot[s_to]
        elems.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{col}" stroke-width="{sw * 1.15:.2f}" stroke-opacity="0.75" />'
        )

    dx, dy = sephirot["Daath"]
    elems.append(
        f'<circle cx="{dx:.2f}" cy="{dy:.2f}" r="{node_r * 0.82:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 0.85:.2f}" stroke-dasharray="4 4" fill="none" />'
    )

    for name, (sx, sy) in sephirot.items():
        if name == "Daath":
            continue
        elems.append(
            f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="{node_r:.2f}" '
            f'stroke="{col}" stroke-width="{sw * 1.2:.2f}" fill="{fill}" />'
        )
        elems.append(
            f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="{node_r * 0.58:.2f}" '
            f'stroke="{col}" stroke-width="{sw * 0.7:.2f}" fill="none" />'
        )
    return elems


def _render_torus_sacer(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `TorusSacer` (Sacred Tube Torus vortex interference lattice)."""
    elems: list[str] = []
    order = max(1, min(6, int(layer.order)))
    num_rings = order * 12
    R_major = layer.size * 0.48
    r_minor = layer.size * 0.52
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color

    for k in range(num_rings):
        ang_deg = k * (360.0 / num_rings)
        ang_rad = math.radians(ang_deg)
        px = cx + R_major * math.cos(ang_rad)
        py = cy + R_major * math.sin(ang_rad)
        elems.append(
            f'<ellipse cx="{px:.2f}" cy="{py:.2f}" rx="{r_minor:.2f}" ry="{r_minor * 0.78:.2f}" '
            f'transform="rotate({ang_deg:.2f} {px:.2f} {py:.2f})" '
            f'stroke="{col}" stroke-width="{sw * 0.75:.2f}" fill="{fill}" />'
        )

    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{abs(r_minor - R_major) + 4.0:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.1:.2f}" fill="none" />'
    )
    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{R_major + r_minor:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.15:.2f}" fill="none" />'
    )
    return elems


def _render_vesica_piscis(layer: LayerConfig, cx: float, cy: float) -> list[str]:
    """Render `VesicaPiscis` (Twin overlapping circles, central mandorla, sqrt(3) rhombus, and Phi harmonics)."""
    elems: list[str] = []
    R = layer.size * 0.68
    sw = layer.stroke_width
    col = layer.color
    fill = layer.fill_color

    c_left = (cx - 0.5 * R, cy)
    c_right = (cx + 0.5 * R, cy)
    half_h = (math.sqrt(3.0) / 2.0) * R
    top_pt = (cx, cy - half_h)
    bot_pt = (cx, cy + half_h)

    elems.append(
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{1.5 * R:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.1:.2f}" fill="none" />'
    )

    elems.append(
        f'<circle cx="{c_left[0]:.2f}" cy="{c_left[1]:.2f}" r="{R:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.25:.2f}" fill="{fill}" />'
    )
    elems.append(
        f'<circle cx="{c_right[0]:.2f}" cy="{c_right[1]:.2f}" r="{R:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 1.25:.2f}" fill="{fill}" />'
    )

    elems.append(
        f'<path d="M {top_pt[0]:.2f} {top_pt[1]:.2f} '
        f'A {R:.2f} {R:.2f} 0 0 1 {bot_pt[0]:.2f} {bot_pt[1]:.2f} '
        f'A {R:.2f} {R:.2f} 0 0 1 {top_pt[0]:.2f} {top_pt[1]:.2f} Z" '
        f'stroke="{col}" stroke-width="{sw * 1.4:.2f}" fill="{fill}" />'
    )

    rhombus = [top_pt, c_right, bot_pt, c_left]
    elems.append(
        f'<polygon points="{_fmt_points(rhombus)}" stroke="{col}" '
        f'stroke-width="{sw * 0.85:.2f}" stroke-opacity="0.7" fill="none" />'
    )
    elems.append(
        f'<line x1="{top_pt[0]:.2f}" y1="{top_pt[1]:.2f}" x2="{bot_pt[0]:.2f}" y2="{bot_pt[1]:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 0.8:.2f}" stroke-dasharray="5 4" />'
    )
    elems.append(
        f'<line x1="{c_left[0]:.2f}" y1="{c_left[1]:.2f}" x2="{c_right[0]:.2f}" y2="{c_right[1]:.2f}" '
        f'stroke="{col}" stroke-width="{sw * 0.8:.2f}" stroke-dasharray="5 4" />'
    )

    for scale in (0.5, 0.5 / PHI, 0.5 * PHI):
        elems.append(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{R * scale:.2f}" '
            f'stroke="{col}" stroke-width="{sw * 0.75:.2f}" stroke-opacity="0.65" fill="none" />'
        )
    return elems


def render_shape_svg_elements(
    layer: LayerConfig,
    cx: float = 500.0,
    cy: float = 500.0,
) -> str:
    """Render a single `LayerConfig` into an SVG `<g id="stratum-N" ...>` group element."""
    if not layer.visible:
        return ""

    tx = cx + float(layer.offset_x)
    ty = cy + float(layer.offset_y)
    shape = layer.shape if layer.shape in SACRED_SHAPES else "FlosVitae"

    if shape == "FlosVitae":
        children = _render_flos_vitae(layer, tx, ty)
    elif shape == "SemenVitae":
        children = _render_semen_vitae(layer, tx, ty)
    elif shape == "CubusMetatronis":
        children = _render_cubus_metatronis(layer, tx, ty)
    elif shape == "SriYantra":
        children = _render_sri_yantra(layer, tx, ty)
    elif shape == "StellaOctangula":
        children = _render_stella_octangula(layer, tx, ty)
    elif shape == "ArborVitae":
        children = _render_arbor_vitae(layer, tx, ty)
    elif shape == "TorusSacer":
        children = _render_torus_sacer(layer, tx, ty)
    elif shape == "VesicaPiscis":
        children = _render_vesica_piscis(layer, tx, ty)
    else:
        children = _render_flos_vitae(layer, tx, ty)

    css_blend = BLEND_MODES.get(layer.blend_mode, "screen")
    filter_attr = ' filter="url(#sacred-glow)"' if layer.glow else ""
    transform_attr = f' transform="rotate({layer.rotation:.2f} {tx:.2f} {ty:.2f})"'
    safe_name = (
        layer.name.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )

    inner = "\n    ".join(children)
    return (
        f'  <g id="stratum-{layer.index}" '
        f'data-layer-name="{safe_name}" '
        f'data-shape="{shape}" '
        f'data-blend-mode="{layer.blend_mode}" '
        f'opacity="{layer.opacity:.3f}" '
        f'style="mix-blend-mode: {css_blend};"'
        f"{transform_attr}{filter_attr}>\n"
        f"    {inner}\n"
        f"  </g>"
    )


def render_scene_svg(
    layers: list[LayerConfig],
    width: int = 1000,
    height: int = 1000,
    bg_color: str = "#090b10",
    show_grid: bool = True,
) -> str:
    """Render a multi-layer sacred geometry composite scene into a complete standalone SVG string."""
    cx = width / 2.0
    cy = height / 2.0
    base_r = min(width, height) * 0.44

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "  <defs>",
        '    <radialGradient id="obsidian-bg" cx="50%" cy="50%" r="70%">',
        f'      <stop offset="0%" stop-color="{bg_color}" stop-opacity="1" />',
        '      <stop offset="100%" stop-color="#030407" stop-opacity="1" />',
        "    </radialGradient>",
        '    <filter id="sacred-glow" x="-25%" y="-25%" width="150%" height="150%">',
        '      <feGaussianBlur stdDeviation="2.4" result="blur" />',
        "      <feMerge>",
        '        <feMergeNode in="blur" />',
        '        <feMergeNode in="SourceGraphic" />',
        "      </feMerge>",
        "    </filter>",
        "  </defs>",
        f'  <rect id="fundus-tabulae" x="0" y="0" width="{width}" height="{height}" fill="{bg_color}" />',
        f'  <rect x="0" y="0" width="{width}" height="{height}" fill="url(#obsidian-bg)" opacity="0.85" />',
    ]

    if show_grid:
        phi_r1 = base_r
        phi_r2 = base_r / PHI
        phi_r3 = base_r / (PHI * PHI)
        phi_r4 = base_r / (PHI ** 3)
        grid_lines: list[str] = [
            '  <g id="craticula-aurea" opacity="0.22" stroke="#d4af37" stroke-width="0.75" fill="none">',
            f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{phi_r1:.2f}" stroke-dasharray="4 6" />',
            f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{phi_r2:.2f}" stroke-dasharray="3 5" />',
            f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{phi_r3:.2f}" stroke-dasharray="2 4" />',
            f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{phi_r4:.2f}" />',
        ]
        for k in range(6):
            ang = math.radians(k * 30.0)
            dx = (base_r * 1.08) * math.cos(ang)
            dy = (base_r * 1.08) * math.sin(ang)
            grid_lines.append(
                f'    <line x1="{cx - dx:.2f}" y1="{cy - dy:.2f}" '
                f'x2="{cx + dx:.2f}" y2="{cy + dy:.2f}" stroke-dasharray="3 6" />'
            )
        grid_lines.append("  </g>")
        lines.extend(grid_lines)

    for layer in layers:
        rendered = render_shape_svg_elements(layer, cx=cx, cy=cy)
        if rendered:
            lines.append(rendered)

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def generate_lcx_from_layers(
    layers: list[LayerConfig],
    bg_color: str = "#090b10",
    show_grid: bool = True,
) -> str:
    """Emit a 100% pure Latin case-ending binding `.lcx` script from a list of `LayerConfig` objects.

    Guaranteed to contain ZERO Python keywords in Latin or `NOTE:` lines, zero
    string literals, zero Arabic digits, and to pass `validate_geometria_program(..., strict_notes=True)`,
    `lint_workflow`, and `lint_program` with 0 errors and 0 warnings.
    """
    active_layers = layers if layers else [LayerConfig(index=1, name="Stratum I · FlosVitae")]
    bg_abl = _closest_color_ablative(bg_color)
    grid_lumen = "claro" if show_grid else "occulto"

    blend_to_tool = {
        "Additivus": "Fulgorem",
        "Multiplicatus": "Umbram",
        "Tegumentum": "Tegumentum",
        "Differentia": "Differentiam",
        "Normalis": "Pennicillum",
        "Superpositus": "Fulgorem",
    }

    blocks: list[str] = [
        f"Principio, Magister Fabro, per Regulam, craticulam fundamento colore {bg_abl} lumine {grid_lumen} delineet.\n"
        f"NOTE: At the beginning, the supervisor directs the builder via the straightedge rule to delineate the Golden Ratio grid onto the canvas foundation.",
    ]

    for idx, lyr in enumerate(active_layers[:6], start=1):
        ord_dative = INDEX_TO_DATIVE_ORDINAL.get(idx, "primo")
        acc_shape = CANONICAL_TO_ACCUSATIVE_SHAPE.get(lyr.shape, "florem")
        size_abl = _closest_size_ablative(lyr.size)
        order_abl = INDEX_TO_DATIVE_ORDINAL.get(max(1, min(6, int(round(lyr.order)))), "tertio")
        col_abl = _closest_color_ablative(lyr.color)
        stroke_abl = _closest_stroke_ablative(lyr.stroke_width)
        lumen_abl = _closest_opacity_ablative(lyr.opacity, lyr.visible)
        rot_abl = _closest_rotation_ablative(lyr.rotation)
        blend_tool = blend_to_tool.get(lyr.blend_mode, "Fulgorem")
        roman = _ROMAN_NUMERALS[(idx - 1) % len(_ROMAN_NUMERALS)]

        blocks.append(
            f"Faber, per Circinum, {acc_shape} strato {ord_dative} magnitudine {size_abl} ordine {order_abl} delineat.\n"
            f"NOTE: The builder delineates the {lyr.shape} accusative shape onto dative Layer {roman} via the compass tool."
        )
        blocks.append(
            f"Pictor, per {blend_tool}, strato {ord_dative} colore {col_abl} linea {stroke_abl} lumine {lumen_abl} pingit.\n"
            f"NOTE: The painter colors the chained {lyr.shape} shape onto dative Layer {roman} using pigment, stroke weight, plus luminous opacity."
        )
        blocks.append(
            f"Faber, per Rotationem, strato {ord_dative} angulo {rot_abl} vertit.\n"
            f"NOTE: The builder rotates the chained {lyr.shape} shape on dative Layer {roman} via the astrolabe rotator."
        )

    blocks.extend(
        [
            "Si machina deficiat, Faber iterum conetur, bis ad summum.\n"
            "NOTE: When geometric construction fails, the builder should attempt the operation again up to twice.",
            "Si bis non successerit, Faber errorem Magistro nuntiet.\n"
            "NOTE: When two attempts fail, the builder should report the error to the supervisor.",
            "Probator, per Probationem, strata ab erroribus purgat.\n"
            "NOTE: The tester purges the composite geometry layers of any mathematical anomalies via the verification tool.",
            "Et vidit Probator quod esset bonum.\n"
            "NOTE: The tester verified that the harmonic proportions across all layers stood sound.",
            "Scriba, per Sectionem, tabulam componit.\n"
            "NOTE: The writer composites the verified sacred geometry layers onto the visual canvas via the Golden Ratio divider.",
            "Scriba tabulam Magistro tradit.\n"
            "NOTE: The writer hands the completed sacred geometry canvas over to the supervisor.",
            "Magister opus probat, Amen.\n"
            "NOTE: The supervisor approves the completed sacred geometry artwork; Amen.",
        ]
    )

    return "\n\n".join(blocks) + "\n"


def run_geometria_workflow(
    workflow_path: Optional[Path] = None,
    source_text: Optional[str] = None,
    overrides: Optional[dict[str, Any]] = None,
    custom_layers: Optional[list[dict[str, Any]]] = None,
    output_svg_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Validate and execute a pure case-ending binding Lingua Codex sacred geometry workflow."""
    root = REPO_ROOT
    wf_path = Path(workflow_path) if workflow_path is not None else (root / "examples" / "geometria-sacra.lcx")
    source = source_text if source_text is not None else wf_path.read_text(encoding="utf-8")

    # 1. Validate pure case-ending binding grammar & zero Python keywords
    val_report = validate_geometria_program(source, strict_notes=False)
    if not val_report["valid"]:
        raise LinguaCodexError("\n".join(val_report["errors"]))

    wf_lint = lint_workflow(source)
    if not wf_lint["valid"]:
        raise LinguaCodexError(
            f"Error Grammaticae: {wf_lint['errors']} [Gloss: Workflow grammar validation failed: {wf_lint['errors']}]"
        )

    prog_lint = lint_program(source, strict_lexicon=True)
    if not prog_lint["valid"]:
        raise LinguaCodexError(
            f"Error Programmatis: {prog_lint['errors']} [Gloss: Strict program validation failed: {prog_lint['errors']}]"
        )

    bindings = val_report["bindings"]
    bound_layers, canvas_meta = build_layers_from_bindings(bindings)
    variables = extract_lcx_variables(source)

    if overrides:
        for k, v in overrides.items():
            if v is not None:
                variables[k] = v

    if custom_layers is not None:
        active_layers = build_layers_from_variables(variables, custom_layers=custom_layers)
    elif overrides:
        # Apply overrides onto the bound layers or rebuild if layer count was overridden
        if "strata" in overrides and int(overrides["strata"]) != len(bound_layers):
            active_layers = build_layers_from_variables(variables)
        else:
            active_layers = list(bound_layers)
            if active_layers:
                p = active_layers[0]
                if "forma" in overrides and overrides["forma"] in SACRED_SHAPES:
                    p.shape = str(overrides["forma"])
                if "color" in overrides:
                    p.color = str(overrides["color"])
                if "magnitudo" in overrides:
                    p.size = float(overrides["magnitudo"])
                if "crassitudo" in overrides:
                    p.stroke_width = float(overrides["crassitudo"])
                if "ordo" in overrides:
                    p.order = int(overrides["ordo"])
                if "rotatio" in overrides:
                    p.rotation = float(overrides["rotatio"])
                if "opacitas" in overrides:
                    p.opacity = _normalize_opacity(overrides["opacitas"])
                if "mixtura" in overrides and overrides["mixtura"] in BLEND_MODES:
                    p.blend_mode = str(overrides["mixtura"])
            if len(active_layers) > 1 and "secundus" in overrides:
                active_layers[1].color = str(overrides["secundus"])
    else:
        active_layers = list(bound_layers)

    bg_color = str(variables.get("fundus", canvas_meta.get("bg_color", "#090b10")))
    raw_grid = variables.get("craticula", canvas_meta.get("show_grid", True))
    if isinstance(raw_grid, str):
        show_grid = raw_grid.strip().lower() not in ("falsum", "false", "0", "no")
    else:
        show_grid = bool(raw_grid)

    state: dict[str, Any] = {
        "variables": variables,
        "bindings": [b.to_dict() for b in bindings],
        "layers": active_layers,
        "svg": "",
    }

    def _on_probator_purgat(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> list[LayerConfig]:
        purged: list[LayerConfig] = []
        for lyr in state["layers"]:
            if lyr.shape not in SACRED_SHAPES:
                lyr.shape = "FlosVitae"
            if lyr.blend_mode not in BLEND_MODES:
                lyr.blend_mode = "Additivus"
            lyr.size = max(20.0, min(600.0, float(lyr.size)))
            lyr.stroke_width = max(0.25, min(24.0, float(lyr.stroke_width)))
            lyr.order = max(1, min(6, int(lyr.order)))
            lyr.opacity = _normalize_opacity(lyr.opacity)
            purged.append(lyr)
        state["layers"] = purged
        ctx["purged_predicates"] = list(step.filter_predicates)
        return purged

    def _on_vidit_bonum(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> Any:
        if not state["layers"]:
            raise LinguaCodexError(
                "Error Probationis: Nullum stratum geometricum constructum est. "
                "[Gloss: Verification Error: No sacred geometry layers were constructed.]"
            )
        ctx["verified_bonum"] = True
        return state["layers"]

    def _on_render_svg(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> str:
        svg_str = render_scene_svg(
            state["layers"],
            width=1000,
            height=1000,
            bg_color=bg_color,
            show_grid=show_grid,
        )
        state["svg"] = svg_str
        ctx["rendered_svg_length"] = len(svg_str)
        if output_svg_path is not None:
            out_p = Path(output_svg_path)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(svg_str, encoding="utf-8")
            ctx["output_svg_path"] = str(out_p)
        return svg_str

    def _on_magister_probat(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> str:
        if not state["svg"]:
            _on_render_svg(step, payload, ctx)
        ctx["approved"] = True
        return state["svg"]

    handlers: dict[tuple[Optional[str], Optional[str]], Any] = {
        ("Probator", "purgat"): _on_probator_purgat,
        (None, "vidit"): _on_vidit_bonum,
        ("Scriba", "componit"): _on_render_svg,
        ("Scriba", "vestiat"): _on_render_svg,
        ("Scriba", "scribit"): _on_render_svg,
        ("Magister", "probat"): _on_magister_probat,
    }

    exec_res = execute_workflow(
        source,
        handlers=handlers,
        initial_payload=state["layers"],
        context={"workflow_path": str(wf_path)},
    )

    if not state["svg"]:
        _on_render_svg(ParseStep(line_number=1, latin=""), state["layers"], {})

    final_layers: list[LayerConfig] = state["layers"]
    final_svg: str = state["svg"]

    return {
        "valid": True,
        "variables": variables,
        "bindings": state["bindings"],
        "layers": [l.to_dict() for l in final_layers],
        "layer_objects": final_layers,
        "svg": final_svg,
        "execution": exec_res,
    }


def build_cli_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser for `geometria_sacra.py`."""
    parser = argparse.ArgumentParser(
        prog="geometria_sacra.py",
        description="Lingua Codex Sacred Geometry Engine — pure case-ending binding multi-layer SVG renderer.",
    )
    parser.add_argument(
        "--workflow",
        default=None,
        help="Path to the .lcx workflow file (default: examples/geometria-sacra.lcx).",
    )
    parser.add_argument(
        "--shape",
        choices=list(SACRED_SHAPES),
        default=None,
        help="Override primary sacred geometry shape (`forma`).",
    )
    parser.add_argument("--color", default=None, help="Override primary stroke color (`color`).")
    parser.add_argument("--secondary-color", default=None, help="Override secondary layer color (`secundus`).")
    parser.add_argument("--bg-color", default=None, help="Override canvas background color (`fundus`).")
    parser.add_argument("--size", type=float, default=None, help="Override base radius in pixels (`magnitudo`).")
    parser.add_argument("--stroke-width", type=float, default=None, help="Override stroke width (`crassitudo`).")
    parser.add_argument("--order", type=int, default=None, help="Override geometric recursion order (`ordo`).")
    parser.add_argument("--rotation", type=float, default=None, help="Override rotation in degrees (`rotatio`).")
    parser.add_argument("--opacity", type=float, default=None, help="Override layer opacity (`opacitas`).")
    parser.add_argument("--layers", type=int, default=None, help="Override active layer count (`strata`, 1..12).")
    parser.add_argument(
        "--blend-mode",
        choices=list(BLEND_MODES.keys()),
        default=None,
        help="Override layer blend mode (`mixtura`).",
    )
    parser.add_argument("--no-grid", action="store_true", help="Disable Golden Ratio construction grid (`craticula`).")
    parser.add_argument(
        "--output",
        default="geometria_sacra.svg",
        help="Output SVG file path (default: geometria_sacra.svg).",
    )
    parser.add_argument(
        "--emit-lcx",
        action="store_true",
        help="Print the generated pure case-ending binding Lingua Codex (.lcx) script for the active layers.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output execution report, case bindings, and layer configurations as JSON.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Entry point for the `geometria_sacra.py` CLI."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    parser = build_cli_parser()
    args = parser.parse_args(argv)

    overrides: dict[str, Any] = {}
    if args.shape is not None:
        overrides["forma"] = args.shape
    if args.color is not None:
        overrides["color"] = args.color
    if args.secondary_color is not None:
        overrides["secundus"] = args.secondary_color
    if args.bg_color is not None:
        overrides["fundus"] = args.bg_color
    if args.size is not None:
        overrides["magnitudo"] = args.size
    if args.stroke_width is not None:
        overrides["crassitudo"] = args.stroke_width
    if args.order is not None:
        overrides["ordo"] = args.order
    if args.rotation is not None:
        overrides["rotatio"] = args.rotation
    if args.opacity is not None:
        overrides["opacitas"] = args.opacity
    if args.layers is not None:
        overrides["strata"] = args.layers
    if args.blend_mode is not None:
        overrides["mixtura"] = args.blend_mode
    if args.no_grid:
        overrides["craticula"] = False

    wf_path = Path(args.workflow) if args.workflow else None
    out_path = Path(args.output) if args.output else None

    res = run_geometria_workflow(
        workflow_path=wf_path,
        overrides=overrides,
        output_svg_path=out_path,
    )

    if args.emit_lcx:
        bg = str(res["variables"].get("fundus", "#090b10"))
        grid_flag = bool(res["variables"].get("craticula", True))
        print(generate_lcx_from_layers(res["layer_objects"], bg_color=bg, show_grid=grid_flag).rstrip())
        return 0

    if args.json:
        payload = {
            "valid": res["valid"],
            "variables": res["variables"],
            "bindings": res["bindings"],
            "layers": res["layers"],
            "output_svg": str(out_path) if out_path else None,
            "svg_length": len(res["svg"]),
            "steps_executed": res["execution"]["steps_executed"],
            "final_accusative": res["execution"]["final_accusative"],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print("=" * 84)
    print("❦ GEOMETRIA SACRA — LINGUA CODEX CASE-ENDING BINDING SACRED GEOMETRY ENGINE")
    print("=" * 84)
    print(f"  Primary Shape (forma) : {res['variables'].get('forma')}")
    print(f"  Active Layers (strata): {len(res['layers'])}")
    for lyr in res["layers"]:
        print(
            f"    [{lyr['index']}] {lyr['name']:<28} | shape={lyr['shape']:<16} "
            f"| color={lyr['color']} | size={lyr['size']} | rot={lyr['rotation']}° | mode={lyr['blend_mode']}"
        )
    print(f"  Workflow Steps Run    : {res['execution']['steps_executed']} (final acc: {res['execution']['final_accusative']})")
    if out_path:
        print(f"  Rendered SVG Output   : {out_path} ({len(res['svg'])} bytes) †.")
    print("=" * 84)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
