# Lingua Codex: Antigravity Test Kit

This kit teaches Gemini agents in Google Antigravity the Lingua Codex language. Create the folders and files below in your project folder, then paste each file's contents in. Note: Antigravity's official docs use the plural `.agents` folder name. The older singular `.agent` still works for skills but is not the preferred path. Rule files must sit directly inside `rules/`, and skill folders directly inside `skills/`, with no extra nesting.

## Folder layout

```
your-project/
  AGENTS.md
  .agents/
    rules/
      lingua-codex-style.md
    skills/
      lingua-codex/
        SKILL.md
        examples/
          research-chain.md
          delegation.md
          conditional-retry.md
```

## File 1: AGENTS.md (project root)

```
# Lingua Codex: Core Grammar

Lingua Codex is a Latin-based language for describing agent workflows. It is based on Classical Latin (not Ecclesiastical). It only needs to be Latin-based, not perfect Latin. Word order is free, because case endings carry the structure.

## Case roles
- Nominative: the acting agent
- Accusative: the data or task acted on
- Dative: the recipient
- Ablative: the tool or method used (often with per)
- Genitive: ownership or scope, such as whose memory or which permission set

## Mood roles
- Imperative: a command
- Subjunctive: a conditional, plan, or delegated request
- Indicative: a completed action, to be logged

## Chaining
The accusative result of one line is passed forward to the next line automatically. Do not invent variable names.

## Human audit rule
Every line of Lingua Codex you write or read must be followed by a plain-English NOTE line, so a human can survey the workflow. Keep the Latin lean and put all explanation in the NOTE.

## Pronunciation
If spoken, use Classical pronunciation with a hard C.
```

## File 2: .agents/rules/lingua-codex-style.md

```
# Lingua Codex style rule

- Always write workflows in Lingua Codex when the user asks for a Lingua Codex workflow.
- Follow every Latin line with a line beginning NOTE: that explains it in plain English.
- Prefer short sentences: one acting agent, one verb, as few objects as needed.
- Mark failure paths explicitly with a subjunctive condition and an error report to the supervising agent.
- If a needed word does not exist in Classical Latin, coin one from Latin roots and add a NOTE saying it is coined.
```

## File 3: .agents/skills/lingua-codex/SKILL.md

```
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

## Examples
See the files in the examples folder.
```

## File 4: .agents/skills/lingua-codex/examples/research-chain.md

```
Explorator, per Interrete, fontes colligit.
NOTE: The researcher gathers sources, using the web tool.

Explorator, per Synthesin, fontes in summam redigit.
NOTE: The researcher condenses the sources into a summary, using the summarizer tool.

Explorator summam Magistro tradit.
NOTE: The researcher hands the summary to the supervisor.
```

## File 5: .agents/skills/lingua-codex/examples/delegation.md

```
Magister Scribae, per Memoriam suam, themata inveniat.
NOTE: The supervisor asks the writer to find topics, using the supervisor's own memory. Subjunctive means a delegated request.

Scriba themata Magistro reddit.
NOTE: The writer returns the topics to the supervisor.

Magister themata probat.
NOTE: The supervisor approves the topics. Indicative means complete, so log it.
```

## File 6: .agents/skills/lingua-codex/examples/conditional-retry.md

```
Explorator, per Interrete, datum quaerit.
NOTE: The researcher tries to fetch a data point, using the web tool.

Si res non succedat, iterum conetur, ter ad summum.
NOTE: If the fetch fails, try again, at most three times.

Si ter non successerit, Explorator errorem Magistro nuntiet.
NOTE: If all three attempts fail, the researcher reports the error to the supervisor.
```

## Test prompt for Gemini

Once the files are in place, try: "Use the lingua-codex skill to write a workflow where the researcher gathers sources on a topic, the writer drafts a summary, and the supervisor approves it. Include NOTE lines." Then check whether it follows the case roles and adds the notes.
