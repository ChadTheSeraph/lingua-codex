---
name: to-spec
description: >-
  Synthesizes a settled design discussion or grilling session into a formal,
  schema-compliant Lingua Codex specification with explicit test seams and
  out-of-scope boundaries. Use after /grill-me or when turning requirements into a spec.
---

# To Spec

Adapted from Matt Pocock's `to-spec` (`write-a-prd`) workflow for Lingua Codex.

## Procedure

1. **Gather Settled Context**: Collect all resolved decisions, ubiquitous terms, and target modules from the current conversation or `lingua-codex/HANDOFF.md` without starting a redundant interview unless a blocking gap remains.
2. **Select Target Path**:
   - For language/grammar specifications, write `docs/specs/LCX-SPEC-<NNN>-<slug>.md`.
   - For tooling/studio/workflow feature specs, write `docs/specs/LCX-SPEC-<NNN>-<slug>.md` (if normative) or `docs/<FEATURE>_SPEC.md`.
3. **Enforce Schema & Headings**:
   - For `docs/specs/**/*.md`, conform strictly to `schemas/language_spec.schema.json` YAML frontmatter (`spec_id`, `title`, `version`, `status`, `language`, `category`, `owners`, `last_updated`, `sync_target`, `checksum_policy`, `pronunciation_standard`, `audit_rule_enforced`, `tags`).
   - Include the 5 required headings from `sync_config.json`:
     - `## 1. Scope & Purpose`
     - `## 2. Normative Specification`
     - `## 3. Syntax & Examples`
     - `## 4. Compatibility & Constraints`
     - `## 5. Changelog`
   - Explicitly document **Test Seams** (where automated tests will hook in) and **Out of Scope** boundaries.
4. **Embed Valid Lingua Codex Examples**: Any `.lcx` snippet in the spec must pair every Latin line with a `NOTE:` line and document any coined words.

## Verification

Run the schema/docs validator and linter on any embedded workflows:

```powershell
python sync_docs.py validate
python lcx.py lint <spec_or_example_file>
```
