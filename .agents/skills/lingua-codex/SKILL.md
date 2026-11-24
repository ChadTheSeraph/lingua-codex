---
name: lingua-codex
description: Writes and reads Lingua Codex, a Latin-based language for agent workflows. Use when the user asks for a Lingua Codex workflow, wants Latin-based agent instructions, or asks you to interpret a Lingua Codex program.
---

# Lingua Codex skill

See AGENTS.md for the core grammar. This skill adds the verb list and worked examples.

## Starter verb list
- colligit: gathers
- redigit: condenses or reduces
- tradit: hands over
- reddit: returns
- probat: approves
- quaerit: seeks or fetches
- nuntiet: should report (subjunctive)
- conetur: should try (subjunctive)

## Starter noun list
- Explorator: researcher agent
- Magister: supervisor agent
- Scriba: writer agent
- Interrete: the web tool (ablative)
- Synthesin: the summarizer tool (accusative, used after per)
- Memoriam: memory (accusative, used after per)
- fontes: sources
- summam: summary
- themata: topics
- errorem: error

## Extended Grammar (Map, Filter Predicates, & Genitive Schemas)
- **Element-wise `map` (`singulos`/`singulas`/`singula`)**: Prefix a plural accusative with a distributive adjective (`Explorator, per Synthesin, singulos libros textuum in summas redigit.`) to map per item rather than reducing collectively.
- **Filter predicates (`ab`/`de`/`ex` + Ablative)**: Express filter/exclusion criteria directly in Latin using the ablative of separation (`Probator, per Probationem, summas ab erroribus et duplicatis purgat.`).
- **Genitive schema qualifiers**: Distinguish distinct container or file types without variable names using a genitive modifier (`libros textuum` = text files, `librum relationis` = report file).
- **Live execution backends**: Run any workflow via `python lcx.py exec <file.lcx> --backend local|antigravity|gemini`.

## Examples
See the files in the examples folder.
