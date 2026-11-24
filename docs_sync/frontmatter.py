"""YAML frontmatter extractor and parser for Markdown specifications.

Uses PyYAML (`yaml.safe_load`) when available, and falls back to a strict
Python-stdlib YAML subset parser covering the frontmatter types required by
`schemas/language_spec.schema.json` (strings, booleans, numbers, block lists,
inline lists, and comments).
"""

from __future__ import annotations

from dataclasses import dataclass
import datetime as _dt
import re
from typing import Any


class FrontmatterError(ValueError):
    """Raised when YAML frontmatter is missing or syntactically invalid."""


@dataclass(frozen=True)
class ParsedMarkdown:
    """Split representation of a Markdown document with optional frontmatter."""

    frontmatter: dict[str, Any] | None
    body: str
    body_start_line: int


def _normalize_yaml_value(val: Any) -> Any:
    """Convert PyYAML date/datetime objects to ISO strings for JSON Schema compatibility."""
    if isinstance(val, (_dt.date, _dt.datetime)):
        return val.isoformat()[:10]
    if isinstance(val, list):
        return [_normalize_yaml_value(item) for item in val]
    if isinstance(val, dict):
        return {str(k): _normalize_yaml_value(v) for k, v in val.items()}
    return val


def _parse_scalar(raw: str) -> Any:
    """Parse a single YAML scalar token."""
    text = raw.strip()
    if not text:
        return ""

    # Strip trailing inline comment outside quotes
    if text[0] in ("'", '"'):
        quote = text[0]
        if len(text) >= 2 and text[-1] == quote:
            inner = text[1:-1]
            if quote == '"':
                inner = inner.replace('\\"', '"').replace("\\\\", "\\")
            return inner
        raise FrontmatterError(f"Unterminated quoted string: {text}")

    # Remove unquoted inline comment
    comment_idx = text.find(" #")
    if comment_idx != -1:
        text = text[:comment_idx].strip()

    # Inline list syntax: [a, b, c]
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        items: list[Any] = []
        for part in _split_inline_list(inner):
            items.append(_parse_scalar(part))
        return items

    lower = text.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if lower in ("null", "~"):
        return None

    if re.fullmatch(r"-?[0-9]+", text):
        return int(text)
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", text):
        # Preserve version-like or date-like strings? Only 1 dot is a float;
        # semver (1.0.0) has two dots and stays string.
        return float(text)

    return text


def _split_inline_list(inner: str) -> list[str]:
    """Split comma-separated items inside `[...]` respecting quotes."""
    parts: list[str] = []
    buf: list[str] = []
    in_quote: str | None = None
    for ch in inner:
        if in_quote:
            buf.append(ch)
            if ch == in_quote:
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
                buf.append(ch)
            elif ch == ",":
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    return parts


def _parse_yaml_stdlib(yaml_text: str) -> dict[str, Any]:
    """Parse a flat/list YAML mapping using pure Python stdlib."""
    data: dict[str, Any] = {}
    current_list_key: str | None = None

    for lineno, raw_line in enumerate(yaml_text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Block list item: "  - value"
        if stripped.startswith("- "):
            if current_list_key is None:
                raise FrontmatterError(
                    f"YAML line {lineno}: list item found without a parent key"
                )
            item_val = _parse_scalar(stripped[2:])
            data[current_list_key].append(item_val)
            continue

        if ":" not in raw_line:
            raise FrontmatterError(
                f"YAML line {lineno}: expected 'key: value', got {raw_line!r}"
            )

        key_part, val_part = raw_line.split(":", 1)
        key = key_part.strip()
        if not key or " " in key:
            raise FrontmatterError(f"YAML line {lineno}: invalid key {key_part!r}")

        val_stripped = val_part.strip()
        if not val_stripped or val_stripped.startswith("#"):
            data[key] = []
            current_list_key = key
        else:
            data[key] = _parse_scalar(val_stripped)
            current_list_key = None

    return data


def parse_yaml_mapping(yaml_text: str) -> dict[str, Any]:
    """Parse YAML frontmatter text into a Python dictionary."""
    try:
        import yaml  # type: ignore[import-not-found]
    except ImportError:
        return _parse_yaml_stdlib(yaml_text)

    try:
        loaded = yaml.safe_load(yaml_text)
    except Exception as exc:  # pragma: no cover - PyYAML error branch
        raise FrontmatterError(f"Invalid YAML frontmatter: {exc}") from exc

    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise FrontmatterError("YAML frontmatter must be a mapping/object.")
    return _normalize_yaml_value(loaded)


def extract_frontmatter(markdown_text: str) -> ParsedMarkdown:
    """Extract leading YAML frontmatter (`--- ... ---`) from a Markdown string."""
    normalized = markdown_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")

    if not lines or lines[0].strip() != "---":
        return ParsedMarkdown(frontmatter=None, body=normalized, body_start_line=1)

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break

    if end_idx is None:
        raise FrontmatterError("Unclosed YAML frontmatter block (missing closing '---').")

    yaml_block = "\n".join(lines[1:end_idx])
    parsed = parse_yaml_mapping(yaml_block)
    body = "\n".join(lines[end_idx + 1 :])
    return ParsedMarkdown(
        frontmatter=parsed,
        body=body,
        body_start_line=end_idx + 2,
    )
