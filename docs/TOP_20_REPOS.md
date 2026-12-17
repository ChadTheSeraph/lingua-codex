# Top 20 GitHub Repositories for the Lingua Codex Project

This reference curates 20 high-impact open-source GitHub repositories tailored to the architecture of **Lingua Codex** (`lingua_codex/`, `lcx.py`, `studio.html`, `cantus_suite/`, and `.agents/skills/`). Each repository maps directly to specific modules and active engineering challenges in this workspace (such as case syncretism in `lingua-codex/HANDOFF.md`, morphological inflection in `flector.py`, EBNF/CFG parsing in `engine.py`, and typed tool execution in `runtime_bindings.py`).

---

## Pillar 1 — Classical Latin Morphology, Lexicons & Lemmatizers

Upgrades `lingua_codex/flector.py`, `lingua_codex/lexicon.py`, `lingua_codex/vulgate.py`, `lingua_codex/lintor.py`, and `cantus_suite/`.

1. **`cltk/cltk`** — <https://github.com/cltk/cltk>
   - **Capabilities**: Python Classical Language Toolkit providing Latin tokenization, lemmatization, morphological analysis, phonology, and prosody/scansion pipelines.
   - **Lingua Codex Fit**: Cross-validates `flector.py` declension/conjugation tables, supplies normalization utilities for `vulgate.py`, and provides Latin phonological rules for `cantus_suite`.
2. **`CIRCSE/LEMLAT3`** — <https://github.com/CIRCSE/LEMLAT3>
   - **Capabilities**: High-coverage morphological analyzer and lemmatizer covering Classical, Patristic, and Medieval Latin (including extensive Vulgate vocabulary).
   - **Lingua Codex Fit**: Expands `lexicon.py` and `vulgate.py` with verified lemma classes and stem variants while reducing false "unknown word" errors in `lintor.py`.
3. **`biblissima/collatinus`** — <https://github.com/biblissima/collatinus>
   - **Capabilities**: Lexicon-driven Latin lemmatizer, morphological inflector, and vowel-quantity/scansion engine.
   - **Lingua Codex Fit**: Benchmark reference for `flector.py` stem-plus-ending rules and vowel-quantity metadata useful for `cantus_suite` and classical pronunciation hints.
4. **`mk270/whitakers-words`** — <https://github.com/mk270/whitakers-words>
   - **Capabilities**: Col. William Whitaker's ~39,000-entry Latin-English dictionary (`DICTLINE`) and inflection rule engine (`INFLECTS`).
   - **Lingua Codex Fit**: Provides an authoritative offline stem/ending dictionary to audit `BUILTIN_LEMMAS`, coined-word collisions, and irregular paradigms in `lexicon.py` and `flector.py`.
5. **`alatius/latin-macronizer`** — <https://github.com/alatius/latin-macronizer>
   - **Capabilities**: Automated statistical + metrical Classical Latin macronizer (~98–99% accuracy) for marking long vs. short vowels.
   - **Lingua Codex Fit**: Enhances `cantus_suite/js/latin_lyricist.js` vocal stress/duration and adds optional classical macron display and pronunciation guidance to `studio.html`.

---

## Pillar 2 — Latin Corpora, Treebanks, Phonology & Historical AI

Upgrades `lingua_codex/vulgate.py`, `lingua_codex/engine.py`, `lingua-codex/HANDOFF.md` syncretism benchmarks, and `cantus_suite/`.

6. **`latincy` / `diyclassics/la_core_web_sm`** — <https://github.com/latincy> & <https://github.com/diyclassics/la_core_web_sm>
   - **Capabilities**: LatinCy spaCy pipelines (`la_core_web_sm/md/lg`) for POS tagging, morphology, dependency parsing, NER, and `latincy-preprocess` (U/V and diacritic normalization).
   - **Lingua Codex Fit**: Provides dependency-parse baselines to test free-word-order clause disambiguation in `engine.py` and clean input normalization.
