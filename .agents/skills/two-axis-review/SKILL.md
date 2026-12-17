---
name: two-axis-review
description: >-
  Reviews a code diff or changed files along two independent, non-blending axes:
  Repository/Grammar Standards and Spec/Ticket Conformance. Use after implementing
  a slice or before finalizing a pull request or handoff.
---

# Two-Axis Code Review

Adapted from Matt Pocock's `code-review` skill for Lingua Codex.

## Core Rule

Evaluate the diff along **two separate axes** (using parallel subagents when helpful, or two distinct passes). Never let a pass on one axis mask a failure on the other.

### Axis 1 — Repository & Grammar Standards
Check conformance to:
- `AGENTS.md` (Classical Latin case roles, mood roles, accusative chaining, hard-C pronunciation).
- `.agents/rules/lingua-codex-style.md` (every Latin line followed by `NOTE:`, short sentences, explicit subjunctive `Si ...` failure paths, coined words documented as coined in `NOTE:`).
- Python code quality (shallow nesting, shared helpers instead of duplicated logic, concise docstrings, no unintended edits).
- Automated checks: `lcx.py lint` / `lcx.py lintor` on touched `.lcx` files, `sync_docs.py validate` on touched docs/specs, and `unittest` pass.

### Axis 2 — Spec & Ticket Conformance
Check conformance to the originating spec (`docs/specs/LCX-SPEC-*.md`) or slice ticket:
- Every acceptance criterion is met and covered by automated tests.
- All agreed test seams and edge cases (including negative/error paths) are verified.
- No unapproved scope creep or violation of the spec's Out-of-Scope boundaries.

## Report Format

Always report both verdicts independently:
- **Standards Axis**: `PASS` or `FAIL` (with exact file/line findings)
- **Spec Axis**: `PASS` or `FAIL` (with exact criterion/seam findings)
