"""Lingua Codex Parser, Linter, Mermaid Compiler, and Workflow Simulator.

Implements the core engine (`machina`) for parsing Classical and Vulgate Latin
agent workflows, tracking automatic accusative chaining, auditing adherence to
`AGENTS.md` and `.agents/rules/lingua-codex-style.md`, compiling to Mermaid
diagrams, and simulating multi-agent execution with historical rare punctuation
badges.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any, Optional

from . import lexicon as _lexicon
from .flector import resolve_token_identity
from .lexicon import (
    AGENTS,
    NOUNS,
    PARTICLES,
    RARE_PUNCTUATION,
    TOOLS,
    VERBS,
    classify_token,
)

_SCOPE_MODIFIERS: set[str] = {"suam", "suum", "sua", "suo", "suis", "eius"}
_DISTRIBUTIVE_MARKERS: set[str] = {"singulos", "singulas", "singula", "singulis"}
_SEPARATION_PREPS: set[str] = {"ab", "a", "de", "ex", "e"}
_RETRY_KEYWORDS: set[str] = {"iterum", "conetur", "conatur", "bis", "ter"}
_VULGATE_PARTICLES: set[str] = {
    "in",
    "principio",
    "hoc",
    "facto",
    "amen",
    "et",
    "quod",
    "bonum",
    "bona",
    "bonus",
    "tunc",
    "sin",
    "autem",
    "vespere",
    "mane",
    "dies",
    "unus",
    "secundus",
    "tertius",
    "amplificatum",
    "amplificata",
    "amplificatus",
    "ordine",
    "tria",
}


def _enrich_token_classification(word: str) -> dict[str, Any]:
    """Classify a token via `lexicon.classify_token`, enriched with `Flector` morphology."""
    base = dict(classify_token(word))
    clean = word.strip().strip(".,;:!?()[]{}\"'")
    low = clean.lower()

    if low in _VULGATE_PARTICLES and base.get("category") in ("unknown", "noun", "verb"):
        if low in {"in", "hoc", "facto", "amen", "et", "quod", "tunc", "sin", "autem", "vespere", "mane", "unus", "tria", "ordine", "amplificatum", "bonum"}:
            return {
                "token": word,
                "category": "particle",
                "case": "ablative" if low in {"principio", "facto", "hoc", "ordine", "vespere", "mane"} else None,
                "mood": None,
                "canonical": low,
                "meaning": f"Vulgate particle/modifier ({clean})",
                "coined": False,
            }

    # Use Flector's exact lemma resolution if lexicon fell back to suffix heuristics or unknown
    meaning_str = str(base.get("meaning", ""))
    used_heuristic = (
        base.get("category") == "unknown"
        or meaning_str.startswith(("subjunctive verb (", "indicative verb (", "accusative noun (", "dative noun (", "genitive noun (", "unclassified token ("))
    )
    if used_heuristic:
        ident = resolve_token_identity(clean)
        if ident:
            if ident.get("pos") == "verb":
                return {
                    "token": word,
                    "category": "verb",
                    "case": None,
                    "mood": ident.get("mood", "indicative"),
                    "canonical": ident.get("lemma", low),
                    "meaning": f"verb ({ident.get('lemma', low)})",
                    "coined": bool(base.get("coined", False)),
                }
            if ident.get("pos") == "noun":
                return {
                    "token": word,
                    "category": "noun",
                    "case": ident.get("case", "accusative"),
                    "mood": None,
                    "canonical": ident.get("lemma", low),
                    "meaning": f"noun ({ident.get('lemma', low)})",
                    "coined": bool(base.get("coined", False)),
                }
    return base


def _find_punctuation_badge(name: str) -> dict[str, str]:
    """Look up a punctuation badge by name from RARE_PUNCTUATION with a safe fallback."""
    target = name.lower().strip()
    for entry in RARE_PUNCTUATION:
        if str(entry.get("name", "")).lower().strip() == target:
            return dict(entry)

    defaults: dict[str, dict[str, str]] = {
        "interrobang": {
            "name": "Interrobang",
            "symbol": "‽",
            "origin": "Invented by Martin K. Speckter in New York, 1962.",
            "meaning": "A combination of a question mark and exclamation point, used to express surprise or disbelief.",
            "lingua_codex_use": "Annotates failure reporting and exhausted retry escalations (errorem Magistro nuntiet).",
        },
        "doubt point": {
            "name": "Doubt Point",
            "symbol": "↯.",
            "origin": "Invented by Hervé Bazin in France, 1966.",
            "meaning": "Should be used by writers after a sentence to signify a skeptical or confused tone.",
            "lingua_codex_use": "Annotates Subjunctive mood conditional guards and retry clauses (Si res non succedat).",
        },
        "authority mark": {
            "name": "Authority Mark",
            "symbol": "ꜛ.",
            "origin": "Invented by Hervé Bazin in France, 1966.",
            "meaning": "Meant to indicate seriousness, conviction, or expertise in an order.",
            "lingua_codex_use": "Annotates Imperative commands and Subjunctive supervisor delegations.",
        },
        "certitude point": {
            "name": "Certitude Point",
            "symbol": "†.",
            "origin": "Invented by Hervé Bazin in France, 1966.",
            "meaning": "Used to show that the writer is absolutely positive that something is true.",
            "lingua_codex_use": "Annotates Indicative mood statements representing verified, completed actions to be logged.",
        },
        "hedera": {
            "name": "Hedera",
            "symbol": "❦",
            "origin": "Classical antiquity; name is Latin for 'ivy'.",
            "meaning": "An inline character historically used to separate paragraphs; now mostly used ornamentally.",
            "lingua_codex_use": "Separates multi-agent delegation phases and section breaks in Lingua Codex scripts.",
        },
    }
    return dict(defaults.get(target, defaults["hedera"]))


def select_punctuation_badge(
    mood: str,
    is_conditional: bool,
    is_error_report: bool,
    dative_recipient: Optional[str] = None,
) -> dict[str, str]:
    """Select the canonical historical punctuation badge for a workflow step."""
    if is_error_report:
        return _find_punctuation_badge("Interrobang")
    if is_conditional:
        return _find_punctuation_badge("Doubt Point")
    if mood in ("imperative", "subjunctive") or (dative_recipient is not None and mood != "indicative"):
        return _find_punctuation_badge("Authority Mark")
    if mood == "indicative":
        return _find_punctuation_badge("Certitude Point")
    return _find_punctuation_badge("Hedera")


@dataclass
class ParseStep:
    """Represents a single parsed step in a Lingua Codex workflow."""

    line_number: int
    latin: str
    note: Optional[str] = None
    nominative_agent: Optional[str] = None
    dative_recipient: Optional[str] = None
    ablative_tool: Optional[str] = None
    genitive_scope: Optional[str] = None
    accusative_object: Optional[str] = None
    chained_input: Optional[str] = None
    verb: Optional[str] = None
    mood: str = "unknown"
    is_conditional: bool = False
    is_error_report: bool = False
    has_retry: bool = False
    is_distributive: bool = False
    filter_predicates: list[str] = field(default_factory=list)
    genitive_qualifiers: dict[str, str] = field(default_factory=dict)
    coined_words: list[str] = field(default_factory=list)
    punctuation_badge: dict[str, Any] = field(default_factory=dict)
    tokens: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize this ParseStep to a plain dictionary."""
        return asdict(self)


