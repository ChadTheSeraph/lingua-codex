# Lingua Codex Tooling Plan

Four tools to help a model (Gemini or any other) write, check, and trust Lingua Codex programs. Each section says what the tool does, what goes in and out, and how to build it.

## 1. Validator / Linter (Lintor)

**What it does:** Reads a Lingua Codex program and reports every mistake with a specific, consistent, machine-friendly message.

**Input:** Lingua Codex source text.

**Output:** A list of errors, each with line number, the offending token, what was expected, and a suggested fix. Example: "Line 4: verb 'scribit' is indicative, expected imperative 'scribe'."

**Checks to include:**

- Unknown words not in lexicon.py
- Wrong mood for the statement type (imperative for commands, indicative for assertions, subjunctive for conditions)
- Wrong case ending for a word's role (subject, object, recipient, means)
- Unclosed blocks or missing end markers
- Undefined names used before declaration
- Type mismatches

**Build notes:** Python module with a tokenizer, a parser, and a rule table. Output as JSON as well as plain text so agents can parse it. Exit code zero for clean, nonzero for errors.

## 2. Bidirectional Translator (Interpres)

**What it does:** Converts Lingua Codex to Python and Python back to Lingua Codex.

**Why:** Models know Python extremely well. Translating to Python lets them check that a Lingua Codex program means what they intended, and translating from Python lets them bootstrap programs in the new language.

**Input:** Source in either language.

**Output:** Equivalent source in the other language, plus a mapping report listing any constructs that had no clean equivalent.

**Build notes:**

- Start with Lingua Codex to Python, since it is easier to define.
- Drive both directions from the same lexicon and grammar tables so they never drift apart.
- Add a round-trip test: translate to Python and back, and confirm the program is unchanged or equivalent.

## 3. Conjugation and Declension Engine (Flector)

**What it does:** Generates the correct Latin ending for any word in any role, so the model never has to guess.

**Input:** A lemma (dictionary form) plus the grammatical role wanted, for example verb "scribere", imperative, singular, or noun "liber", accusative, plural.

**Output:** The correct inflected form, plus the ending rule used.

**Build notes:**

- Cover the five declensions and four conjugations, with an irregular-forms table (esse, ire, ferre, velle, and so on).
- Expose it as a function and a command line tool.
- Have the linter call it to produce its suggested fixes.
- Store lemmas with their declension or conjugation class in lexicon.py so the engine needs no guessing.

## 4. Example Library and Test Suite (Probator)

**What it does:** A growing set of example programs with expected outputs, used both to verify the toolchain and to teach models by example.

**Contents:**

- Small programs covering each language feature: variables, conditionals, loops, functions, subagent launching, file input and output
- The expected output for each
- Deliberately broken programs with the expected linter error, to test Lintor

**Build notes:**

- One folder per feature, each example as a source file plus an expected-output file.
- A runner that executes every example, compares output, and prints a pass or fail summary.
- The same examples double as few-shot prompts: paste a handful into a model's context and its accuracy jumps.

## Suggested build order

1. Flector, because the other tools depend on correct endings.
2. Lintor, since it gives every agent fast feedback.
3. Interpres, to anchor the language to Python.
4. Probator suite, grown continuously as features are added.

## How the tools fit together

A model writes a Lingua Codex program. Lintor checks it and calls Flector to suggest corrected endings. Interpres translates it to Python so it can run and be compared. Probator runs the example suite to confirm nothing broke. Errors go back to the model in a short, specific form it can act on immediately.