7. **`PerseusDL/canonical-latinLit`** — <https://github.com/PerseusDL/canonical-latinLit>
   - **Capabilities**: Standardized TEI-XML repository of canonical Classical Latin literature.
   - **Lingua Codex Fit**: Supplies an authoritative Classical Latin corpus for mining high-frequency verbs/nouns (`vulgate.py` counterpart for pure Classical prose) and testing lexical coverage.
8. **`PerseusDL/lexica`** — <https://github.com/PerseusDL/lexica>
   - **Capabilities**: Machine-readable XML editions of Lewis & Short and Elementary Lewis Latin dictionaries.
   - **Lingua Codex Fit**: Enables automated extraction of Classical definitions, principal parts, and genitive/gender metadata to enrich `lexicon.py` and `studio.html` tooltips.
9. **`PerseusDL/morpheus`** — <https://github.com/PerseusDL/morpheus>
   - **Capabilities**: Perseus rule-based Classical Latin morphological parser and `stemlib` stem/ending files.
   - **Lingua Codex Fit**: Serves as an independent rule-based cross-check for `flector.py`'s irregular verbs (`esse`, `ire`, `redire`, `ferre`, `velle`, `fieri`, `dare`, `facere`, `dicere`) and 3rd-declension stems.
10. **`UniversalDependencies/UD_Latin-Perseus`** — <https://github.com/UniversalDependencies/UD_Latin-Perseus>
    - **Capabilities**: Annotated CoNLL-U Latin Dependency Treebank with gold-standard case, mood, and syntactic dependency labels.
    - **Lingua Codex Fit**: Gold-standard evaluation suite for resolving the exact free-word-order and syncretism edge cases tracked in `lingua-codex/HANDOFF.md` (neuter nom/acc, dat/abl plural, genitive attachment).
11. **`google-deepmind/predictingthepast`** — <https://github.com/google-deepmind/predictingthepast>
    - **Capabilities**: Google DeepMind's Aeneas/Ithaca neural architecture for restoring, attributing, and finding textual parallels in ancient Latin texts.
    - **Lingua Codex Fit**: Inspiration and potential external research backend for `Explorator` when analyzing fragmentary Latin texts or discovering classical stylistic parallels.
12. **`espeak-ng/espeak-ng`** — <https://github.com/espeak-ng/espeak-ng>
    - **Capabilities**: Compact open-source text-to-speech synthesizer with a Classical Latin (`la`) hard-C `/k/` phonology profile.
    - **Lingua Codex Fit**: Enables real Classical hard-C spoken audio playback of `.lcx` workflows (enforcing the `AGENTS.md` pronunciation rule) and feeds `cantus_suite/`.

---

## Pillar 3 — DSL Parsing, IDE Language Server, Grammar-Constrained LLMs & Property Testing

Upgrades `lingua_codex/engine.py`, `lingua_codex/lintor.py`, `lingua_codex/interpres.py`, `lingua_codex/flector.py`, and `tests/`.

13. **`lark-parser/lark`** — <https://github.com/lark-parser/lark>
    - **Capabilities**: Modern Python parsing toolkit supporting Earley and LALR(1) algorithms directly from clean EBNF grammars.
    - **Lingua Codex Fit**: Replaces brittle regex/heuristic clause splitting in `engine.py` with a formal EBNF grammar capable of handling ambiguous free-word-order Latin constructs cleanly.
14. **`tree-sitter/tree-sitter`** — <https://github.com/tree-sitter/tree-sitter>
    - **Capabilities**: Incremental concrete-syntax-tree parser generator powering syntax highlighting and structural editing across VS Code, Neovim, and Zed.
    - **Lingua Codex Fit**: Enables a dedicated `tree-sitter-lcx` grammar for `.lcx` files (highlighting Nominative/Accusative/Dative/Ablative/Genitive roles, moods, `NOTE:` lines, and the 16 rare marks).
15. **`openlawlibrary/pygls`** — <https://github.com/openlawlibrary/pygls>
    - **Capabilities**: Python implementation of the Language Server Protocol (LSP) for editor-agnostic diagnostics, hover info, completions, and code actions.
    - **Lingua Codex Fit**: Wraps `Lintor` and `Flector` into an `lcx-lsp` server so IDEs show live case/mood diagnostics, `NOTE:` audit errors, and one-click `Flector` quick-fixes inline.
