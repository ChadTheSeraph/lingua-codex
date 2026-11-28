# Lingua Codex (`lingua-codex`)

Shared specification, sample verification, and adversarial review repository for **Lingua Codex**: a Classical Latin-based programming and orchestration language for multi-agent workflows.

## Participants & Workflow

1. **Claude (Spec Designer)**: Drafts language specification sections (`spec/`) and sample programs (`samples/`) in Markdown.
2. **Chad (Operator & Arbiter)**: Pastes Claude's drafts into this repository and arbitrates design disputes.
3. **Antigravity (Adversarial Auditor & Toolchain Verifier)**: Reviews drafts against hard invariants, runs morphological/parser/linter tests (`../lcx.py`), and logs pass/fail results, edge-case breaks, and blocking questions in [`HANDOFF.md`](HANDOFF.md).

## Directory Structure

```text
lingua-codex/
├── README.md      # Repository overview and non-negotiable language invariants
├── HANDOFF.md     # Bidirectional audit log, adversarial critique queue, and test results
├── spec/          # Normative language specification sections drafted by Claude
├── samples/       # Sample Lingua Codex programs (.md / .lcx) under test
└── notes/         # Adversarial audit checklists, edge-case notes, and grammar stress tests
```

## Non-Negotiable Language Invariants

Every specification section in `spec/` and sample program in `samples/` is audited against seven hard rules:

1. **Classical Latin Only**: No Ecclesiastical spelling, no unflagged modern loanwords, and no host-language (Python/JS) syntax leakage. Coined technical terms must use Classical Latin roots and be explicitly declared as coined in the `NOTE:` line.
2. **Hard `C` Pronunciation**: Classical phonetics (`/k/` for every `c`, e.g., *Codicem* -> `/koː.di.kem/`, *Scriba* -> `/skriː.ba/`).
3. **Strict Case-Per-Role Mapping (Free Word Order)**:
   - **Nominative** (`casus nominativus`): Acting agent (`Magister`, `Explorator`, `Faber`, `Scriba`, `Probator`).
   - **Accusative** (`casus accusativus`): Data payload or task acted upon (`fontes`, `summam`, `tabulam`, `opus`, `errorem`).
   - **Dative** (`casus dativus`): Recipient agent or target destination (`Magistro`, `Exploratori`, `Fabro`, `Scribae`, `Probatori`, `strato`).
   - **Ablative** (`casus ablativus`, typically with `per` or `ab`): Tool, instrument, or filter predicate (`per Interrete`, `per Synthesin`, `per Memoriam`, `ab erroribus`).
   - **Genitive** (`casus genitivus` / possessive): Ownership, permission scope, or schema qualifier (`suam`, `Magistri`, `Exploratoris`, `textuum`, `relationis`).
4. **Verb Moods for Control Flow**:
   - **Imperative** (`collige`, `scribe`, `lege`, `proba`): Direct immediate command.
   - **Subjunctive** (`colligat`, `redigat`, `conetur`, `nuntiet`, `succedat`): Delegated request, plan, conditional guard (`Si ...`), or error escalation.
   - **Indicative** (`colligit`, `redigit`, `tradit`, `reddit`, `probat`): Completed action committed to the immutable audit log.
5. **Variable-Free Accusative Chaining**: The accusative output of statement $N$ automatically becomes the implicit input of statement $N+1$. Invented variable names are rejected unless a spec explicitly defines a bounded binding construct.
6. **Mandatory Human Audit Commentary (`NOTE:`)**: Every Latin line must be immediately followed by a plain-English `NOTE:` line so a human can audit the workflow without reading Latin morphology.
7. **Explicit Subjunctive Failure Paths**: Any workflow invoking an external tool must define a subjunctive `Si ...` failure/retry or error-reporting branch to a supervising agent.
