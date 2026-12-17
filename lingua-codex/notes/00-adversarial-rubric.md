# Adversarial Audit Protocol & Critique Rubric

Every spec draft in `../spec/` and sample workflow in `../samples/` is evaluated against the following failure modes before being marked **PASS** in [`../HANDOFF.md`](../HANDOFF.md):

## 1. Morphological & Case-Role Failures
- **Case-Slot Collision**: Two nouns in the same clause share a case (e.g., two bare accusatives when `per` + accusative is used without preposition boundary rules, or `Scribae` genitive vs. dative singular).
- **Syncretism Blindness**: Spec assumes every Latin ending maps 1-to-1 to a case (ignoring neuter nom=acc, dat.sg=abl.sg `-o` in 2nd declension, gen.sg=dat.sg=nom.pl `-ae` in 1st declension, dat.pl=abl.pl `-is`/`-ibus`).
- **Scrambling Failure**: Reordering tokens in a valid sentence changes its parsed AST or breaks genitive/prepositional attachment.

## 2. Control-Flow & Mood Failures
- **Mood Drift**: Using indicative inside a `Si ...` condition, error escalation (`errorem ... nuntiet`), or supervisor delegation (`Magister <Dative> ...`), or using subjunctive for a completed audit-log assertion.
- **Unbounded Retry / Dead-End Failure Path**: A tool invocation lacks a `Si ...` subjunctive guard, or a retry loop lacks a bound (`bis`/`ter ad summum`) and terminal dative escalation (`Magistro nuntiet`).
- **Broken Accusative Chain**: Statement $N+1$ consumes an object that was neither produced as the accusative output of statement $N$ nor introduced by a defined source operation.

## 3. Lexical & Commentary Failures
- **Ecclesiastical or Modern Leakage**: Soft-C assumptions, medieval/church-only vocabulary where Classical forms exist, or raw host-language (Python/JS) keywords, variable assignments, or operators.
- **Unattributed Coined Words**: Modern technical terms coined from Latin roots (e.g., `Codicem`, `Interfaciem`) used without stating in the `NOTE:` line that the word is coined.
- **Missing or Fluff `NOTE:` Lines**: Any Latin line without an immediately following `NOTE:` line, or a `NOTE:` line that paraphrases vaguely instead of stating the agent, operation, data, tool/recipient, and mood semantics.
