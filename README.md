# ❦ Lingua Codex: Classical Latin Multi-Agent Workflow Engine & Studio

**Lingua Codex** is a Classical Latin-based domain-specific language (DSL), compiler, linter, simulator, and interactive visual IDE for describing and auditing multi-agent workflows. Because Latin grammatical case endings carry the structural role of every noun and verb mood endings encode execution semantics, word order is completely free while agent intent remains unambiguous.

Every line of Lingua Codex is strictly paired with a plain-English `NOTE:` line (`Human Audit Rule`), enabling human operators to survey multi-agent delegations, tool invocations, variable-free accusative data chaining, and subjunctive failure/retry paths at a glance.

---

## 🏛️ Core Grammar (`AGENTS.md`)

### 1. Case Roles (Morphological Slots)
| Case | Role in Agent Workflow | Examples |
| :--- | :--- | :--- |
| **Nominative** | The acting agent (or condition subject) | `Magister`, `Explorator`, `Faber`, `Scriba`, `Probator`, `res`, `machina`, `probatio` |
| **Accusative** | The data or task acted on (or transformed via `in <acc>`) | `fontes`, `summam`, `themata`, `datum`, `lexicon`, `machinam`, `tabulam`, `probationem`, `errorem`, `opus` |
| **Dative** | The recipient agent | `Magistro`, `Exploratori`, `Fabro`, `Scribae`, `Probatori` |
| **Ablative / `per`** | The tool or method used | `per Interrete`, `per Synthesin`, `per Memoriam suam`, `per Codicem`, `per Pythonem`, `per Interfaciem`, `per Probationem` |
| **Genitive / Possessive** | Ownership or permission scope | `suam`, `Magistri`, `Exploratoris`, `Fabri`, `Scribae`, `Probatoris` |

### 2. Mood Roles (Execution Semantics)
* **Imperative** (`collige`, `redige`, `proba`): A direct command.
* **Subjunctive** (`colligat`, `redigat`, `inveniat`, `convertat`, `vestiat`, `verificet`, `conetur`, `nuntiet`): A conditional (`Si ...`), plan, or delegated request between agents.
* **Indicative** (`colligit`, `redigit`, `tradit`, `reddit`, `probat`, `quaerit`): A completed action, to be logged in the workflow audit trail.

### 3. Automatic Accusative Chaining
The accusative output of line $N$ flows forward automatically as the input context of line $N+1$. Workflows never invent variable names:
```text
Explorator, per Codicem, fontes in lexicon redigat.
NOTE: The researcher should condense the sources into a Python lexicon module, using the code tool (Codicem is coined from codex for the code-writing tool).

Explorator lexicon Magistro tradit.
NOTE: The researcher hands the completed lexicon over to the supervisor.
```

### 4. Human Audit & Style Rules (`.agents/rules/lingua-codex-style.md`)
1. **Mandatory `NOTE:` Line**: Every Latin sentence must be followed immediately by a `NOTE:` line in plain English.
2. **Short Sentences**: One acting agent, one verb, and as few objects as needed.
3. **Explicit Subjunctive Failure Paths**: Failure branches are marked with `Si ...` in the subjunctive mood, optional bounded retries (`bis ad summum` / `ter ad summum`), and an error report (`errorem Magistro nuntiet`) to the supervising agent.
4. **Coined Vocabulary Transparency**: When a modern technical concept does not exist in Classical Latin (e.g., `Codicem`, `Pythonem`, `Interfaciem`, `verificet`), coin it from Latin roots and explicitly document in the `NOTE:` line that it is coined.
5. **Classical Pronunciation**: Spoken with a hard `C` (`/k/`, e.g., *Kodicem*, *Kolligit*, *Skriba*).

---

## 🤝 Multi-Agent Orchestration (`cursus-operis.lcx`)

This entire project was built by a 5-agent Lingua Codex collective coordinated by **`Magister`** executing [`cursus-operis.lcx`](cursus-operis.lcx):

