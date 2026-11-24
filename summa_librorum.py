"""Summa Librorum: Lingua Codex Workflow-Driven Folder Summarizer, Deduplicator & Report Compiler.

Unlike a standalone script that merely prints Latin lines, this program is driven
directly by parsing and executing `examples/summa-librorum.lcx` via
`lingua_codex.execute_workflow`. Each parsed `ParseStep` in the `.lcx` file
dispatches to a registered `(actor, verb)` handler, and the return value of each
step flows forward automatically through the variable-free accusative chain
(`libros` -> `summam` -> `librum` -> `opus`).
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import re
import sys
from typing import Any, Optional

from lingua_codex import ParseStep, execute_workflow, lint_workflow

STOPWORDS = {
    "et", "in", "ad", "per", "cum", "aut", "ut", "si", "non", "est", "sunt",
    "quod", "quae", "qui", "de", "ex", "ab", "ac", "atque", "sicut", "autem",
}


@dataclass
class RawDocument:
    """Raw file loaded during `Explorator ... libros legit`."""

    filename: str
    path: str
    raw_text: str


@dataclass
class FileSummary:
    """Structured summary produced during `Explorator ... libros in summam redigit`."""

    filename: str
    path: str
    title: str
    line_count: int
    word_count: int
    char_count: int
    content_hash: str
    token_set: set[str] = field(default_factory=set)
    summary: str = ""
    key_terms: list[str] = field(default_factory=list)
    has_error: bool = False
    error_reason: Optional[str] = None
    is_duplicate: bool = False
    duplicate_of: Optional[str] = None
    similarity_score: float = 0.0


def _extractive_summarize(body_lines: list[str], words: list[str]) -> tuple[str, list[str]]:
    """Rank sentences by content-word frequency and extract top sentences + key terms."""
    token_counts: Counter[str] = Counter()
    display_case: dict[str, str] = {}
    for w in words:
        clean = re.sub(r"[^A-Za-z]", "", w)
        low = clean.lower()
        if len(low) >= 5 and low not in STOPWORDS:
            token_counts[low] += 1
            display_case.setdefault(low, clean)

    top_terms = [display_case[k] for k, _ in token_counts.most_common(6)]

    raw_body = " ".join(body_lines)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", raw_body) if s.strip()]
    if len(sentences) <= 2:
        return " ".join(sentences), top_terms

    scored: list[tuple[float, int, str]] = []
    for idx, sent in enumerate(sentences):
        sent_words = [re.sub(r"[^A-Za-z]", "", w).lower() for w in sent.split()]
        content_words = [w for w in sent_words if w in token_counts]
        score = sum(token_counts[w] for w in content_words) / max(len(sent_words), 1)
        # Slight position bonus for opening topic sentence
        if idx == 0:
            score += 0.5
        scored.append((score, idx, sent))

    best = sorted(sorted(scored, key=lambda x: x[0], reverse=True)[:2], key=lambda x: x[1])
    return " ".join(s for _, _, s in best), top_terms


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def build_summa_handlers() -> dict[tuple[Optional[str], Optional[str]], Any]:
    """Create the `(actor, verb)` dispatch table executed by `execute_workflow`."""

    def handle_magister_mittat(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> Any:
        ctx.setdefault("dispatches", []).append(
            {
                "from": step.nominative_agent,
                "to": step.dative_recipient,
                "tool": step.ablative_tool,
                "object": step.accusative_object,
                "line": step.line_number,
            }
        )
        return payload

    def handle_explorator_legit(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> list[RawDocument]:
        folder = Path(payload if isinstance(payload, (str, Path)) else ctx["input_dir"])
        if not folder.is_dir():
            raise FileNotFoundError(f"Input directory not found: {folder}")
        docs: list[RawDocument] = []
        for path in sorted(folder.glob("*.txt")):
            docs.append(
                RawDocument(
                    filename=path.name,
                    path=str(path),
                    raw_text=path.read_text(encoding="utf-8").strip(),
                )
            )
        ctx["files_scanned"] = len(docs)
        return docs

    def handle_explorator_redigit(
        step: ParseStep, payload: list[RawDocument], ctx: dict[str, Any]
    ) -> list[FileSummary]:
        summaries: list[FileSummary] = []
        for doc in payload:
            lines = [ln.strip() for ln in doc.raw_text.splitlines() if ln.strip()]
            words = doc.raw_text.split()
            normalized = " ".join(words).lower()
            content_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]
            tok_set = {
                re.sub(r"[^a-z]", "", w.lower())
                for w in words
                if len(re.sub(r"[^a-z]", "", w.lower())) >= 4
            }

            if not lines or "ERROR_CORRUPTED" in doc.raw_text or len(words) < 8:
                summaries.append(
                    FileSummary(
                        filename=doc.filename,
                        path=doc.path,
                        title=lines[0] if lines else "(Vacuus Liber)",
                        line_count=len(lines),
                        word_count=len(words),
                        char_count=len(doc.raw_text),
                        content_hash=content_hash,
                        token_set=tok_set,
                        summary="",
                        has_error=True,
                        error_reason="Corrupted or insufficient text payload detected during scan.",
                    )
                )
                continue

            title = lines[0]
            body_lines = lines[1:] if len(lines) > 1 else lines
            summary_text, top_terms = _extractive_summarize(body_lines, words)

            summaries.append(
                FileSummary(
                    filename=doc.filename,
                    path=doc.path,
                    title=title,
                    line_count=len(lines),
                    word_count=len(words),
                    char_count=len(doc.raw_text),
                    content_hash=content_hash,
                    token_set=tok_set,
                    summary=summary_text,
                    key_terms=top_terms,
                )
            )
        return summaries

    def handle_probator_iudicat(
        step: ParseStep, payload: list[FileSummary], ctx: dict[str, Any]
    ) -> list[FileSummary]:
        seen_Docs: list[FileSummary] = []
        for item in payload:
            if item.has_error or not item.summary.strip():
                item.has_error = True
                if not item.error_reason:
                    item.error_reason = "Empty summary text."
                continue

            for prior in seen_Docs:
                sim = _jaccard_similarity(item.token_set, prior.token_set)
                if item.content_hash == prior.content_hash or sim >= 0.85:
                    item.is_duplicate = True
                    item.duplicate_of = prior.filename
                    item.similarity_score = 1.0 if item.content_hash == prior.content_hash else round(sim, 3)
                    break

            if not item.is_duplicate:
                seen_Docs.append(item)
        return payload

    def handle_probator_dividit(
        step: ParseStep, payload: list[FileSummary], ctx: dict[str, Any]
    ) -> dict[str, list[FileSummary]]:
        partitioned = {
            "valid": [s for s in payload if not s.has_error and not s.is_duplicate],
            "duplicates": [s for s in payload if s.is_duplicate],
            "errors": [s for s in payload if s.has_error],
        }
        ctx["valid_count"] = len(partitioned["valid"])
        ctx["duplicate_count"] = len(partitioned["duplicates"])
        ctx["error_count"] = len(partitioned["errors"])
        return partitioned

    def handle_probator_vidit(
        step: ParseStep, payload: dict[str, list[FileSummary]], ctx: dict[str, Any]
    ) -> dict[str, list[FileSummary]]:
        if not isinstance(payload, dict) or len(payload.get("valid", [])) == 0:
            raise ValueError("Probator verification failed: zero valid summaries remained.")
        ctx["verified_bonum"] = True
        return payload

    def handle_scriba_congregat(
        step: ParseStep, payload: dict[str, list[FileSummary]], ctx: dict[str, Any]
    ) -> dict[str, Any]:
        valid = payload["valid"]
        duplicates = payload["duplicates"]
        errors = payload["errors"]
        total_scanned = len(valid) + len(duplicates) + len(errors)
        total_words = sum(s.word_count for s in valid)
        wf_rel = ctx.get("workflow_relpath", "examples/summa-librorum.lcx")

        md_lines: list[str] = [
            "# ❦ Relatio Summarum Librorum (Compiled Corpus Report)",
            "",
            f"> **Driven by Workflow:** [`{wf_rel}`]({wf_rel}) via `lingua_codex.execute_workflow`  ",
            "> **Agents Dispatched:** `Magister` (Supervisor) &rarr; `Explorator` (Scanner & Extractive Summarizer) &rarr; `Probator` (Error & Jaccard/Hash Duplicate Auditor) &rarr; `Scriba` (Markdown Report Compiler)",
            "",
            "---",
            "",
            "## 1. Corpus Audit Overview (`Probator` Verification)",
            "",
            "| Metric | Count | Lingua Codex Step |",
            "| :--- | :---: | :--- |",
            f"| **Total Files Scanned (`Explorator`)** | {total_scanned} | `Explorator, per Codicem, libros legit.` |",
            f"| **Verified Unique Summaries (`Probator`)** | {len(valid)} | `Et vidit Probator quod esset bonum.` †. |",
            f"| **Duplicates Filtered (`Probator`)** | {len(duplicates)} | `Probator, per Synthesin, summam dividit.` |",
            f"| **Corrupted / Error Files Flagged (`Probator`)** | {len(errors)} | Quarantined from main digest ‽ |",
            f"| **Total Verified Words** | {total_words} | Compiled by `Scriba` |",
            "",
            "---",
            "",
            "## 2. Verified File Summaries (`Explorator` &rarr; `Scriba`)",
            "",
        ]

        for idx, item in enumerate(valid, start=1):
            terms_str = ", ".join(f"`{t}`" for t in item.key_terms)
            md_lines.extend(
                [
                    f"### 2.{idx}. `{item.filename}` — *{item.title}*",
                    f"- **Metrics:** {item.line_count} lines &bull; {item.word_count} words &bull; {item.char_count} chars &bull; SHA-256 prefix `{item.content_hash}`",
                    f"- **Key Terms:** {terms_str}",
                    f"- **Extractive Summary (`per Synthesin`):** {item.summary}",
                    "",
                ]
            )

        md_lines.extend(
            [
                "---",
                "",
                "## 3. Exceptions & Deduplication Log (`Probator`)",
                "",
                "### 3.1. Duplicate Files Removed",
            ]
        )
        if duplicates:
            for d in duplicates:
                md_lines.append(
                    f"- **`{d.filename}`** (hash `{d.content_hash}`, similarity `{d.similarity_score:.0%}`): Flagged as a duplicate of **`{d.duplicate_of}`** and excluded."
                )
        else:
            md_lines.append("- None.")

        md_lines.extend(["", "### 3.2. Erroneous / Corrupted Files Quarantined"])
        if errors:
            for e in errors:
                md_lines.append(
                    f"- **`{e.filename}`** ({e.word_count} words): Quarantined — *{e.error_reason}*"
                )
        else:
            md_lines.append("- None.")

        return {
            "markdown_body": "\n".join(md_lines),
            "partitioned": payload,
        }

    def handle_scriba_scribit(
        step: ParseStep, payload: dict[str, Any], ctx: dict[str, Any]
    ) -> Path:
        output_path = Path(ctx["output_path"])
        output_path.write_text(payload["markdown_body"] + "\n", encoding="utf-8")
        ctx["written_path"] = str(output_path)
        return output_path

    def handle_handoff(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> Any:
        return payload

    def handle_magister_probat(step: ParseStep, payload: Any, ctx: dict[str, Any]) -> dict[str, Any]:
        output_path = Path(ctx["output_path"])
        if not output_path.is_file():
            raise RuntimeError(f"Magister approval failed: {output_path} was not written.")
        return {
            "approved": True,
            "output_path": str(output_path),
            "files_scanned": ctx.get("files_scanned", 0),
            "valid_count": ctx.get("valid_count", 0),
            "duplicate_count": ctx.get("duplicate_count", 0),
            "error_count": ctx.get("error_count", 0),
        }

    return {
        ("Magister", "mittat"): handle_magister_mittat,
        ("Explorator", "legit"): handle_explorator_legit,
        ("Explorator", "redigit"): handle_explorator_redigit,
        ("Explorator", "tradit"): handle_handoff,
        ("Probator", "iudicat"): handle_probator_iudicat,
        ("Probator", "dividit"): handle_probator_dividit,
        ("Probator", "vidit"): handle_probator_vidit,
        ("Probator", "reddit"): handle_handoff,
        ("Scriba", "congregat"): handle_scriba_congregat,
        ("Scriba", "scribit"): handle_scriba_scribit,
        ("Scriba", "tradit"): handle_handoff,
        ("Magister", "probat"): handle_magister_probat,
    }


def run_summa_workflow(
    workflow_path: Path,
    input_dir: Path,
    output_path: Path,
) -> dict[str, Any]:
    """Lint, parse, and execute a `.lcx` summarization workflow file."""
    lcx_source = workflow_path.read_text(encoding="utf-8")
    lint_report = lint_workflow(lcx_source)
    if not lint_report["valid"]:
        raise ValueError(
            f"Workflow {workflow_path} failed lint check: {lint_report['errors']}"
        )

    ctx: dict[str, Any] = {
        "workflow_path": str(workflow_path),
        "workflow_relpath": "examples/summa-librorum.lcx",
        "input_dir": str(input_dir),
        "output_path": str(output_path),
    }
    exec_res = execute_workflow(
        lcx_source,
        handlers=build_summa_handlers(),
        initial_payload=input_dir,
        context=ctx,
    )

    # Append the live indicative audit trail collected by execute_workflow to the report
    if output_path.is_file():
        existing_md = output_path.read_text(encoding="utf-8").rstrip()
        trail_lines = [
            "",
            "---",
            "",
            "## 4. Live Indicative Audit Trail (Recorded by `execute_workflow`)",
            "",
            "```text",
        ]
        for idx, entry in enumerate(exec_res["audit_log"]):
            trail_lines.append(entry["latin"])
            if entry.get("note"):
                trail_lines.append(f"NOTE: {entry['note']}")
            if idx + 1 < len(exec_res["audit_log"]):
                trail_lines.append("")
        trail_lines.extend(["```", ""])
        output_path.write_text(existing_md + "\n" + "\n".join(trail_lines), encoding="utf-8")

    return exec_res


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        description="Execute the Summa Librorum 3-agent workflow directly from examples/summa-librorum.lcx."
    )
    parser.add_argument(
        "--workflow",
        default="examples/summa-librorum.lcx",
        help="Path to the .lcx workflow file driving execution (default: examples/summa-librorum.lcx)",
    )
    parser.add_argument(
        "--input-dir",
        default="corpus_textuum",
        help="Folder of text files to scan (default: corpus_textuum)",
    )
    parser.add_argument(
        "--output",
        default="relatio_summarum.md",
        help="Path to the compiled Markdown report (default: relatio_summarum.md)",
    )
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent
    workflow_path = (root / args.workflow).resolve()
    input_dir = (root / args.input_dir).resolve()
    output_path = (root / args.output).resolve()

    exec_res = run_summa_workflow(workflow_path, input_dir, output_path)
    final = exec_res["final_payload"]

    print("================================================================================")
    print(f"❦ SUMMA LIBRORUM — EXECUTED FROM {workflow_path.name} ({exec_res['steps_executed']} STEPS)")
    print("================================================================================")
    for entry in exec_res["audit_log"]:
        print(entry["latin"])
        if entry.get("note"):
            print(f"NOTE: {entry['note']}")
        print()
    print(f"Compiled Markdown report saved to: {output_path}")
    print(
        f"Stats: {final['files_scanned']} scanned | {final['valid_count']} valid | "
        f"{final['duplicate_count']} duplicate(s) | {final['error_count']} error(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