def _extract_word_tokens(latin_line: str) -> list[str]:
    """Extract ordered word tokens from a Latin line, stripping punctuation."""
    words: list[str] = []
    for raw in latin_line.strip().split():
        clean = raw.strip(".,;:!?()[]{}\"'")
        if clean:
            words.append(clean)
    return words


def _extract_coined_from_note(note: Optional[str], words: list[str]) -> list[str]:
    """Detect words explicitly documented as coined in the NOTE line."""
    if not note:
        return []
    found: list[str] = []
    note_lower = note.lower()
    if "coined" not in note_lower:
        return []

    for match in re.finditer(r"\b([A-Za-z]+)\s+is\s+coined\b", note):
        candidate = match.group(1)
        for word in words:
            if word.lower() == candidate.lower() and word not in found:
                found.append(word)

    for word in words:
        if re.search(rf"\b{re.escape(word)}\b", note, flags=re.IGNORECASE):
            pattern = rf"\b{re.escape(word)}\b[^.;)]*\bcoined\b"
            if re.search(pattern, note, flags=re.IGNORECASE) and word not in found:
                found.append(word)
    return found


def _canonical_agent_name(agent_surface: Optional[str]) -> Optional[str]:
    """Return the canonical nominative name for an inflected agent surface form."""
    if not agent_surface:
        return None
    if agent_surface in AGENTS:
        return str(AGENTS[agent_surface]["canonical"])
    for key, entry in AGENTS.items():
        if key.lower() == agent_surface.lower():
            return str(entry["canonical"])
    return agent_surface


def _is_vulgate_formula(lower_words: list[str]) -> Optional[str]:
    """Identify special Vulgate formula lines."""
    joined = " ".join(lower_words)
    if lower_words and lower_words[0] == "fiat" and ("facta" in lower_words or "factum" in lower_words or "factus" in lower_words):
        return "fiat_ack"
    if "vidit" in lower_words and "quod" in lower_words and "esset" in lower_words:
        return "vidit_bonum"
    if "vespere" in lower_words and "mane" in lower_words and "dies" in lower_words:
        return "dies_marker"
    if joined == "amen":
        return "amen_only"
    return None