1. **`Magister` (Supervisor Agent)**: Authored [`cursus-operis.lcx`](cursus-operis.lcx), delegated tasks to subagents in Lingua Codex, monitored failure paths, and logged final approval (`Magister opus probat.`).
2. **`Explorator` (Researcher Agent)**: Gathered the grammar rules, starter vocabulary, worked examples, and the 16 historical punctuation marks from `pgr7p7aelb531.webp`, condensing them into [`lingua_codex/lexicon.py`](lingua_codex/lexicon.py).
3. **`Faber` (Builder Agent)**: Converted the chained lexicon into the morphological parser, style & human-audit linter, execution simulator, and CLI ([`lingua_codex/engine.py`](lingua_codex/engine.py), [`lingua_codex/__init__.py`](lingua_codex/__init__.py), [`lcx.py`](lcx.py)).
4. **`Scriba` (Writer & Interface Agent)**: Wrapped the engine into the zero-dependency interactive Web Studio ([`studio.html`](studio.html)) and wrote this documentation ([`README.md`](README.md)).
5. **`Probator` (Tester Agent)**: Verified the complete system and all example workflows via [`tests/test_lingua_codex.py`](tests/test_lingua_codex.py).

---

## 📂 Project Layout

```text
latin/
├── AGENTS.md                                      # Core Lingua Codex grammar specification
├── cursus-operis.lcx                              # Master 5-agent build workflow in Lingua Codex
├── lcx.py                                         # Command-line interface (parse, lint, run, lexicon, compile)
├── studio.html                                    # Self-contained Interactive Web Studio & Auditorium
├── README.md                                      # Project documentation & usage guide
├── pgr7p7aelb531.webp                             # Reference chart: 16 Rarely Used Punctuation Marks
├── Lingua Codex Tooling Plan.md                   # 4-Tool Architecture Plan (Flector, Lintor, Interpres, Probator)
├── Vulgate Reference for Lingua Codex.md          # Latin Vulgate corpus guide for verbs, nouns & syntax formulas
├── lingua_codex/
│   ├── __init__.py                                # Package exports
│   ├── lexicon.py                                 # Classical + Vulgate + coined vocabulary, LEMMAS & 16 rare marks
│   ├── vulgate.py                                 # Vulgate frequency analyzer, spelling normalizer & collision detector
│   ├── flector.py                                 # Tool 1: 5-Declension & 4-Conjugation + Irregular Inflection Engine
│   ├── lintor.py                                  # Tool 2: Validator & Linter with Flector ending/mood fix suggestions
│   ├── interpres.py                               # Tool 3: Bidirectional Lingua Codex <-> Python Translator
│   ├── probator_runner.py                         # Tool 4: Feature Example Library & Test Suite Runner
│   └── engine.py                                  # Parser, AST, style linter, accusative chain & runtime simulator
├── examples/                                      # Probator Feature Example Library (7 feature folders)
│   ├── 01_variables/                              # In principio, Crea/Fac, Serva, Nomen, Verbum, Numerus, Amen
│   ├── 02_conditionals/                           # Iudica, Si... tunc... sin autem...
│   ├── 03_loops/                                  # Numera, Et factum est vespere et mane, dies unus
│   ├── 04_functions/                              # Voca, Accipe, Da, Redi
│   ├── 05_subagents/                              # Mitte, Servus, Fiat... Et factum est, quod esset bonum
│   ├── 06_file_io/                                # Liber, Lege, Scribe, Vide, Dele, Hoc facto
│   └── 07_broken_lintor/                          # Deliberately broken programs verifying Lintor + Flector fixes
├── tests/
│   └── test_lingua_codex.py                       # Automated unittest verification suite
└── .agents/
    ├── rules/
    │   └── lingua-codex-style.md                  # Style & human-audit rules
    └── skills/
        └── lingua-codex/
            ├── SKILL.md                           # Starter verb & noun lists
            └── examples/
                ├── research-chain.md              # Web gather -> synthesis -> handoff chain
                ├── delegation.md                  # Supervisor memory delegation & approval
                └── conditional-retry.md           # Bounded retry (ter ad summum) & error report
```

---

## 🚀 Quickstart Guide

