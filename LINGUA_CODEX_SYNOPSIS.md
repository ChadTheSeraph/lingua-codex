# Synopsis of Lingua Codex

```text
Scriba, per Synthesin, linguam in summam redigit.
NOTE: The writer condenses the current specification and toolchain of Lingua Codex into a synopsis, using the summarizer tool. Indicative means complete, so log it.
```

**Lingua Codex** (`.lcx`) is a Latin-based domain-specific programming and orchestration language for multi-agent workflows, defined in `AGENTS.md`, `.agents/rules/lingua-codex-style.md`, and expanded via `Vulgate Reference for Lingua Codex.md` and `Lingua Codex Tooling Plan.md`.

Instead of relying on rigid argument order, punctuation-heavy syntax, or explicit variable names, Lingua Codex encodes **execution roles in noun case endings** and **control-flow semantics in verb moods**.

---

## 1. Core Design Principles

1. **Case Endings Carry Argument Roles (Free Word Order)**: Because grammatical case identifies who is acting, what data is acted on, who receives it, and which tool is used, word order is flexible.
2. **Verb Moods Carry Execution Semantics**: Whether a statement is a direct command, an asynchronous delegation/condition, or a completed event to be logged is encoded in the verb's mood ending rather than a keyword wrapper.
3. **Automatic Accusative Chaining (Variable-Free Pipelines)**: The accusative output of statement N automatically becomes the input payload to statement N+1. Transformative steps use `<acc_in> in <acc_out>` (e.g., `fontes in summam redigit`).
4. **The Human Audit Rule**: Every line of Latin **must** be immediately followed by a plain-English `NOTE:` line. The Latin stays lean and structural; implementation nuances and coined-word attributions live in the `NOTE:`.
5. **Classical Pronunciation & Coined Transparency**: Spoken with a Classical hard `C` (`/k/`, e.g., *Kodicem*, *Skriba*). Modern technical terms not in Classical Latin are coined from Latin roots (e.g., `Codicem`, `Pythonem`, `Interfaciem`, `verificet`) and flagged as coined in their `NOTE:`.

---

## 2. Morphological Grammar

### A. The Five Case Roles
| Case | Role in Lingua Codex | Examples |
| :--- | :--- | :--- |
| **Nominative** | **Acting Agent / Subject** | `Magister`, `Explorator`, `Faber`, `Scriba`, `Probator`, `Servus` |
| **Accusative** | **Data / Task Acted On** (or target after `in`) | `fontes`, `summam`, `libros`, `librum`, `lexicon`, `machinam`, `tabulam`, `errorem`, `opus` |
| **Dative** | **Recipient Agent** | `Magistro`, `Exploratori`, `Fabro`, `Scribae`, `Probatori`, `Servo` |
| **Ablative / `per`** | **Tool / Method / Sequencing** | `per Interrete`, `per Synthesin`, `per Memoriam`, `per Codicem`, `per Pythonem`, `per Probationem`, `Hoc facto` |
| **Genitive / Poss.** | **Ownership / Permission Scope** | `suam`, `Magistri`, `Exploratoris`, `Vulgatae`, `veritatis` |

### B. The Four Mood Roles
| Mood | Role in Lingua Codex | Examples |
| :--- | :--- | :--- |
| **Imperative** | **Direct Command** (2nd person sg.) | `Crea`, `Fac`, `Scribe`, `Lege`, `Dic`, `Voca`, `Accipe`, `Da`, `Mitte`, `Numera`, `Iudica`, `Serva`, `Dele` |
| **Subjunctive** | **Delegation, Plan, or Condition (`Si ...`)** | `colligat`, `redigat`, `mittat`, `creet`, `vestiat`, `iudicet`, `verificet`, `conetur`, `nuntiet`, `succedat`, `cadat` |
| **Indicative** | **Completed Action (Committed to Audit Log)** | `colligit`, `redigit`, `tradit`, `reddit`, `dat`, `legit`, `scribit`, `iudicat`, `dividit`, `congregat`, `vidit`, `probat` |
| **Infinitive** | **Declaration / Lemma Form** | `creare`, `scribere`, `legere`, `mittere`, `iudicare` |

---

## 3. Control Flow & Vulgate Syntax Formulas

Borrowed from formulaic patterns in Jerome's Latin Vulgate (`lingua_codex/vulgate.py`):

- **Block Entry & Commit**:
  - `In principio ...` opens a program block; `... Amen.` commits and closes it (enforced by `Lintor` for block balance).
- **Sequencing (Ablative Absolute)**:
  - `Hoc facto, <Statement>` (*"This having been done..."*) marks explicit step completion before a handoff or phase transition.
- **Branching (`if / then / else`)**:
  - `Si <subjunctive condition>, tunc <branch_1>, sin autem <branch_2>.`
- **Bounded Retries & Error Escalation**:
  - `Si res non succedat, Explorator iterum conetur, bis ad summum.` (*Retry up to twice: `bis`=2, `ter`=3*).
  - `Si bis non successerit, Explorator errorem Magistro nuntiet.` (*Escalate `errorem` in the dative to `Magistro`*).
- **Call & Acknowledged Return**:
  - `Fiat machina, et facta est machina.` (*Command followed by confirmed creation*).
- **Built-In Assertion / Verification**:
  - `Et vidit Probator quod esset bonum.` (*Runtime verification gate; maps to `assert` in Python*).
