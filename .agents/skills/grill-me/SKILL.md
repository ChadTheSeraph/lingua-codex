---
name: grill-me
description: >-
  Conducts structured design-tree frontier interrogation before writing code or specs,
  with optional doc-sync mode (grill-with-docs). Use when the user starts a feature,
  design, or refactor with open requirements or invokes /grill-me.
---

# Grill Me (Design-Tree Frontier Interrogation)

Adapted from Matt Pocock's `grill-me`, `grilling`, and `grill-with-docs` workflows for the Lingua Codex workspace.

## Rules

1. **Read First, Never Guess**: Inspect relevant workspace files (`AGENTS.md`, `docs/specs/`, `lingua-codex/HANDOFF.md`, and target `lingua_codex/*.py` modules) before asking any question. Never ask something the codebase already answers.
2. **Zero Code Written**: Do not write or modify implementation code while grilling. Keep the conversation strictly on decisions, trade-offs, and ubiquitous terminology until all branches are resolved.
3. **Design-Tree Frontier Rounds**:
   - Model the idea as a dependency tree of design decisions.
   - In each round, ask **only the frontier**: every unsettled decision whose prerequisites are already answered.
   - **Never ask two questions in the same round if one depends on the answer to the other.**
4. **Codebase-Informed Recommendations**: For every question, provide a concrete recommended answer grounded in Lingua Codex conventions (case roles, mood roles, `NOTE:` audit rule, deep modules) so the user can approve, adjust, or reject in seconds.
5. **Ubiquitous Language Check**: If the design introduces new Latin lemmas, coined terms, or agent/tool nouns, lock down their exact canonical form, declension/conjugation class, and `NOTE:` meaning during the interview.
6. **Optional Doc-Sync Mode (`grill-with-docs`)**: When asked to persist decisions during grilling, record settled definitions and Architectural Decision Records (ADRs) in `lingua-codex/HANDOFF.md` or the agreed target doc after user approval.

## Exit Condition

Once every branch of the design tree is settled, summarize the agreed decisions and recommended next step (typically `/to-spec` to formalize the specification or `/to-tickets` if the scope is small).