### 1. Interactive Web Studio (`studio.html`)
Open [`studio.html`](studio.html) directly in any modern browser (zero external dependencies):
* **Codex Editor & Presets**: Switch instantly between `cursus-operis.lcx`, `research-chain.md`, `delegation.md`, and `conditional-retry.md`, or write your own Lingua Codex workflow.
* **Morphological Case & Mood Analyzer**: Highlights every Latin token by grammatical case (`Nominative`, `Dative`, `Ablative/per`, `Accusative`, `Genitive`) and verb mood (`Indicative`, `Subjunctive`, `Imperative`), alongside Classical hard-C phonetic transcription.
* **Catena Accusativa (Chaining Visualizer)**: Displays the variable-free data pipeline showing how each step's accusative output feeds the next step.
* **Censura & Human Audit Linter**: Real-time verification of `NOTE:` pairing, sentence brevity, coined word attribution, and explicit `Si ...` subjunctive error paths.
* **Theatrum Agentium (SVG Multi-Agent Simulator)**: Step through or auto-run workflows across `Magister`, `Explorator`, `Faber`, `Scriba`, and `Probator`, including a **`Simulare Defectum`** toggle to test `Si ...` retry and error-reporting branches.
* **Nota Rara (16 Historical Punctuation Marks)**: Interactive gallery of all 16 rare punctuation marks from `pgr7p7aelb531.webp` (Hedera `❦`, Interrobang `‽`, Asterism `⁂`, Acclamation Point `∨!`, Authority Mark, Certitude Point, Doubt Point, Irony Mark, Love Point, Percontation Point `⸮`, Elrey, Question Comma, Exclamation Comma, SarcMark, Friendly Period, and Snark Mark `.~`).

### 2. Command-Line Interface (`lcx.py`)
Run the CLI using Python 3 (standard library only):

```powershell
# Lint and verify a Lingua Codex workflow file or directory
python lcx.py lint cursus-operis.lcx
python lcx.py lint .agents/skills/lingua-codex/examples

# Parse and display morphological case roles, verb moods, and accusative chaining
python lcx.py parse cursus-operis.lcx

# Simulate multi-agent workflow execution (add --simulate-failure to test Si... branches)
python lcx.py run cursus-operis.lcx
python lcx.py run .agents/skills/lingua-codex/examples/conditional-retry.md --simulate-failure

# Inspect the built-in Classical + Vulgate + coined Latin lexicon and 16 rare punctuation marks
python lcx.py lexicon

# Tool 1 (Flector): Inflect any noun or verb across 5 declensions, 4 conjugations & irregulars
python lcx.py flector scribere --mood imperative --number singular
python lcx.py flector liber --case accusative --number plural

# Tool 2 (Lintor): Validate a program and get Flector-powered ending/mood fix suggestions
python lcx.py lintor cursus-operis.lcx
python lcx.py lintor examples/07_broken_lintor/wrong_mood.lcx

# Tool 3 (Interpres): Bidirectional Lingua Codex <-> Python translation & round-trip check
python lcx.py interpres cursus-operis.lcx --to python --roundtrip

# Tool 4 (Probator): Run the 7-folder feature example library & verification suite
python lcx.py probator

# Vulgate Corpus Report: View frequency counts, candidate mappings, and lexicon collision audit
python lcx.py vulgate

# Run the automated unit test suite
python -m unittest discover -s tests -v
```

---

## 🧭 Engineering Workflows & Ecosystem References

* **Matt Pocock (`/grill-me`) Engineering Pipeline** ([`docs/MATT_POCOCK_WORKFLOWS.md`](docs/MATT_POCOCK_WORKFLOWS.md)): Explains the design-tree interrogation, vertical slicing, TDD, two-axis review, architectural deepening, and handoff methodology integrated into this repo.
  * **Antigravity Workspace Skills** (`.agents/skills/`): [`grill-me`](.agents/skills/grill-me/SKILL.md), [`to-spec`](.agents/skills/to-spec/SKILL.md), [`to-tickets`](.agents/skills/to-tickets/SKILL.md), [`tdd-implement`](.agents/skills/tdd-implement/SKILL.md), [`two-axis-review`](.agents/skills/two-axis-review/SKILL.md), [`deepen-architecture`](.agents/skills/deepen-architecture/SKILL.md), and [`workflow-handoff`](.agents/skills/workflow-handoff/SKILL.md).
  * **Lingua Codex Pipeline** ([`examples/cursus-pocock.lcx`](examples/cursus-pocock.lcx)): Executable `.lcx` workflow encoding the full `/grill-me` $\rightarrow$ `/to-spec` $\rightarrow$ `/to-tickets` $\rightarrow$ `/tdd-implement` $\rightarrow$ `/two-axis-review` $\rightarrow$ `/workflow-handoff` loop.
* **Top 20 GitHub Repositories Roadmap** ([`docs/TOP_20_REPOS.md`](docs/TOP_20_REPOS.md)): Curated guide to 20 open-source repositories across Classical Latin NLP, corpora/treebanks, DSL parsing/LSP/constrained decoding, and agentic/MCP tooling.
