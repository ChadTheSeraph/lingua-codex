---
name: tdd-implement
description: >-
  Executes a vertical-slice ticket using strict Red-Green-Refactor TDD at agreed
  test seams without redesigning the spec mid-flight. Use when implementing a
  settled ticket, bugfix, or feature slice in Lingua Codex.
---

# TDD Implement

Adapted from Matt Pocock's `tdd` and `implement` workflows for Lingua Codex.

## Strict Loop per Vertical Slice

1. **Red (Write Failing Test First)**:
   - Add a focused `unittest` in `tests/` targeting the agreed test seam.
   - If adding or tightening a `Lintor` rule, add a negative fixture in `examples/07_broken_lintor/`.
   - Run the new test and verify it fails for the expected reason before editing implementation code.
2. **Green (Minimal Deep-Module Implementation)**:
   - Implement the smallest clean change in `lingua_codex/` (preferring deep, cohesive module boundaries over shallow wrappers) to make the test pass.
   - Do **not** silently redesign the spec or expand scope mid-flight; if a blocking spec gap appears, stop and surface it via `/grill-me`.
3. **Refactor & Verify**:
   - Eliminate duplication and keep functions small and readable without breaking the seam.
   - Run the verification commands below after the final edit.

## Verification

```powershell
python -m unittest discover -s tests -v
python lcx.py lintor <changed_lcx_or_example>
python lcx.py probator
```
