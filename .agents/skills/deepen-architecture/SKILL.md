---
name: deepen-architecture
description: >-
  Performs a read-only architectural survey to identify shallow modules,
  duplicated logic, and leaky boundaries, outputting ranked deepening
  candidates before any refactoring begins. Use periodically to curb structural drift.
---

# Deepen Architecture

Adapted from Matt Pocock's `improve-codebase-architecture` skill (grounded in John Ousterhout's *A Philosophy of Software Design*).

## Rules

1. **Read-Only Survey First**: Do **not** edit any source files while running this skill. Act strictly as an architectural surveyor.
2. **Inspect Hotspots**: Review `lingua_codex/` (`engine.py`, `lintor.py`, `flector.py`, `interpres.py`, `lexicon.py`, `runtime_bindings.py`, `vulgate.py`) and `lcx.py` for:
   - Shallow wrapper functions or pass-through abstractions that add indirection without hiding complexity.
   - Duplicated tokenization, morphological lookup, or case/mood validation logic across modules.
   - Leaky boundaries or missing test seams that force fragile mocking.
3. **Produce a Deepening Report**:
   - Rank **2 to 4 concrete refactoring candidates** by impact vs. risk.
   - Include a `mermaid` diagram showing current coupling vs. proposed deep module seam.
   - State exact files affected, the complexity hidden behind the new interface, and verification invariants.
4. **Hand Off to `/grill-me`**: Once the user selects a candidate, transition to `/grill-me` to settle edge cases before writing code.