def _parse_single_step(
    line_number: int,
    latin: str,
    note: Optional[str],
    main_chain_acc: Optional[str],
    last_any_acc: Optional[str],
    last_actor: Optional[str],
) -> ParseStep:
    """Parse one Latin line and its paired NOTE into a ParseStep."""
    words = _extract_word_tokens(latin)
    classified: list[dict[str, Any]] = [_enrich_token_classification(w) for w in words]
    lower_words = [w.lower() for w in words]
    formula_type = _is_vulgate_formula(lower_words)

    # 1. Detect conditional and error-reporting semantics
    is_conditional = bool(
        (lower_words and lower_words[0] == "si")
        or "si" in lower_words
        or ("iterum" in lower_words and ("conetur" in lower_words or "conatur" in lower_words))
    )
    is_error_report = bool(
        "errorem" in lower_words
        or (
            any(
                str(t.get("canonical", "")).lower() == "error"
                and t.get("case") == "accusative"
                for t in classified
            )
            and any(lw in {"nuntiet", "nuntiat", "nuntia"} for lw in lower_words)
        )
    )
    # A line may carry BOTH a retry and an error escalation, e.g.
    # `Si res non succedat, tunc Explorator iterum conetur, sin autem errorem Magistro nuntiet.`
    has_retry = bool(
        is_conditional
        and ("iterum" in lower_words or "conetur" in lower_words or "conatur" in lower_words)
    )
    is_distributive = any(lw in _DISTRIBUTIVE_MARKERS for lw in lower_words)

    # 2. Identify indices consumed by prepositional phrases:
    #    `per <Tool> [suam]`, `ad <Noun>`, `ab/de/ex <Ablative> [et/aut <Ablative>]`, `In principio`, `Hoc facto`
    per_tool_indices: set[int] = set()
    ad_phrase_indices: set[int] = set()
    filter_predicates: list[str] = []
    ablative_tool: Optional[str] = None
    genitive_scope: Optional[str] = None

    if len(lower_words) >= 2 and lower_words[0] == "in" and lower_words[1] == "principio":
        ad_phrase_indices.update({0, 1})
    if len(lower_words) >= 2 and lower_words[0] == "hoc" and lower_words[1] == "facto":
        ad_phrase_indices.update({0, 1})

    for idx, lw in enumerate(lower_words):
        if lw == "per" and idx + 1 < len(words):
            if lower_words[idx + 1] in _DISTRIBUTIVE_MARKERS:
                ad_phrase_indices.update({idx, idx + 1})
                continue
            ablative_tool = words[idx + 1]
            per_tool_indices.add(idx + 1)
            if idx + 2 < len(words) and lower_words[idx + 2] in _SCOPE_MODIFIERS:
                genitive_scope = words[idx + 2]
                per_tool_indices.add(idx + 2)
        elif lw == "ad" and idx + 1 < len(words):
            ad_phrase_indices.add(idx + 1)
        elif lw in _SEPARATION_PREPS and idx + 1 < len(words):
            ad_phrase_indices.add(idx)
            j = idx + 1
            while j < len(words):
                jw = lower_words[j]
                if jw in {"et", "aut"}:
                    ad_phrase_indices.add(j)
                    j += 1
                    continue
                jtok = classified[j]
                if jtok.get("category") == "verb" or jtok.get("category") == "agent":
                    break
                if jtok.get("case") in ("ablative", "accusative") or jtok.get("category") in ("noun", "unknown"):
                    filter_predicates.append(words[j])
                    ad_phrase_indices.add(j)
                    j += 1
                    if j < len(words) and lower_words[j] in {"et", "aut"}:
                        continue
                break
        elif lw in _DISTRIBUTIVE_MARKERS:
            ad_phrase_indices.add(idx)

    # Detect genitive schema qualifiers on data nouns (including nested chains,
    # e.g. `libros textuum`, `librum relationis`, `libros textuum relationis`)
    genitive_qualifiers: dict[str, str] = {}
    for idx, tok in enumerate(classified):
        if idx in per_tool_indices or idx in ad_phrase_indices:
            continue
        if tok.get("case") == "genitive" and tok.get("category") != "agent":
            if (
                idx > 0
                and classified[idx - 1].get("category") in ("noun", "tool", "unknown")
                and classified[idx - 1].get("case") == "accusative"
            ):
                chain = [words[idx]]
                ad_phrase_indices.add(idx)
                j = idx + 1
                while (
                    j < len(classified)
                    and j not in per_tool_indices
                    and j not in ad_phrase_indices
                    and classified[j].get("case") == "genitive"
                    and classified[j].get("category") != "agent"
                ):
                    chain.append(words[j])
                    ad_phrase_indices.add(j)
                    j += 1
                genitive_qualifiers[words[idx - 1]] = " ".join(chain)

    if ablative_tool is None:
        for idx, tok in enumerate(classified):
            if idx in ad_phrase_indices:
                continue
            if tok.get("category") == "tool" or (tok.get("case") == "ablative" and tok.get("category") not in ("agent", "particle")):
                ablative_tool = words[idx]
                per_tool_indices.add(idx)
                break

    if genitive_scope is None:
        for idx, tok in enumerate(classified):
            lw = lower_words[idx]
            if lw in _SCOPE_MODIFIERS or tok.get("case") == "genitive":
                genitive_scope = words[idx]
                break

    # 3. Identify Nominative Agent and Dative Recipient
    nominative_agent: Optional[str] = None
    dative_recipient: Optional[str] = None

    for idx, tok in enumerate(classified):
        if tok.get("category") == "agent":
            if tok.get("case") == "nominative" and nominative_agent is None:
                nominative_agent = words[idx]
            elif tok.get("case") == "dative" and dative_recipient is None:
                dative_recipient = words[idx]

    if dative_recipient is None:
        for idx, tok in enumerate(classified):
            if idx not in per_tool_indices and idx not in ad_phrase_indices and tok.get("case") == "dative":
                dative_recipient = words[idx]
                break

    if nominative_agent is None:
        if formula_type == "fiat_ack":
            nominative_agent = last_actor or (words[1] if len(words) > 1 else "Faber")
        elif is_conditional and last_actor is not None:
            nominative_agent = last_actor
        else:
            for idx, tok in enumerate(classified):
                if tok.get("case") == "nominative" and lower_words[idx] not in {"res", "machina", "probatio", "tabula", "dies", "unus"}:
                    nominative_agent = words[idx]
                    break

    # 4. Identify Verb and Mood
    verb_tokens: list[tuple[int, str, dict[str, Any]]] = [
        (idx, words[idx], tok)
        for idx, tok in enumerate(classified)
        if tok.get("category") == "verb"
    ]
    verb: Optional[str] = None
    mood: str = "unknown"

    if formula_type == "fiat_ack":
        verb = "facta est" if "facta" in lower_words else ("factum est" if "factum" in lower_words else "fiat")
        mood = "indicative"
    elif formula_type == "vidit_bonum":
        verb = "vidit"
        mood = "indicative"
    elif formula_type == "dies_marker":
        verb = "factum est"
        mood = "indicative"
    elif formula_type == "amen_only":
        verb = "Amen"
        mood = "indicative"
    elif verb_tokens:
        _, verb, main_verb_tok = verb_tokens[-1]
        mood = str(main_verb_tok.get("mood") or "unknown")

    # 5. Identify Accusative Object and Automatic Accusative Chaining
    if "errorem" in lower_words and last_any_acc == "errorem":
        chained_input = last_any_acc
    else:
        chained_input = main_chain_acc if main_chain_acc is not None else last_any_acc

    acc_candidates: list[tuple[int, str]] = []
    for idx, tok in enumerate(classified):
        if idx in per_tool_indices or idx in ad_phrase_indices:
            continue
        if lower_words[idx] in _SCOPE_MODIFIERS or lower_words[idx] in _VULGATE_PARTICLES:
            continue
        if tok.get("case") == "accusative" and tok.get("category") in ("noun", "tool", "unknown"):
            acc_candidates.append((idx, words[idx]))

    accusative_object: Optional[str] = None
    if formula_type == "fiat_ack" and len(words) > 1:
        # E.g. `Fiat machina, et facta est machina.` -> chains `"machinam"`
        noun_w = words[1]
        accusative_object = "machinam" if noun_w.lower() == "machina" else noun_w
    elif acc_candidates:
        # Check for `<acc_in> in <acc_out>` transformation
        in_targets: list[str] = []
        for idx, word in acc_candidates:
            if idx > 0 and lower_words[idx - 1] == "in":
                in_targets.append(word)
        if in_targets:
            accusative_object = in_targets[0]
        elif not (step_is_cond_with_else := (is_conditional and "sin" in lower_words and "errorem" in lower_words)):
            accusative_object = acc_candidates[-1][1]
        else:
            # In `Si res non succedat, tunc Explorator iterum conetur, sin autem errorem Magistro nuntiet.`
            accusative_object = "errorem"

    # 6. Collect coined words (from lexicon + NOTE documentation)
    coined_words: list[str] = []
    for idx, tok in enumerate(classified):
        if tok.get("coined") and words[idx] not in coined_words:
            coined_words.append(words[idx])
    for note_coined in _extract_coined_from_note(note, words):
        if note_coined not in coined_words:
            coined_words.append(note_coined)

    # 7. Select historical punctuation badge
    punctuation_badge = select_punctuation_badge(
        mood=mood,
        is_conditional=is_conditional,
        is_error_report=is_error_report and not ("tunc" in lower_words and "sin" in lower_words),
        dative_recipient=dative_recipient,
    )

    return ParseStep(
        line_number=line_number,
        latin=latin.strip(),
        note=note,
        nominative_agent=nominative_agent,
        dative_recipient=dative_recipient,
        ablative_tool=ablative_tool,
        genitive_scope=genitive_scope,
        accusative_object=accusative_object,
        chained_input=chained_input,
        verb=verb,
        mood=mood,
        is_conditional=is_conditional,
        is_error_report=is_error_report,
        has_retry=has_retry,
        is_distributive=is_distributive,
        filter_predicates=filter_predicates,
        genitive_qualifiers=genitive_qualifiers,
        coined_words=coined_words,
        punctuation_badge=punctuation_badge,
        tokens=classified,
    )


