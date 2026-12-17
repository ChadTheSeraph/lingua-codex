---
spec_id: LCX-SPEC-001
title: "Lingua Codex Core Grammar & Morphological Roles"
version: 1.0.0
status: active
language: lingua-codex
category: core-grammar
owners:
  - Magister
  - Scriba
last_updated: 2026-11-24
sync_target: specs/lcx-spec-001-core-grammar.md
checksum_policy: sha256
pronunciation_standard: classical-hard-c
audit_rule_enforced: true
tags:
  - core-grammar
  - cases
  - moods
  - chaining
---

# Lingua Codex Core Grammar & Morphological Roles

## 1. Scope & Purpose

This specification defines the normative core grammar of **Lingua Codex** (`.lcx`), a Classical Latin-based workflow language for multi-agent orchestration. All parsers (`lingua_codex/engine.py`), validators (`lingua_codex/lintor.py`), and translators (`lingua_codex/interpres.py`) MUST conform to the case, mood, chaining, and human-audit rules defined here.

## 2. Normative Specification

1. **Case Roles (Free Word Order)**:
   - **Nominative**: Acting agent (subject).
   - **Accusative**: Data payload or task acted upon (`in <acc>` denotes transformed output).
   - **Dative**: Recipient agent receiving a handoff or error escalation.
   - **Ablative (`per <tool>`)**: Tool, capability, or method invoked.
   - **Genitive**: Ownership, permission scope, or schema qualification.
2. **Verb Mood Roles**:
   - **Imperative**: Direct command to execute immediately.
   - **Subjunctive**: Delegated request, conditional branch (`Si ...`), or bounded retry plan.
   - **Indicative**: Completed action committed to the execution audit log.
3. **Automatic Accusative Chaining**:
   - The accusative output of statement $N$ is passed implicitly as the input payload to statement $N+1$. Explicit variable bindings are forbidden in core chains.
4. **Human Audit Rule**:
   - Every non-empty Lingua Codex statement MUST be immediately followed by a plain-English `NOTE:` line explaining the operational intent and flagging any coined technical terms.
5. **Classical Pronunciation**:
   - Spoken pronunciation MUST use Classical Latin with a hard `C` (`/k/`).

## 3. Syntax & Examples

```lcx
Explorator, per Interrete, fontes colligit.
NOTE: The researcher gathers source documents using the web search tool. Indicative marks completion for logging.
Scriba, per Synthesin, fontes in summam redigat.
NOTE: The writer condenses the chained sources into a summary using the summarizer tool. Subjunctive marks a delegated task.
Scriba summam Magistro tradit.
NOTE: The writer hands the summary to the supervisor (dative recipient). Indicative logs the completed handoff.
```

## 4. Compatibility & Constraints

- Conforms to `AGENTS.md` and `schemas/language_spec.schema.json`.
- Any breaking modification to case or mood semantics requires incrementing the `MAJOR` component of `version` and updating `supersedes` if replacing a prior specification.
- Every modification MUST pass `python sync_docs.py validate` and `python -m unittest discover -s tests` before synchronizing to Google Cloud Storage.

## 5. Changelog

- **1.0.0 (2026-11-24)**: Initial normative specification formatted under the strict Lingua Codex YAML frontmatter and Markdown heading schema.
