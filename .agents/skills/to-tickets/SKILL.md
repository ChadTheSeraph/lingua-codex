---
name: to-tickets
description: >-
  Slices a completed specification into small, independently verifiable
  tracer-bullet vertical slices with explicit dependencies and human-in-the-loop
  markers. Use after /to-spec or when breaking a large plan into executable work items.
---

# To Tickets (Vertical Tracer-Bullet Slicing)

Adapted from Matt Pocock's `to-tickets` (`prd-to-issues`) workflow for Lingua Codex.

## Rules

1. **Slice Vertically, Not Horizontally**: Never create separate tickets for "all lexicon changes", "all parser changes", and "all tests". Every slice must be a **tracer bullet**—a thin end-to-end cut through every affected layer (e.g., `lexicon.py` -> `flector.py` -> `engine.py` -> `lintor.py` -> `interpres.py` -> `examples/` -> `tests/`).
2. **Keep Slices Small & Independent**: Each slice should be implementable and verifiable in one focused TDD cycle.
3. **Required Fields per Slice**:
   - **Slice ID & Title**: Short imperative name.
   - **Acceptance Criteria**: Observable behavior and exact test/lint assertion.
   - **Files Touched**: Exact modules/fixtures in scope.
   - **Dependencies (`blocked_by`)**: Upstream slices that must land first.
   - **Execution Mode**: `Autonomous` (agent can implement and verify directly) or `HITL` (requires human decision or external credential/review).
4. **Preserve Scope Boundaries**: Carry forward the spec's **Out of Scope** list so execution agents do not expand scope mid-build.

## Output

Present the ordered vertical-slice backlog clearly (or update the active task checklist / `lingua-codex/HANDOFF.md`) and identify the first unblocked slice ready for `/tdd-implement`.
