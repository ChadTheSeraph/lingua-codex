"""Pluggable Tool-Call & Live LLM Backends for `lingua_codex.execute_workflow`.

Provides three backends selectable via `create_backend(name)` or `lcx.py exec --backend`:
1. `LocalToolBackend` (`local`): Deterministic local filesystem/Python tool execution that
   honors `step.is_distributive` (element-wise `map()`), `step.filter_predicates`
   (`ab erroribus et duplicatis`), and `step.genitive_qualifiers` (`libros textuum`,
   `librum relationis`).
2. `AntigravityToolBackend` (`antigravity`): Maps each Lingua Codex step to concrete
   Antigravity IDE tool-call and subagent-dispatch envelopes (`invoke_subagent`,
   `search_web`, `read_file`, `write_file`, `edit_file`, `run_command`), recording the
   executable dispatch plan in `context["antigravity_tool_calls"]`.
3. `GeminiLiveBackend` (`gemini`): Executes real Gemini API calls via the current
   `google-genai` SDK (`from google import genai`), supporting element-wise `map()` over
   document lists and predicate-driven filtering directly from the parsed Latin AST.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import os
from pathlib import Path
import re
from typing import Any, Optional

from .engine import ParseStep
from .lexicon import AGENTS

STOPWORDS = {
    "et", "in", "ad", "per", "cum", "aut", "ut", "si", "non", "est", "sunt",
    "quod", "quae", "qui", "de", "ex", "ab", "ac", "atque", "sicut", "autem",
}


def _canonical_agent(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    if raw in AGENTS:
        return AGENTS[raw]["canonical"]
    low = raw.lower()
    for k, v in AGENTS.items():
        if k.lower() == low:
            return v["canonical"]
    return raw


def _verb_lemma(step: ParseStep) -> str:
    for tok in step.tokens:
        if tok.get("category") == "verb":
            return str(tok.get("canonical") or "").lower()
    return (step.verb or "").lower()


def _summarize_single_doc(doc: dict[str, Any]) -> dict[str, Any]:
    """Element-wise summarizer invoked when `step.is_distributive` maps over documents."""
    raw_text = str(doc.get("raw_text", "")).strip()
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    words = raw_text.split()
    normalized = " ".join(words).lower()
    content_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]
    tok_set = {
        re.sub(r"[^a-z]", "", w.lower())
        for w in words
        if len(re.sub(r"[^a-z]", "", w.lower())) >= 4
    }

    if not lines or "ERROR_CORRUPTED" in raw_text or len(words) < 8:
        return {
            "filename": doc.get("filename", "unknown.txt"),
            "title": lines[0] if lines else "(Vacuus Liber)",
            "word_count": len(words),
            "content_hash": content_hash,
            "token_set": tok_set,
            "summary": "",
            "key_terms": [],
            "has_error": True,
            "error_reason": "Corrupted or insufficient text payload.",
            "is_duplicate": False,
        }

    title = lines[0]
    body = " ".join(lines[1:] if len(lines) > 1 else lines)
    counts: Counter[str] = Counter()
    display: dict[str, str] = {}
    for w in words:
        clean = re.sub(r"[^A-Za-z]", "", w)
        low = clean.lower()
        if len(low) >= 5 and low not in STOPWORDS:
            counts[low] += 1
            display.setdefault(low, clean)
    key_terms = [display[k] for k, _ in counts.most_common(6)]

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]
    summary = " ".join(sentences[:2]) if sentences else body[:220]
    return {
        "filename": doc.get("filename", "unknown.txt"),
        "title": title,
        "word_count": len(words),
        "content_hash": content_hash,
        "token_set": tok_set,
        "summary": summary,
        "key_terms": key_terms,
        "has_error": False,
        "error_reason": None,
        "is_duplicate": False,
    }


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class LocalToolBackend:
    """Deterministic local backend that honors distributive `map`, `ab` filter predicates, and schemas."""

    name = "local"

    def execute_step(self, step: ParseStep, payload: Any, ctx: dict[str, Any]) -> Any:
        actor = _canonical_agent(step.nominative_agent)
        lemma = _verb_lemma(step)

        # Delegation / handoff
        if step.dative_recipient and lemma in ("mittere", "tradere", "reddere", "dare"):
            ctx.setdefault("dispatches", []).append(
                {
                    "actor": actor,
                    "recipient": _canonical_agent(step.dative_recipient),
                    "tool": step.ablative_tool,
                    "object": step.accusative_object,
                    "qualifiers": dict(step.genitive_qualifiers),
                }
            )
            return payload

        # Read folder of text files (`legit` / `legere`)
        if lemma == "legere":
            folder = Path(payload if isinstance(payload, (str, Path)) else ctx.get("input_dir", "corpus_textuum"))
            if not folder.is_dir():
                raise FileNotFoundError(f"Input directory not found: {folder}")
            docs = [
                {
                    "filename": p.name,
                    "path": str(p),
                    "raw_text": p.read_text(encoding="utf-8").strip(),
                }
                for p in sorted(folder.glob("*.txt"))
            ]
            ctx["files_scanned"] = len(docs)
            return docs

        # Summarize (`redigit` / `redigere`) — supports element-wise `map()` when `step.is_distributive`
        if lemma == "redigere":
            if isinstance(payload, list):
                if step.is_distributive:
                    ctx["last_map_mode"] = "elementwise_map"
                    return [_summarize_single_doc(item) for item in payload]
                ctx["last_map_mode"] = "collective_reduce"
                return [_summarize_single_doc(item) for item in payload]
            return payload

        # Filter / purge (`purgat` / `dividit` / `iudicat`) using `step.filter_predicates`
        if lemma in ("purgare", "dividere", "iudicare"):
            if not isinstance(payload, list):
                return payload
            preds = {p.lower() for p in step.filter_predicates}
            filter_errors = (not preds) or any(p.startswith("error") for p in preds)
            filter_dups = (not preds) or any(p.startswith("duplicat") for p in preds)

            valid: list[dict[str, Any]] = []
            removed_errors: list[dict[str, Any]] = []
            removed_dups: list[dict[str, Any]] = []

            for item in payload:
                if filter_errors and (item.get("has_error") or not str(item.get("summary", "")).strip()):
                    item["has_error"] = True
                    removed_errors.append(item)
                    continue
                if filter_dups:
                    dup_match = None
                    for prior in valid:
                        if item.get("content_hash") == prior.get("content_hash") or _jaccard(
                            item.get("token_set", set()), prior.get("token_set", set())
                        ) >= 0.85:
                            dup_match = prior.get("filename")
                            break
                    if dup_match is not None:
                        item["is_duplicate"] = True
                        item["duplicate_of"] = dup_match
                        removed_dups.append(item)
                        continue
                valid.append(item)

            ctx["filtered_errors"] = removed_errors
            ctx["filtered_duplicates"] = removed_dups
            ctx["valid_count"] = len(valid)
            ctx["duplicate_count"] = len(removed_dups)
            ctx["error_count"] = len(removed_errors)
            return valid

        # Verification formula (`Et vidit Probator quod esset bonum.`)
        if lemma == "videre":
            if isinstance(payload, list) and len(payload) == 0:
                raise ValueError("Verification failed: empty collection.")
            ctx["verified_bonum"] = True
            return payload

        # Compile report (`congregat` / `congregare`)
        if lemma == "congregare" and isinstance(payload, list):
            lines = ["# Compiled Lingua Codex Report", ""]
            for idx, item in enumerate(payload, start=1):
                lines.append(f"## {idx}. {item.get('filename', 'item')} — {item.get('title', '')}")
                lines.append(str(item.get("summary", "")))
                lines.append("")
            return "\n".join(lines)

        # Write report (`scribit` / `scribere`)
        if lemma == "scribere" and isinstance(payload, str):
            out = ctx.get("output_path")
            if out:
                out_path = Path(out)
                out_path.write_text(payload, encoding="utf-8")
                ctx["written_path"] = str(out_path)
                return out_path
            return payload

        # Approval (`probat` / `probare`)
        if lemma == "probare":
            ctx["approved"] = True
            return payload

        return payload


class AntigravityToolBackend:
    """Maps Lingua Codex steps to structured Antigravity IDE tool-call & subagent dispatch envelopes."""

    name = "antigravity"

    TOOL_MAP: dict[str, str] = {
        "Interrete": "search_web",
        "Codicem": "write_file_or_read_file",
        "Pythonem": "run_command",
        "Probationem": "run_command",
        "Synthesin": "model_synthesis",
        "Memoriam": "workspace_context",
        "Interfaciem": "write_file",
    }

    def execute_step(self, step: ParseStep, payload: Any, ctx: dict[str, Any]) -> Any:
        actor = _canonical_agent(step.nominative_agent) or "Magister"
        recipient = _canonical_agent(step.dative_recipient)
        lemma = _verb_lemma(step)

        if step.mood == "subjunctive" and recipient is not None:
            antigravity_tool = "invoke_subagent"
        elif step.ablative_tool in self.TOOL_MAP:
            antigravity_tool = self.TOOL_MAP[step.ablative_tool]
            if step.ablative_tool == "Codicem" and lemma == "legere":
                antigravity_tool = "read_file"
            elif step.ablative_tool == "Codicem" and lemma in ("scribere", "congregare"):
                antigravity_tool = "write_file"
        elif lemma in ("tradere", "reddere", "dare") and recipient is not None:
            antigravity_tool = "send_message"
        else:
            antigravity_tool = "audit_log"

        envelope = {
            "line_number": step.line_number,
            "actor": actor,
            "recipient": recipient,
            "antigravity_tool": antigravity_tool,
            "latin_tool": step.ablative_tool,
            "verb": step.verb,
            "lemma": lemma,
            "mood": step.mood,
            "accusative_object": step.accusative_object,
            "chained_input": step.chained_input,
            "distributive_map": step.is_distributive,
            "filter_predicates": list(step.filter_predicates),
            "genitive_qualifiers": dict(step.genitive_qualifiers),
            "latin": step.latin,
            "note": step.note,
        }
        ctx.setdefault("antigravity_tool_calls", []).append(envelope)
        return envelope


class GeminiLiveBackend:
    """Executes Lingua Codex steps against live Gemini models using the official `google-genai` SDK."""

    name = "gemini"

    def __init__(self, model: str = "gemini-2.5-flash") -> None:
        self.model = model
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GeminiLiveBackend requires GEMINI_API_KEY (or GOOGLE_API_KEY) in the environment. "
                "Set GEMINI_API_KEY or run with `--backend local` or `--backend antigravity`."
            )
        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError(
                "google-genai SDK is not installed. Install with `pip install google-genai` "
                "or run with `--backend local` or `--backend antigravity`."
            ) from exc
        self._client = genai.Client(api_key=api_key)
        return self._client

    def execute_step(self, step: ParseStep, payload: Any, ctx: dict[str, Any]) -> Any:
        lemma = _verb_lemma(step)
        local = LocalToolBackend()

        # File I/O steps execute locally, while synthesis/filtering/evaluation call Gemini
        if lemma in ("legere", "scribere", "mittere", "tradere", "reddere", "dare", "probare", "videre"):
            return local.execute_step(step, payload, ctx)

        client = self._get_client()

        if lemma == "redigere" and step.is_distributive and isinstance(payload, list):
            summaries = []
            for doc in payload:
                prompt = (
                    f"Lingua Codex step: {step.latin}\n"
                    f"Instruction: {step.note or 'Summarize this document concisely in 2 sentences.'}\n\n"
                    f"Document ({doc.get('filename', 'file')}):\n{doc.get('raw_text', '')}"
                )
                resp = client.models.generate_content(model=self.model, contents=prompt)
                item = _summarize_single_doc(doc)
                if getattr(resp, "text", None):
                    item["summary"] = resp.text.strip()
                summaries.append(item)
            ctx["gemini_calls"] = ctx.get("gemini_calls", 0) + len(summaries)
            return summaries

        prompt = (
            f"Lingua Codex step: {step.latin}\n"
            f"NOTE: {step.note or ''}\n"
            f"Filter predicates (ab): {step.filter_predicates}\n"
            f"Genitive schema qualifiers: {step.genitive_qualifiers}\n"
            f"Input payload:\n{str(payload)[:4000]}"
        )
        resp = client.models.generate_content(model=self.model, contents=prompt)
        ctx["gemini_calls"] = ctx.get("gemini_calls", 0) + 1
        return getattr(resp, "text", str(payload))


def create_backend(name: str = "local", **kwargs: Any) -> Any:
    """Instantiate a Lingua Codex execution backend by name (`local`, `antigravity`, `gemini`)."""
    low = name.strip().lower()
    if low == "local":
        return LocalToolBackend()
    if low == "antigravity":
        return AntigravityToolBackend()
    if low == "gemini":
        return GeminiLiveBackend(**kwargs)
    raise ValueError(f"Unknown backend '{name}'. Expected 'local', 'antigravity', or 'gemini'.")
