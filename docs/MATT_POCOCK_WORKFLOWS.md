# Matt Pocock's `/grill-me` & Agentic Engineering Workflows

> **Source Repository**: [`mattpocock/skills`](https://github.com/mattpocock/skills) by **Matt Pocock** (creator of *Total TypeScript* and *AI Hero*).

## 1. Who Created `/grill-me` and Why It Matters

`/grill-me` was created by **Matt Pocock** as the entry point of his open-source `mattpocock/skills` collection. Its core goal is to replace **"vibe coding"**—throwing a loose prompt at a coding agent and letting it invent silent assumptions and sprawling code—with **front-loaded human-agent alignment** and disciplined software engineering.

His methodology rests on four core principles:
1. **Resolve ambiguity at the cheapest stage**: Interrogate the user along a decision tree *before* writing specs or code.
2. **Deep modules over shallow wrappers** (inspired by John Ousterhout's *A Philosophy of Software Design*): Hide complexity behind clean, testable interfaces and explicit seams.
3. **Tracer-bullet vertical slices**: Slice specs into thin end-to-end tasks that cut across every layer rather than isolated horizontal layers.
4. **Separated verification**: Write failing tests first (TDD), then evaluate finished diffs across two independent, non-blending review axes (**Standards** vs. **Spec**).

---

## 2. End-to-End Workflow Pipeline

```mermaid
flowchart LR
    A["/grill-me<br/>(Design-Tree Frontier)"] --> B["/to-spec<br/>(Normative Spec & Seams)"]
    B --> C["/to-tickets<br/>(Tracer-Bullet Slices)"]
    C --> D["/tdd-implement<br/>(Red -> Green -> Refactor)"]
    D --> E["/two-axis-review<br/>(Standards || Spec)"]
    E -->|Pass| F["/workflow-handoff<br/>(Compact Context / HANDOFF.md)"]
    E -->|Issues| D
    F -.->|Periodic Survey| G["/deepen-architecture<br/>(Shallow -> Deep Refactors)"]
    G -.-> A
```

---

## 3. Detailed Breakdown of Each Workflow Stage

### Stage 1: `/grill-me` (and `grilling` / `grill-with-docs`)
* **Problem solved**: Agents normally guess missing requirements and silently make architectural trade-offs you didn't approve.
* **How it works**:
  1. **Codebase-first reconnaissance**: The agent reads relevant files and docs first so it never asks questions the codebase already answers.
  2. **Design-Tree Frontier**: The agent models the feature as a dependency tree of decisions. In each round, it asks **only the frontier**—decisions whose prerequisites are already settled. Two questions never share a round if one depends on the other's answer.
  3. **Concrete recommendations**: Every question includes a codebase-informed recommendation so you can approve, tweak, or reject quickly.
  4. **Zero code written**: Standard `/grill-me` is stateless and produces no files. In `grill-with-docs` mode, settled definitions and Architectural Decision Records (ADRs) are written into domain docs (`lingua-codex/HANDOFF.md` or `docs/`).

### Stage 2: Domain Modeling & Ubiquitous Language
* **Problem solved**: Terminology drift (agents inventing synonymous function/variable names instead of reusing canonical domain language).
* **Lingua Codex fit**: Maps directly to `AGENTS.md`, `lingua_codex/lexicon.py`, and our `.agents/rules/lingua-codex-style.md` coined-word rule—every canonical agent, tool, and payload noun has one exact Latin lemma and documented `NOTE:` meaning.

### Stage 3: `/to-spec` (formerly `write-a-prd`)
* **Problem solved**: Jumping from chat directly into coding loses edge cases, boundaries, and test seams.
* **How it works**: Compresses the settled grilling session into a formal specification containing the problem statement, normative behavior, explicit **Test Seams**, and **Out of Scope** boundaries. In this repo, grammar specs live in `docs/specs/LCX-SPEC-*.md` and conform to `schemas/language_spec.schema.json`.

### Stage 4: `/to-tickets` (formerly `prd-to-issues`)
* **Problem solved**: Giant monolithic tasks cause context rot and half-finished implementations.
* **How it works**: Slices the spec into small, independently verifiable **tracer bullets**—thin end-to-end slices (e.g., `lexicon.py` $\rightarrow$ `flector.py` $\rightarrow$ `engine.py` $\rightarrow$ `lintor.py` $\rightarrow$ `examples/` $\rightarrow$ `tests/`), annotated with dependency ordering (`blocked_by`) and `HITL` (human-in-the-loop) vs. `Autonomous` markers.

### Stage 5: `/tdd-implement` (`tdd` + `implement`)
* **Problem solved**: Speculative code without verification or mid-implementation scope creep.
* **How it works**: Executes strict **Red $\rightarrow$ Green $\rightarrow$ Refactor** per vertical slice at the spec's agreed test seams, running `unittest`, `lcx.py lintor`, and `lcx.py probator` continuously without redesigning the spec mid-flight.

### Stage 6: `/two-axis-review` (`code-review`)
* **Problem solved**: Single-pass reviews either nitpick formatting while missing broken requirements, or pass spec checks while ignoring repo conventions.
* **How it works**: Runs two strictly separated review axes that never mask each other:
  * **Axis 1 — Repository & Grammar Standards**: Does the diff satisfy `AGENTS.md`, `.agents/rules/lingua-codex-style.md` (`NOTE:` lines, coined-word attribution, subjunctive error paths, hard `C`), `lcx.py lintor`, and unit tests?
  * **Axis 2 — Spec & Ticket Conformance**: Does the diff fulfill every acceptance criterion and out-of-scope boundary of the originating spec?

### Stage 7: `/deepen-architecture` (`improve-codebase-architecture`)
* **Problem solved**: Incremental feature additions accumulate shallow wrapper functions and duplicated logic.
* **How it works**: Performs a **read-only architectural survey** of codebase hotspots, ranks refactoring candidates that deepen shallow modules into clean abstractions, and hands those candidates back to `/grill-me` before any refactoring edits occur.

### Stage 8: `/workflow-handoff` (`handoff`)
* **Problem solved**: Long agent threads degrade or hit context limits.
* **How it works**: Compacts settled decisions, modified files, open frontier questions, and the exact next verification command into a clean handoff snapshot (anchored to `lingua-codex/HANDOFF.md`).

---

## 4. Integration Map in This Workspace

| Matt Pocock Skill | Local Antigravity Skill | Lingua Codex Pipeline Equivalent ([`examples/cursus-pocock.lcx`](../examples/cursus-pocock.lcx)) |
| :--- | :--- | :--- |
| `grill-me` / `grilling` / `grill-with-docs` | [`.agents/skills/grill-me/SKILL.md`](../.agents/skills/grill-me/SKILL.md) | `Magister Exploratori, per Memoriam suam, themata mittat.` |
| `to-spec` / `write-a-prd` | [`.agents/skills/to-spec/SKILL.md`](../.agents/skills/to-spec/SKILL.md) | `Explorator, per Synthesin, themata in legem redigit.` |
| `to-tickets` / `prd-to-issues` | [`.agents/skills/to-tickets/SKILL.md`](../.agents/skills/to-tickets/SKILL.md) | `Magister Scribae, per Codicem, legem in opera dividat.` |
| `tdd` + `implement` | [`.agents/skills/tdd-implement/SKILL.md`](../.agents/skills/tdd-implement/SKILL.md) | `opera in probationes convertat.` $\rightarrow$ `probationes in machinam creet.` |
| `code-review` (two-axis) | [`.agents/skills/two-axis-review/SKILL.md`](../.agents/skills/two-axis-review/SKILL.md) | `Magister Probatori, per Probationem, machinam et legem iudicet.` |
| `improve-codebase-architecture` | [`.agents/skills/deepen-architecture/SKILL.md`](../.agents/skills/deepen-architecture/SKILL.md) | Periodic read-only survey feeding back into `/grill-me` |
| `handoff` | [`.agents/skills/workflow-handoff/SKILL.md`](../.agents/skills/workflow-handoff/SKILL.md) | `Scriba, per Memoriam suam, summam Magistro tradit.` |
