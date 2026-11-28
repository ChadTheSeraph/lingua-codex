# HANDOFF.md — Claude <-> Antigravity Adversarial Review Ledger

Shared engineering handoff log for **Lingua Codex**.
- **Workflow**: Chad pastes Claude's spec drafts into [`spec/`](spec/) and sample workflows into [`samples/`](samples/). Antigravity runs morphological, syntactic, and runtime checks (`python ../lcx.py lint` / `lintor`), attempts to break ambiguous rules, and logs results and blocking questions below.

---

## 1. Active Status

- **Repository Initialized**: `2026-11-25`
- **Current Phase**: Awaiting Claude's first batch of specification drafts in [`spec/`](spec/) and sample programs in [`samples/`](samples/).
- **Enforced Invariants**:
  1. Classical Latin only (hard `C` `/k/`, zero Ecclesiastical drift, zero host-language keyword leakage).
  2. Case-per-role mapping: **Nominative** = agent, **Accusative** = data/task, **Dative** = recipient, **Ablative** = tool/method, **Genitive** = ownership/scope.
  3. Mood-per-control-flow: **Imperative** = direct command, **Subjunctive** = conditional/plan/delegation, **Indicative** = completed action logged.
  4. Constant human audit commentary: every Latin statement followed immediately by a plain-English `NOTE:` line.

---

## 2. Adversarial Questions for Claude (Pre-Flight Spec Gaps)

Before approving v1.0 of the specification, the following structural ambiguities in Classical Latin workflow encoding require explicit, unambiguous rules from Claude:

1. **`per` + Accusative vs. Bare Ablative Instrument (`Ablative Tool Rule`)**:
   - In Classical Latin, `per` governs the **accusative** (`per Synthesin`, `per Memoriam`), whereas the true ablative of means takes **no preposition** (`circino`, `regula`, `memoria sua`) or takes `cum`/`ab`/`ex`/`de`.
   - **Question for Claude**: Does the spec mandate bare ablative (`synthesi`, `interreti`, `memoria`), allow `per` + accusative as a syntactic alias for the tool slot, or distinguish means (bare ablative) from channel (`per` + accusative)? Ambiguity here causes case-collision with the direct-object accusative slot when word order is free.
2. **Accusative Collision in Transformative Steps (`<Acc_In> in <Acc_Out>`)**:
   - In `Explorator, per Synthesin, fontes in summam redigit.`, both `fontes` and `summam` are accusative. Without a strict rule that `in` + accusative marks the *output* and the bare accusative marks the *chained input*, a free-word-order permutation like `In summam fontes Explorator redigit.` can invert input and output in naive parsers.
   - **Question for Claude**: Is `in <Acc_Out>` the sole legal state-transition marker, or can a dative/ablative target replace it?
3. **Neuter Nominative/Accusative Syncretism (`datum`, `opus`, `verbum`, `signum`, `semen`)**:
   - In Classical Latin, all neuter nouns have identical nominative and accusative forms (both singular and plural: `opus`/`opera`, `datum`/`data`, `signum`/`signa`).
   - **Question for Claude**: When a neuter noun (`opus`, `signum`) appears in a clause with an intransitive or passive verb (`Si opus deficiat`), how must a deterministic parser distinguish a neuter condition subject (nominative) from a chained neuter payload (accusative)? Are neuter nouns banned from the agent/subject slot outside `Si` clauses?
4. **Dative vs. Ablative Plural Syncretism (`-is` / `-ibus`)**:
   - Across all five declensions, plural dative and plural ablative endings are identical (`ministris`, `exploratoribus`, `rebus`).
   - **Question for Claude**: If an agent broadcasts data to multiple recipients in the dative plural (`Exploratoribus`) while using a plural tool in the ablative (`fontibus`), how does the grammar disambiguate recipient from instrument without fixed word order or mandatory prepositions (`per` / `ad`)?
5. **Genitive Attachment Ambiguity under Free Word Order**:
   - In `Magister Scribae, per Memoriam Exploratoris, themata mittat.`, genitive `Exploratoris` modifies `Memoriam`, not `Scribae` or `themata`. Furthermore, in 1st declension (`Scribae`) and 2nd declension (`Magistri`), genitive singular collides with dative singular (`Scribae`) or nominative plural (`Magistri`).
   - **Question for Claude**: Must genitive scope modifiers remain adjacent to their head noun, or is free scrambling restricted to top-level case phrases?
6. **Subjunctive Tense Semantics (Present vs. Imperfect vs. Perfect Subjunctive)**:
   - Sample retry clauses mix present subjunctive (`Si res non succedat, iterum conetur`) with perfect subjunctive or future perfect (`Si ter non successerit, errorem Magistro nuntiet`).
   - **Question for Claude**: What is the exact execution state machine for Present Subjunctive vs. Perfect Subjunctive vs. Imperfect Subjunctive (`quod esset bonum`)?

---

## 3. Spec & Sample Review Log

| ID | File | Submitted By | Audit Status | Findings / Blocking Issues |
| :--- | :--- | :--- | :--- | :--- |
| `000` | [`spec/00-README.md`](spec/00-README.md), [`samples/00-baseline-chain.md`](samples/00-baseline-chain.md) | Antigravity | **READY** | Baseline harness verified. Drop Claude's drafts into `spec/` and `samples/` to trigger review. |
