---
name: workflow-handoff
description: >-
  Compacts the current session state, settled decisions, modified files, and
  next verification command into a structured handoff snapshot anchored to
  lingua-codex/HANDOFF.md. Use when wrapping up a session or switching agents.
---

# Workflow Handoff

Adapted from Matt Pocock's `handoff` skill for Lingua Codex.

## Procedure

1. **Capture Exact State**: Summarize only verified facts from the current session—never invent unverified test results or file states.
2. **Include Five Required Sections**:
   - **Settled Decisions**: Design-tree branches resolved and specs agreed upon.
   - **Ubiquitous Terms & Coined Words**: New Latin lemmas, case/mood rules, or coined terms added and documented.
   - **Files Modified & Current Slice**: Exact workspace paths changed and which vertical slice is in progress or completed.
   - **Open Frontier Questions**: Unsettled decisions or blocking questions (linked to `lingua-codex/HANDOFF.md` if applicable).
   - **Exact Next Step & Verification Command**: The next slice/action and the exact command (e.g., `python lcx.py lint ...`, `python -m unittest ...`) to resume cleanly.
3. **Optional Persistence**: If updating `lingua-codex/HANDOFF.md`, append or update its status/review log cleanly without removing existing open audit entries.