def _is_ignorable_markdown_line(stripped: str) -> bool:
    """Return True if a line is markdown formatting rather than a Latin workflow line."""
    if not stripped:
        return True
    if stripped.startswith(("#", "```", "---", "<!--", ">", "|")):
        return True
    return False


def parse_workflow(text: str) -> list[ParseStep]:
    """Parse `.lcx` or `.md` content containing Lingua Codex lines and `NOTE:` lines.

    Tracks Automatic Accusative Chaining: the `accusative_object` of step N
    automatically passes forward as `chained_input` to step N+1.
    """
    raw_lines = text.splitlines()
    steps: list[ParseStep] = []

    main_chain_acc: Optional[str] = None
    last_any_acc: Optional[str] = None
    last_actor: Optional[str] = None

    idx = 0
    total = len(raw_lines)
    while idx < total:
        line = raw_lines[idx]
        stripped = line.strip()

        if _is_ignorable_markdown_line(stripped):
            idx += 1
            continue

        if stripped.upper().startswith("NOTE:"):
            idx += 1
            continue

        latin_line_num = idx + 1
        latin_text = stripped
        note_text: Optional[str] = None

        if idx + 1 < total:
            next_stripped = raw_lines[idx + 1].strip()
            if next_stripped.upper().startswith("NOTE:"):
                note_text = next_stripped[5:].strip()
                idx += 2
            else:
                idx += 1
        else:
            idx += 1

        step = _parse_single_step(
            line_number=latin_line_num,
            latin=latin_text,
            note=note_text,
            main_chain_acc=main_chain_acc,
            last_any_acc=last_any_acc,
            last_actor=last_actor,
        )
        steps.append(step)

        if step.accusative_object is not None:
            last_any_acc = step.accusative_object
            if not (step.is_conditional and step.is_error_report):
                main_chain_acc = step.accusative_object

        if step.nominative_agent is not None:
            last_actor = step.nominative_agent

    return steps


