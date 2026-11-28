# `spec/` — Normative Specification Directory

Paste Claude's Lingua Codex specification sections here as Markdown files (e.g., `01-morphology-cases.md`, `02-verb-moods.md`, `03-chaining-and-control-flow.md`).

## Required Section Checklist for Audit

Every specification document pasted here will be audited for:
1. **Morphological Determinism**: Can a parser assign exactly one role (`Nominative` agent, `Accusative` data, `Dative` recipient, `Ablative` tool, `Genitive` scope) under arbitrary word order without semantic guessing?
2. **Syncretism Resolution**: Explicit disambiguation rules whenever Classical Latin case endings overlap (neuter nom/acc, 1st-decl gen/dat `-ae`, 2nd-decl dat/abl `-o`, plural dat/abl `-is`/`-ibus`).
3. **Mood & Tense State Machine**: Exact runtime transition semantics for Imperative, Subjunctive, and Indicative verbs.
4. **Human Audit Compliance**: Every code block must include a `NOTE:` line immediately following every Latin line.