16. **`dottxt-ai/outlines`** — <https://github.com/dottxt-ai/outlines>
    - **Capabilities**: Grammar-constrained structured generation for LLMs using regexes, JSON schemas, and context-free grammars (Lark-compatible).
    - **Lingua Codex Fit**: Guarantees that local or API LLMs generating `.lcx` workflows stay mathematically constrained to valid `lexicon.py` tokens, case endings, and mandatory `NOTE:` lines.
17. **`HypothesisWorks/hypothesis`** — <https://github.com/HypothesisWorks/hypothesis>
    - **Capabilities**: Property-based testing framework for Python (with native Lark grammar strategies).
    - **Lingua Codex Fit**: Fuzzes free-word-order permutations in `engine.py`, tests every declension/conjugation invariant in `flector.py`, and stress-tests `LCX <-> Python` round-trip equivalence in `interpres.py`.

---

## Pillar 4 — Agentic Workflows, MCP Server Exposure & Type-Safe Runtime

Upgrades `lingua_codex/runtime_bindings.py`, `.agents/skills/`, and `lcx.py`.

18. **`mattpocock/skills`** — <https://github.com/mattpocock/skills>
    - **Capabilities**: Matt Pocock's modular, agent-agnostic engineering skill collection (`grill-me`, `grilling`, `grill-with-docs`, `domain-modeling`, `to-spec`, `to-tickets`, `implement`, `tdd`, `code-review`, `improve-codebase-architecture`, `handoff`).
    - **Lingua Codex Fit**: Origin of `/grill-me`; directly provides the pre-code design-tree alignment, vertical slicing, TDD, two-axis review, and handoff workflow now integrated into `.agents/skills/` and `examples/cursus-pocock.lcx`.
19. **`modelcontextprotocol/python-sdk`** — <https://github.com/modelcontextprotocol/python-sdk>
    - **Capabilities**: Official Python SDK for the Model Context Protocol (MCP).
    - **Lingua Codex Fit**: Exposes `flector`, `lintor`, `interpres`, `parse_workflow`, and `execute_workflow` as first-class MCP tools so any MCP-capable coding agent can validate and run `.lcx` workflows natively without shelling out to `lcx.py`.
20. **`pydantic/pydantic-ai`** — <https://github.com/pydantic/pydantic-ai>
    - **Capabilities**: Type-safe Python agent framework with schema-validated tool calls, structured outputs, and dependency injection.
    - **Lingua Codex Fit**: Blueprint for hardening `lingua_codex/runtime_bindings.py` (`GeminiLiveBackend`) so chained accusative payloads and genitive schema containers (`libros textuum`, `librum relationis`) are strictly validated at runtime.

---

## Phased Adoption Roadmap

| Phase | Focus | Target Repos | Primary Workspace Targets |
| :--- | :--- | :--- | :--- |
| **Phase 1 — Quick Wins** | Workflow discipline, property testing, grammar formalization | `mattpocock/skills`, `HypothesisWorks/hypothesis`, `lark-parser/lark` | `.agents/skills/`, `tests/`, `lingua_codex/engine.py` |
| **Phase 2 — Deep Latin NLP** | Lexicon expansion, irregular cross-checks, syncretism benchmarks, macrons/TTS | `CIRCSE/LEMLAT3`, `mk270/whitakers-words`, `cltk/cltk`, `UniversalDependencies/UD_Latin-Perseus`, `alatius/latin-macronizer`, `espeak-ng/espeak-ng` | `lingua_codex/lexicon.py`, `lingua_codex/flector.py`, `lingua_codex/vulgate.py`, `cantus_suite/` |
| **Phase 3 — IDE, MCP & Runtime** | Live LSP diagnostics, constrained LLM decoding, MCP server, typed agent chains | `openlawlibrary/pygls`, `tree-sitter/tree-sitter`, `dottxt-ai/outlines`, `modelcontextprotocol/python-sdk`, `pydantic/pydantic-ai` | `lingua_codex/lintor.py`, `lingua_codex/runtime_bindings.py`, `lcx.py` |