def lint_workflow(text: str) -> dict[str, Any]:
    """Validate a Lingua Codex workflow against all grammar and style rules in AGENTS.md."""
    errors: list[str] = []
    warnings: list[str] = []

    raw_lines = text.splitlines()

    prev_was_latin = False
    for idx, raw in enumerate(raw_lines):
        stripped = raw.strip()
        if _is_ignorable_markdown_line(stripped):
            prev_was_latin = False
            continue
        if stripped.upper().startswith("NOTE:"):
            if not stripped.startswith("NOTE:"):
                warnings.append(
                    f"Line {idx + 1}: Style Rule — NOTE prefix should be uppercase 'NOTE:'."
                )
            if not prev_was_latin:
                errors.append(
                    f"Line {idx + 1}: Human Audit Rule — Orphan 'NOTE:' line without an immediately preceding Latin line."
                )
            note_body = stripped[5:].strip()
            if not note_body:
                errors.append(
                    f"Line {idx + 1}: Human Audit Rule — 'NOTE:' line must contain a plain-English explanation."
                )
            prev_was_latin = False
        else:
            prev_was_latin = True

    steps = parse_workflow(text)

    if not steps:
        errors.append("Workflow contains no Lingua Codex Latin lines.")

    for step in steps:
        lower_words = [w.lower() for w in _extract_word_tokens(step.latin)]
        formula_type = _is_vulgate_formula(lower_words)

        # Rule (a): Human Audit Rule
        if step.note is None:
            errors.append(
                f"Line {step.line_number}: Human Audit Rule — Latin line '{step.latin}' MUST be immediately followed by a 'NOTE:' line."
            )

        # Rule (b): Sentence Simplicity Rule
        verb_tokens = [t for t in step.tokens if t.get("category") == "verb"]
        max_verbs = 3 if (step.is_conditional and "sin" in lower_words) else (2 if step.is_conditional else 1)

        if formula_type is None:
            if len(verb_tokens) == 0 and step.verb is None:
                errors.append(
                    f"Line {step.line_number}: Sentence Simplicity Rule — No recognizable Latin verb found in '{step.latin}'."
                )
            elif len(verb_tokens) > max_verbs:
                verb_list = ", ".join(str(t.get("token")) for t in verb_tokens)
                warnings.append(
                    f"Line {step.line_number}: Sentence Simplicity Rule — Prefer one verb per clause (found {len(verb_tokens)}: {verb_list})."
                )

            if step.nominative_agent is None and step.mood != "imperative":
                errors.append(
                    f"Line {step.line_number}: Sentence Simplicity Rule — Missing nominative acting agent in '{step.latin}'."
                )

        # Rule (c): Mood & Case Consistency
        if step.is_conditional and step.mood != "subjunctive":
            errors.append(
                f"Line {step.line_number}: Mood Consistency Rule — Conditional 'Si ...' clause must use the subjunctive mood (found '{step.mood}' on verb '{step.verb}')."
            )

        if step.is_error_report and step.mood != "subjunctive":
            errors.append(
                f"Line {step.line_number}: Mood Consistency Rule — Error report ('errorem') must use the subjunctive mood (found '{step.mood}' on verb '{step.verb}')."
            )

        is_supervisor_delegation = (
            _canonical_agent_name(step.nominative_agent) == "Magister"
            and step.dative_recipient is not None
        )
        if is_supervisor_delegation and step.mood not in ("subjunctive", "imperative"):
            errors.append(
                f"Line {step.line_number}: Mood Consistency Rule — Delegated request from Magister to '{step.dative_recipient}' should use the subjunctive mood (found '{step.mood}' on verb '{step.verb}')."
            )

        has_non_distributive_per = any(
            lw == "per"
            and not (i + 1 < len(lower_words) and lower_words[i + 1] in _DISTRIBUTIVE_MARKERS)
            for i, lw in enumerate(lower_words)
        )
        if has_non_distributive_per and step.ablative_tool is None:
            errors.append(
                f"Line {step.line_number}: Case Consistency Rule — Preposition 'per' must be followed by a tool."
            )

        # Rule (e): Coined Word Audit
        lexicon_coined = [str(t.get("token")) for t in step.tokens if t.get("coined")]
        if lexicon_coined and step.note is not None:
            note_lower = step.note.lower()
            if "coined" not in note_lower:
                coined_str = ", ".join(lexicon_coined)
                warnings.append(
                    f"Line {step.line_number}: Coined Word Audit — Coined Latin word(s) [{coined_str}] should be documented as coined in the NOTE line."
                )

    # Rule (d): Explicit Failure Path Check
    tools_used = [s.ablative_tool for s in steps if s.ablative_tool is not None]
    has_failure_path = any(s.is_conditional or s.is_error_report for s in steps)
    if tools_used and not has_failure_path:
        unique_tools = ", ".join(dict.fromkeys(tools_used))
        warnings.append(
            f"Explicit Failure Path Check: Workflow invokes external tool(s) ({unique_tools}) but defines no subjunctive 'Si ...' failure or error-reporting path."
        )

    mood_counts: dict[str, int] = {
        "indicative": 0,
        "subjunctive": 0,
        "imperative": 0,
        "unknown": 0,
    }
    for s in steps:
        mood_counts[s.mood if s.mood in mood_counts else "unknown"] += 1

    unique_agents = sorted(
        {
            c
            for s in steps
            for c in (
                _canonical_agent_name(s.nominative_agent),
                _canonical_agent_name(s.dative_recipient),
            )
            if c is not None
        }
    )
    unique_tools_list = sorted({s.ablative_tool for s in steps if s.ablative_tool})
    all_coined = sorted({w for s in steps for w in s.coined_words})

    stats: dict[str, Any] = {
        "total_steps": len(steps),
        "noted_steps": sum(1 for s in steps if s.note is not None),
        "agents": unique_agents,
        "tools": unique_tools_list,
        "mood_counts": mood_counts,
        "chained_steps": sum(1 for s in steps if s.chained_input is not None),
        "conditional_steps": sum(1 for s in steps if s.is_conditional),
        "error_report_steps": sum(1 for s in steps if s.is_error_report),
        "coined_words": all_coined,
    }

    # Rule (f): Unified Lintor + Flector structural, case, mood, block, and type rules
    diagnostics: list[dict[str, Any]] = []
    try:
        from .lintor import lint_program as _lint_program

        lintor_res = _lint_program(text, strict_lexicon=False, require_notes=True)
        diagnostics = list(lintor_res.get("diagnostics", []))
        for diag in diagnostics:
            if diag.get("severity") != "error":
                continue
            rule = diag.get("rule", "")
            msg = str(diag.get("message", ""))
            # Merge any structural, case, mood, block, variable, or type errors not already recorded
            if rule in ("wrong_case", "unclosed_block", "undefined_name", "type_mismatch", "unknown_word"):
                if msg not in errors:
                    errors.append(msg)
            elif rule == "wrong_mood":
                line_prefix = f"Line {diag.get('line')}:"
                if not any(e.startswith(line_prefix) and "Mood Consistency Rule" in e for e in errors):
                    errors.append(f"{line_prefix} Mood Consistency Rule — {msg[len(line_prefix):].strip()}")
    except Exception:
        pass

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "diagnostics": diagnostics,
        "stats": stats,
        "steps": steps,
    }