- **Bounded Loops**:
  - `Numera ...` closed by `"Et factum est vespere et mane, dies unus."`

---

## 4. Data Types & Core Vocabulary

From the starter lexicon and Vulgate expansion in `lingua_codex/lexicon.py`:

- **Primitive & Container Types**:
  - `Verbum` (string/token), `Numerus` (number), `Signum` (boolean flag: `Veritas` = `True`, `Falsum` = `False`), `Nihil` (`None`/`null`), `Liber` (file/module), `Nomen` (identifier), `Lex` (rule/schema), `Arca` (container/object), `Via` (path/route), `Nuntius` (message/event).
- **Canonical Agents**:
  - `Magister` (supervisor), `Explorator` (researcher), `Faber` (builder/engineer), `Scriba` (writer/UI), `Probator` (verifier/tester), `Servus` (generic worker subagent).

---

## 5. Toolchain & Runtime Architecture

Built in `lingua_codex/` and exposed through `lcx.py`:

1. **`Flector` (`lingua_codex/flector.py`)**:
   - Inflects any noun across the **5 declensions** and any verb across the **4 conjugations** (plus `3rd -io`, deponents, and irregulars `esse`, `ire`, `redire`, `ferre`, `velle`, `fieri`, `dare`, `facere`, `dicere`).
   - Maintains an O(1) pre-indexed reverse morphological lookup table (`_get_reverse_identity_index`).
2. **`Lintor` (`lingua_codex/lintor.py` & `lingua_codex/engine.py`)**:
   - Unified validator checking unknown words, wrong mood for statement type, wrong case for syntactic role, unclosed `In principio ... Amen` or loop blocks, undefined identifiers, Vulgate type mismatches, sentence simplicity, coined-word attribution, and the Human Audit `NOTE:` rule.
   - Calls `Flector` to emit exact fix suggestions (e.g., `"Line 4: verb 'scribit' is indicative, expected imperative 'scribe'."`).
3. **`Interpres` (`lingua_codex/interpres.py`)**:
   - Bidirectional Lingua Codex <-> Python translator driven by `SHARED_CONSTRUCT_TABLE`, with automated round-trip equivalence verification (`LCX -> Python -> LCX`).
4. **`Probator` (`lingua_codex/probator_runner.py` & `examples/`)**:
   - 7-folder feature suite (`01_variables` through `06_file_io` + `07_broken_lintor`) and 43 unit/integration tests in `tests/test_lingua_codex.py` running in `0.34s`.
5. **Runtime Workflow Interpreter (`execute_workflow` & `summa_librorum.py`)**:
   - Parses `.lcx` workflows into `ParseStep` nodes, dispatches each step to registered `(actor, verb)` Python handlers, chains return values automatically along the accusative slot, executes `bis`/`ter` retry bounds on failure, and logs indicative steps.
6. **Visual Studio & Historical Typography (`studio.html` & `lcx.py serve`)**:
   - Interactive web IDE with live morphological highlighting, accusative chain tracking, SVG multi-agent simulator, live Python API mode (`python lcx.py serve`), and 16 historical punctuation ornaments from a chart by etymologynerd.com.

---

## 6. Extended Constructs (Element-Wise Map, Filter Predicates, & Genitive Schemas)

The following three constructs are implemented in `lingua_codex/lexicon.py`, `lingua_codex/engine.py`, and `lingua_codex/lintor.py`, and verified by 12 combined test programs in `tests/test_extended_grammar.py`:

### A. Element-Wise Iteration (`map`) via Distributive Adjectives
Prefix a plural accusative collection with a distributive adjective (`singulos` masc., `singulas` fem., `singula` neut.) or use prepositional `per singulos` to distinguish element-wise `map()` from whole-collection reduction. Sets `ParseStep.is_distributive = True`.

```text
Explorator, per Synthesin, singulos libros textuum in summas redigit.
NOTE: The researcher maps element-wise (singulos) over each text file to produce a collection of summaries (summas), using the summarizer tool.
```

### B. Filter Predicates via Ablative of Separation (`ab` / `de` / `ex` + Ablative)
Express filtering and exclusion criteria directly in Latin using `ab`, `a`, `de`, or `ex` followed by one or more ablative nouns coordinated with `et` or `aut`. Sets `ParseStep.filter_predicates` (e.g., `["erroribus", "duplicatis"]`), and `Lintor` enforces the ablative case via `Flector` (catching mistakes such as `ab errores` $\rightarrow$ `ab erroribus`).

```text
Probator, per Probationem, summas ab erroribus et duplicatis purgat.
NOTE: The tester filters the summaries by removing errors and duplicates (ablative of separation), using the verification tool.
```

### C. Genitive Schema Qualifiers (`libros textuum`, `librum relationis`, Nested Chains)
Attach one or more genitive nouns directly after an accusative data noun to distinguish multiple container or file types in the same workflow without inventing variable names. Sets `ParseStep.genitive_qualifiers` (including nested chains such as `libros textuum relationis` $\rightarrow$ `{"libros": "textuum relationis"}`) and indexes payloads in `context["schema_store"]` during `execute_workflow`.

```text
Scriba, per Codicem, summas in librum relationis congregat.
NOTE: The writer compiles the summaries into a report-schema file (librum relationis), using the code tool (Codicem is coined from codex).
```
