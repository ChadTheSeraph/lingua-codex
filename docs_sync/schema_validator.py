"""Strict schema and Markdown structure validator for Lingua Codex specs.

Validates:
1. YAML frontmatter presence and strict conformance to `language_spec.schema.json`
   (uses `jsonschema` when installed, with a full stdlib Draft 2020-12 subset
   fallback so validation always runs without external dependencies).
2. H1 document title matches frontmatter `title`.
3. Required Markdown H2 section headings exist in canonical order.
4. Lingua Codex Human Audit Rule inside fenced `lcx` code blocks when
   `audit_rule_enforced` is true (default).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any

from .frontmatter import FrontmatterError, extract_frontmatter

DEFAULT_REQUIRED_HEADINGS: tuple[str, ...] = (
    "## 1. Scope & Purpose",
    "## 2. Normative Specification",
    "## 3. Syntax & Examples",
    "## 4. Compatibility & Constraints",
    "## 5. Changelog",
)


@dataclass(frozen=True)
class ValidationIssue:
    """A single schema or structural validation diagnostic."""

    code: str
    message: str
    severity: str = "error"  # "error" | "warning"
    line: int | None = None
    field_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "line": self.line,
            "field_path": self.field_path,
        }


@dataclass
class FileValidationResult:
    """Validation result for a single Markdown file."""

    path: Path
    strict_schema: bool
    frontmatter: dict[str, Any] | None = None
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path).replace("\\", "/"),
            "strict_schema": self.strict_schema,
            "valid": self.is_valid,
            "spec_id": (self.frontmatter or {}).get("spec_id"),
            "version": (self.frontmatter or {}).get("version"),
            "issues": [i.to_dict() for i in self.issues],
        }


def load_json_schema(schema_path: Path) -> dict[str, Any]:
    """Load the JSON Schema file from disk."""
    with schema_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _check_json_type(value: Any, expected_type: str) -> bool:
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "null":
        return value is None
    return True


def _validate_against_schema_stdlib(
    instance: Any,
    schema: dict[str, Any],
    path: str = "$",
) -> list[ValidationIssue]:
    """Validate an object against the Draft 2020-12 JSON Schema subset."""
    issues: list[ValidationIssue] = []

    expected_type = schema.get("type")
    if expected_type and not _check_json_type(instance, expected_type):
        issues.append(
            ValidationIssue(
                code="SCHEMA_TYPE",
                field_path=path,
                message=(
                    f"Field '{path}' expected type '{expected_type}', "
                    f"got {type(instance).__name__}."
                ),
            )
        )
        return issues

    if "enum" in schema and instance not in schema["enum"]:
        issues.append(
            ValidationIssue(
                code="SCHEMA_ENUM",
                field_path=path,
                message=(
                    f"Field '{path}' value {instance!r} is not one of "
                    f"{schema['enum']}."
                ),
            )
        )

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            issues.append(
                ValidationIssue(
                    code="SCHEMA_MIN_LENGTH",
                    field_path=path,
                    message=(
                        f"Field '{path}' length {len(instance)} is less than "
                        f"minLength {schema['minLength']}."
                    ),
                )
            )
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            issues.append(
                ValidationIssue(
                    code="SCHEMA_MAX_LENGTH",
                    field_path=path,
                    message=(
                        f"Field '{path}' length {len(instance)} exceeds "
                        f"maxLength {schema['maxLength']}."
                    ),
                )
            )
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            issues.append(
                ValidationIssue(
                    code="SCHEMA_PATTERN",
                    field_path=path,
                    message=(
                        f"Field '{path}' value {instance!r} does not match "
                        f"required pattern {schema['pattern']!r}."
                    ),
                )
            )

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            issues.append(
                ValidationIssue(
                    code="SCHEMA_MIN_ITEMS",
                    field_path=path,
                    message=(
                        f"Field '{path}' has {len(instance)} items; "
                        f"minimum required is {schema['minItems']}."
                    ),
                )
            )
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(instance):
                issues.extend(
                    _validate_against_schema_stdlib(
                        item, item_schema, path=f"{path}[{idx}]"
                    )
                )

    if isinstance(instance, dict):
        required_keys = schema.get("required", [])
        for req_key in required_keys:
            if req_key not in instance:
                issues.append(
                    ValidationIssue(
                        code="SCHEMA_REQUIRED",
                        field_path=f"{path}.{req_key}",
                        message=f"Missing required frontmatter field '{req_key}'.",
                    )
                )

        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in properties:
                    issues.append(
                        ValidationIssue(
                            code="SCHEMA_ADDITIONAL_PROPERTY",
                            field_path=f"{path}.{key}",
                            message=(
                                f"Unexpected frontmatter field '{key}' is not "
                                "permitted by strict schema."
                            ),
                        )
                    )

        for key, prop_schema in properties.items():
            if key in instance and isinstance(prop_schema, dict):
                issues.extend(
                    _validate_against_schema_stdlib(
                        instance[key], prop_schema, path=f"{path}.{key}"
                    )
                )

    return issues


def validate_frontmatter_schema(
    frontmatter: dict[str, Any],
    schema: dict[str, Any],
) -> list[ValidationIssue]:
    """Validate frontmatter dict against JSON Schema (jsonschema or stdlib)."""
    try:
        import jsonschema  # type: ignore[import-not-found]
    except ImportError:
        return _validate_against_schema_stdlib(frontmatter, schema)

    validator_cls = jsonschema.validators.validator_for(schema)
    validator = validator_cls(schema)
    issues: list[ValidationIssue] = []
    for err in sorted(validator.iter_errors(frontmatter), key=lambda e: list(e.path)):
        field_path = "$." + ".".join(str(p) for p in err.path) if err.path else "$"
        issues.append(
            ValidationIssue(
                code="SCHEMA_VIOLATION",
                field_path=field_path,
                message=err.message,
            )
        )
    return issues


def _validate_markdown_structure(
    body: str,
    body_start_line: int,
    frontmatter: dict[str, Any],
    required_headings: tuple[str, ...],
) -> list[ValidationIssue]:
    """Enforce H1 title match, required H2 headings in order, and lcx NOTE audit."""
    issues: list[ValidationIssue] = []
    lines = body.splitlines()

    # 1. Extract headings outside fenced code blocks
    in_fence = False
    fence_lang = ""
    fence_lines: list[tuple[int, str]] = []
    h1_headings: list[tuple[int, str]] = []
    h2_headings: list[tuple[int, str]] = []
    lcx_blocks: list[list[tuple[int, str]]] = []

    for offset, line in enumerate(lines):
        lineno = body_start_line + offset
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_fence:
                in_fence = True
                fence_lang = stripped[3:].strip().lower()
                fence_lines = []
            else:
                if fence_lang in ("lcx", "lingua-codex"):
                    lcx_blocks.append(fence_lines)
                in_fence = False
                fence_lang = ""
                fence_lines = []
            continue

        if in_fence:
            fence_lines.append((lineno, line))
            continue

        if stripped.startswith("# ") and not stripped.startswith("## "):
            h1_headings.append((lineno, stripped[2:].strip()))
        elif stripped.startswith("## "):
            h2_headings.append((lineno, stripped))

    if in_fence:
        issues.append(
            ValidationIssue(
                code="MD_UNCLOSED_FENCE",
                message="Unclosed fenced code block (missing closing ```).",
            )
        )

    # 2. Check H1 matches frontmatter title
    expected_title = frontmatter.get("title")
    if not h1_headings:
        issues.append(
            ValidationIssue(
                code="MD_MISSING_H1",
                message="Document must include a top-level '# <title>' H1 heading.",
            )
        )
    else:
        first_h1_line, first_h1_text = h1_headings[0]
        if isinstance(expected_title, str) and first_h1_text != expected_title:
            issues.append(
                ValidationIssue(
                    code="MD_H1_MISMATCH",
                    line=first_h1_line,
                    message=(
                        f"H1 heading {first_h1_text!r} does not match "
                        f"frontmatter title {expected_title!r}."
                    ),
                )
            )

    # 3. Check required H2 sections exist and appear in canonical order
    found_h2_map = {text: lineno for lineno, text in h2_headings}
    last_seen_line = -1
    for req_heading in required_headings:
        if req_heading not in found_h2_map:
            issues.append(
                ValidationIssue(
                    code="MD_MISSING_SECTION",
                    message=f"Missing required section heading: '{req_heading}'.",
                )
            )
        else:
            heading_line = found_h2_map[req_heading]
            if heading_line < last_seen_line:
                issues.append(
                    ValidationIssue(
                        code="MD_SECTION_ORDER",
                        line=heading_line,
                        message=(
                            f"Section '{req_heading}' is out of canonical order."
                        ),
                    )
                )
            last_seen_line = max(last_seen_line, heading_line)

    # 4. Enforce Lingua Codex Human Audit Rule on ```lcx blocks
    enforce_audit = frontmatter.get("audit_rule_enforced", True)
    if enforce_audit:
        for block in lcx_blocks:
            non_empty = [
                (ln, txt.strip())
                for ln, txt in block
                if txt.strip() and not txt.strip().startswith("#")
            ]
            idx = 0
            while idx < len(non_empty):
                ln, txt = non_empty[idx]
                if txt.startswith("NOTE:"):
                    issues.append(
                        ValidationIssue(
                            code="LCX_ORPHAN_NOTE",
                            line=ln,
                            message="Orphan 'NOTE:' line without a preceding Lingua Codex line.",
                        )
                    )
                    idx += 1
                    continue
                if idx + 1 >= len(non_empty) or not non_empty[idx + 1][1].startswith("NOTE:"):
                    issues.append(
                        ValidationIssue(
                            code="LCX_MISSING_NOTE",
                            line=ln,
                            message=(
                                "Lingua Codex Human Audit Rule violation: "
                                f"line {ln} ({txt!r}) must be immediately followed by a 'NOTE:' line."
                            ),
                        )
                    )
                    idx += 1
                else:
                    note_body = non_empty[idx + 1][1][5:].strip()
                    if not note_body:
                        issues.append(
                            ValidationIssue(
                                code="LCX_EMPTY_NOTE",
                                line=non_empty[idx + 1][0],
                                message="Empty 'NOTE:' line is not permitted.",
                            )
                        )
                    idx += 2

    return issues


def validate_markdown_file(
    file_path: Path,
    schema: dict[str, Any],
    *,
    strict_schema: bool = True,
    required_headings: tuple[str, ...] = DEFAULT_REQUIRED_HEADINGS,
) -> FileValidationResult:
    """Validate a Markdown file according to strict or general documentation rules."""
    result = FileValidationResult(path=file_path, strict_schema=strict_schema)

    if not file_path.is_file():
        result.issues.append(
            ValidationIssue(
                code="FILE_NOT_FOUND",
                message=f"File not found: {file_path}",
            )
        )
        return result

    text = file_path.read_text(encoding="utf-8")
    if not text.strip():
        result.issues.append(
            ValidationIssue(
                code="MD_EMPTY_FILE",
                message="Markdown file is empty.",
            )
        )
        return result

    if not strict_schema:
        # Basic sanity check for non-spec Markdown files
        return result

    try:
        parsed = extract_frontmatter(text)
    except FrontmatterError as exc:
        result.issues.append(
            ValidationIssue(
                code="FRONTMATTER_SYNTAX",
                line=1,
                message=str(exc),
            )
        )
        return result

    if parsed.frontmatter is None:
        result.issues.append(
            ValidationIssue(
                code="FRONTMATTER_MISSING",
                line=1,
                message=(
                    "Strict language specification must begin with a YAML "
                    "frontmatter block delimited by '---'."
                ),
            )
        )
        return result

    result.frontmatter = parsed.frontmatter
    result.issues.extend(validate_frontmatter_schema(parsed.frontmatter, schema))
    result.issues.extend(
        _validate_markdown_structure(
            parsed.body,
            parsed.body_start_line,
            parsed.frontmatter,
            required_headings,
        )
    )
    return result