def compile_to_mermaid(
    steps: list[ParseStep], diagram_type: str = "sequence"
) -> str:
    """Compile parsed Lingua Codex workflow steps into a Mermaid diagram."""
    mode = diagram_type.strip().lower()
    if mode not in ("sequence", "flowchart"):
        raise ValueError(
            f"Unsupported diagram_type '{diagram_type}'. Expected 'sequence' or 'flowchart'."
        )

    if mode == "sequence":
        lines: list[str] = ["sequenceDiagram", "    autonumber"]

        participants: list[str] = []
        for step in steps:
            for candidate in (
                _canonical_agent_name(step.nominative_agent),
                _canonical_agent_name(step.dative_recipient),
            ):
                if candidate and candidate not in participants:
                    participants.append(candidate)

        for p in participants:
            role_desc = AGENTS.get(p, {}).get("role", "agent")
            lines.append(f"    participant {p} as {p} ({role_desc})")

        for step in steps:
            actor = _canonical_agent_name(step.nominative_agent) or "Agent"
            recipient = _canonical_agent_name(step.dative_recipient)
            badge = step.punctuation_badge.get("symbol", "")
            tool_part = f"per {step.ablative_tool} " if step.ablative_tool else ""
            if (
                step.chained_input
                and step.accusative_object
                and step.chained_input != step.accusative_object
            ):
                payload = f"{step.chained_input} -> {step.accusative_object}"
            else:
                payload = step.accusative_object or step.chained_input or ""
            payload_part = f"({payload}) " if payload else ""
            action_label = f"{tool_part}{step.verb or 'agit'} {payload_part}[{step.mood}] {badge}".strip()

            if step.is_conditional:
                if step.has_retry:
                    lines.append(f"    loop Si non succedat / Retry (Line {step.line_number})")
                    lines.append(f"        {actor}->>{actor}: {action_label}")
                    lines.append("    end")
                if step.is_error_report:
                    target = recipient or "Magister"
                    label = "Sin autem / failure" if step.has_retry else "Si failure"
                    lines.append(f"    alt {label} (Line {step.line_number})")
                    lines.append(f"        {actor}-->>{target}: {action_label}")
                    lines.append("    end")
            elif recipient:
                arrow = "-->>" if step.mood == "indicative" else "->>"
                lines.append(f"    {actor}{arrow}{recipient}: {action_label}")
            else:
                lines.append(f"    {actor}->>{actor}: {action_label}")

        return "\n".join(lines)

    lines = ["flowchart TD"]
    prev_main_node: Optional[str] = None
    last_action_node: Optional[str] = None

    for idx, step in enumerate(steps, start=1):
        node_id = f"S{idx}"
        actor = _canonical_agent_name(step.nominative_agent) or "Agent"
        recipient = _canonical_agent_name(step.dative_recipient)
        badge = step.punctuation_badge.get("symbol", "")
        header = f"{actor} -> {recipient}" if recipient else actor
        tool_str = f" | per {step.ablative_tool}" if step.ablative_tool else ""
        obj_str = f" | {step.accusative_object}" if step.accusative_object else ""
        verb_str = step.verb or "agit"
        label = f"Step {idx}: {header}{tool_str} | {verb_str}{obj_str} [{step.mood}] {badge}"
        safe_label = label.replace('"', "'")

        if step.is_conditional:
            lines.append(f'    {node_id}{{"{safe_label}"}}')
        elif step.mood == "indicative":
            lines.append(f'    {node_id}(["{safe_label}"])')
        else:
            lines.append(f'    {node_id}["{safe_label}"]')

        if step.is_conditional:
            source_node = last_action_node or prev_main_node
            if source_node:
                if step.has_retry and step.is_error_report:
                    branch_type = "Si retry, sin autem error"
                elif step.is_error_report:
                    branch_type = "Si error"
                else:
                    branch_type = "Si retry"
                lines.append(f'    {source_node} -.->|"{branch_type}"| {node_id}')
            last_action_node = node_id
        else:
            if prev_main_node:
                if step.chained_input:
                    lines.append(
                        f'    {prev_main_node} -->|"acc: {step.chained_input}"| {node_id}'
                    )
                else:
                    lines.append(f"    {prev_main_node} --> {node_id}")
            prev_main_node = node_id
            last_action_node = node_id

    return "\n".join(lines)


def simulate_workflow(steps: list[ParseStep]) -> list[dict[str, Any]]:
    """Simulate execution of a parsed Lingua Codex workflow."""
    asterism = _find_punctuation_badge("Asterism")
    sarcmark = _find_punctuation_badge("Sarcmark")
    friendly_period = _find_punctuation_badge("Friendly Period")
    love_point = _find_punctuation_badge("Love Point")
    acclamation_point = _find_punctuation_badge("Acclamation Point")

    trace: list[dict[str, Any]] = []

    for idx, step in enumerate(steps, start=1):
        actor = _canonical_agent_name(step.nominative_agent) or "UnknownAgent"
        recipient = _canonical_agent_name(step.dative_recipient)
        badge = step.punctuation_badge or select_punctuation_badge(
            step.mood, step.is_conditional, step.is_error_report, step.dative_recipient
        )
        badge_symbol = str(badge.get("symbol", "❦"))
        badge_name = str(badge.get("name", "Hedera"))

        if step.has_retry and step.is_error_report:
            action_type = "retry_then_escalate"
            status = "GUARD STANDBY (SUBJUNCTIVE RETRY, SIN AUTEM ERROR PATH)"
        elif step.is_error_report:
            action_type = "error_escalation"
            status = "GUARD STANDBY (SUBJUNCTIVE ERROR PATH)"
        elif step.is_conditional:
            action_type = "conditional_retry"
            status = "GUARD STANDBY (SUBJUNCTIVE RETRY)"
        elif step.mood == "subjunctive" and recipient is not None:
            action_type = "delegation"
            status = "DISPATCHED (SUBJUNCTIVE DELEGATION)"
        elif step.mood == "indicative" and step.verb in ("tradit", "reddit", "dat"):
            action_type = "artifact_handoff"
            status = "LOGGED (INDICATIVE HANDOFF)"
        elif step.mood == "indicative" and step.verb == "probat":
            action_type = "approval"
            status = "LOGGED (INDICATIVE APPROVAL)"
        elif step.ablative_tool is not None:
            action_type = "tool_execution"
            status = (
                "LOGGED (INDICATIVE TOOL ACTION)"
                if step.mood == "indicative"
                else "PLANNED (SUBJUNCTIVE TOOL ACTION)"
            )
        elif step.mood == "imperative":
            action_type = "command"
            status = "COMMANDED (IMPERATIVE)"
        else:
            action_type = "action"
            status = (
                "LOGGED (INDICATIVE)"
                if step.mood == "indicative"
                else f"EXECUTED ({step.mood.upper()})"
            )

        should_log = step.mood == "indicative"

        ornaments: list[str] = [badge_symbol]
        if step.chained_input:
            ornaments.append(str(asterism.get("symbol", "⁂")))
        if step.coined_words:
            ornaments.append(str(sarcmark.get("symbol", "꩜")))
        if action_type == "artifact_handoff":
            ornaments.append(str(love_point.get("symbol", "♡.")))
        elif action_type == "approval":
            ornaments.append(str(acclamation_point.get("symbol", "\\!/")))

        latin_base = step.latin.rstrip(".")
        latin_ornamented = f"{latin_base} {' '.join(ornaments)}"

        friendly_sym = str(friendly_period.get("symbol", "◡̇"))
        if step.note:
            note_base = step.note.rstrip(".")
            note_ornamented = f"NOTE: {note_base} {friendly_sym}"
        else:
            note_ornamented = f"NOTE: [missing audit note] {friendly_sym}"

        parts: list[str] = [f"[Step {idx:02d} | {badge_symbol} {badge_name}]"]
        if recipient:
            parts.append(f"{actor} -> {recipient} ({step.dative_recipient}):")
        else:
            parts.append(f"{actor}:")

        if step.ablative_tool:
            scope_str = f" [{step.genitive_scope}]" if step.genitive_scope else ""
            parts.append(f"per {step.ablative_tool}{scope_str}")

        parts.append(f"{step.verb or 'agit'} [{step.mood}]")

        if step.chained_input and step.accusative_object:
            if step.chained_input != step.accusative_object:
                parts.append(
                    f"(chain {asterism.get('symbol', '⁂')}: {step.chained_input} ==> {step.accusative_object})"
                )
            else:
                parts.append(
                    f"(chain {asterism.get('symbol', '⁂')}: {step.accusative_object})"
                )
        elif step.accusative_object:
            parts.append(f"(acc: {step.accusative_object})")
        elif step.chained_input:
            parts.append(
                f"(chain {asterism.get('symbol', '⁂')}: {step.chained_input})"
            )

        if step.coined_words:
            parts.append(
                f"[coined {sarcmark.get('symbol', '꩜')}: {', '.join(step.coined_words)}]"
            )

        if should_log:
            parts.append("-> AUDIT LOGGED")

        trace.append(
            {
                "step": idx,
                "line_number": step.line_number,
                "actor": actor,
                "actor_latin": step.nominative_agent,
                "recipient": recipient,
                "recipient_latin": step.dative_recipient,
                "tool": step.ablative_tool,
                "scope": step.genitive_scope,
                "chained_input": step.chained_input,
                "accusative_output": step.accusative_object,
                "verb": step.verb,
                "mood": step.mood,
                "is_conditional": step.is_conditional,
                "is_error_report": step.is_error_report,
                "action_type": action_type,
                "status": status,
                "should_log": should_log,
                "punctuation_badge": badge,
                "badge_symbol": badge_symbol,
                "badge_name": badge_name,
                "coined_words": list(step.coined_words),
                "latin": step.latin,
                "latin_ornamented": latin_ornamented,
                "note": step.note,
                "note_ornamented": note_ornamented,
                "message": " ".join(parts),
            }
        )

    return trace


def _parse_retry_bound(latin_line: str) -> int:
    """Extract numeric retry limit from a Latin conditional retry clause (`bis`=2, `ter`=3)."""
    lower_words = [w.lower() for w in _extract_word_tokens(latin_line)]
    if "ter" in lower_words:
        return 3
    if "bis" in lower_words:
        return 2
    if "semel" in lower_words:
        return 1
    return 2


def execute_workflow(
    source_or_steps: str | list[ParseStep],
    handlers: Optional[dict[tuple[Optional[str], Optional[str]], Any]] = None,
    initial_payload: Any = None,
    context: Optional[dict[str, Any]] = None,
    backend: Any = None,
) -> dict[str, Any]:
    """Execute a Lingua Codex `.lcx` workflow by dispatching each parsed step to a handler or ToolBackend.

    Each step's return value becomes the active accusative payload and is automatically
    chained into the next step (`step.chained_input` -> `step.accusative_object`) without
    variable names. Distributive steps (`singulos ...`) support element-wise `map()` over
    collections, ablative separation clauses (`ab erroribus et duplicatis`) expose filter
    predicates via `step.filter_predicates`, and genitive schema qualifiers (`libros textuum`,
    `librum relationis`) are indexed in `context["schema_store"]`.
    """
    steps = (
        parse_workflow(source_or_steps)
        if isinstance(source_or_steps, str)
        else list(source_or_steps)
    )
    handler_map = dict(handlers or {})
    ctx: dict[str, Any] = dict(context or {})
    schema_store: dict[str, Any] = ctx.setdefault("schema_store", {})

    active_payload: Any = initial_payload
    active_acc_name: Optional[str] = None
    audit_log: list[dict[str, Any]] = []
    step_results: list[dict[str, Any]] = []

    # Pre-scan conditional retry/error guards attached to each action step
    retry_bounds: dict[int, int] = {}
    error_guards: dict[int, ParseStep] = {}
    last_action_idx: Optional[int] = None
    for idx, st in enumerate(steps):
        if st.is_conditional:
            if last_action_idx is not None:
                if st.has_retry:
                    retry_bounds[last_action_idx] = _parse_retry_bound(st.latin)
                if st.is_error_report:
                    error_guards[last_action_idx] = st
        else:
            last_action_idx = idx

    for idx, step in enumerate(steps):
        actor = _canonical_agent_name(step.nominative_agent)
        recipient = _canonical_agent_name(step.dative_recipient)
        verb_raw = (step.verb or "").strip()
        verb_low = verb_raw.lower()
        verb_lemma = ""
        for tok in step.tokens:
            if tok.get("category") == "verb":
                verb_lemma = str(tok.get("canonical") or "").lower()

        if step.is_conditional:
            guard_kind = (
                "retry_then_escalate"
                if (step.has_retry and step.is_error_report)
                else ("error_escalation" if step.is_error_report else "conditional_retry")
            )
            step_results.append(
                {
                    "step": idx + 1,
                    "line_number": step.line_number,
                    "actor": actor,
                    "recipient": recipient,
                    "verb": verb_raw,
                    "mood": step.mood,
                    "chained_input": step.chained_input,
                    "accusative_object": step.accusative_object,
                    "status": "GUARD_REGISTERED",
                    "guard_kind": guard_kind,
                    "max_attempts": _parse_retry_bound(step.latin) if step.has_retry else 1,
                    "latin": step.latin,
                    "note": step.note,
                }
            )
            continue

        # Lookup handler by specificity:
        # 1. (actor, verb_low) or (actor, verb_lemma)
        # 2. (actor, tool)
        # 3. (None, verb_low) or (None, verb_lemma)
        # 4. ("*", "*") fallback
        matched_handler = (
            handler_map.get((actor, verb_low))
            or (handler_map.get((actor, verb_lemma)) if verb_lemma else None)
            or (handler_map.get((actor, step.ablative_tool)) if step.ablative_tool else None)
            or handler_map.get((None, verb_low))
            or (handler_map.get((None, verb_lemma)) if verb_lemma else None)
            or handler_map.get(("*", "*"))
        )

        max_attempts = retry_bounds.get(idx, 1)
        attempts = 0
        last_exc: Optional[Exception] = None

        while attempts < max_attempts:
            attempts += 1
            try:
                if matched_handler is not None:
                    result = matched_handler(step, active_payload, ctx)
                    if result is not None:
                        active_payload = result
                elif backend is not None and hasattr(backend, "execute_step"):
                    result = backend.execute_step(step, active_payload, ctx)
                    if result is not None:
                        active_payload = result
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc

        if last_exc is not None:
            guard_step = error_guards.get(idx)
            error_entry = {
                "step": idx + 1,
                "line_number": step.line_number,
                "actor": actor,
                "recipient": _canonical_agent_name(guard_step.dative_recipient) if guard_step else "Magister",
                "error": str(last_exc),
                "attempts": attempts,
                "guard_latin": guard_step.latin if guard_step else None,
                "guard_note": guard_step.note if guard_step else None,
            }
            ctx.setdefault("errors", []).append(error_entry)
            raise RuntimeError(
                f"Step {idx + 1} (line {step.line_number}) failed after {attempts} attempt(s): {last_exc}"
            ) from last_exc

        if step.accusative_object:
            active_acc_name = step.accusative_object
            if step.accusative_object in step.genitive_qualifiers:
                schema_key = f"{step.accusative_object}:{step.genitive_qualifiers[step.accusative_object]}"
                schema_store[schema_key] = active_payload
            elif step.genitive_qualifiers:
                for noun_k, qual_v in step.genitive_qualifiers.items():
                    schema_store[f"{noun_k}:{qual_v}"] = active_payload

        step_record = {
            "step": idx + 1,
            "line_number": step.line_number,
            "actor": actor,
            "recipient": recipient,
            "tool": step.ablative_tool,
            "verb": verb_raw,
            "mood": step.mood,
            "chained_input": step.chained_input,
            "accusative_object": active_acc_name,
            "is_distributive": step.is_distributive,
            "filter_predicates": list(step.filter_predicates),
            "genitive_qualifiers": dict(step.genitive_qualifiers),
            "attempts": attempts,
            "logged": step.mood == "indicative",
            "latin": step.latin,
            "note": step.note,
        }
        step_results.append(step_record)

        if step.mood == "indicative":
            audit_log.append(
                {
                    "step": idx + 1,
                    "line_number": step.line_number,
                    "latin": step.latin,
                    "note": step.note,
                    "actor": actor,
                    "verb": verb_raw,
                    "accusative": active_acc_name,
                }
            )

    return {
        "steps_executed": len(step_results),
        "final_accusative": active_acc_name,
        "final_payload": active_payload,
        "audit_log": audit_log,
        "step_results": step_results,
        "context": ctx,
    }

