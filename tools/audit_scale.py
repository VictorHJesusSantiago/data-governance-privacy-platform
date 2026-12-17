"""Audit first-party code files against the requested per-file and total scale."""

from __future__ import annotations

import argparse
import ast
import io
import json
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


MINIMUM_FILES = 1001
MINIMUM_EFFECTIVE_LINES = 101
MIN_EFFECTIVE_LINES = MINIMUM_EFFECTIVE_LINES
CODE_SUFFIXES = frozenset({".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".html", ".css", ".sh", ".ps1", ".sql"})
IGNORED_DIRECTORIES = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "build",
        "dist",
        "target",
        "bin",
        "obj",
        "coverage",
        ".state",
        "var",
    }
)


@dataclass(frozen=True, slots=True)
class FileResult:
    """One reproducible source-path classification from the local scan."""

    path: str
    effective_lines: int
    meets_line_limit: bool

    @property
    def qualifies(self) -> bool:
        """Compatibility name used by reports and direct test assertions."""

        return self.meets_line_limit


FileMetric = FileResult


def _preserve_newlines(value: str) -> str:
    """Replace removed comment content while retaining physical line numbers."""

    return "".join("\n" if character == "\n" else " " for character in value)


def _strip_c_style_comments(source: str) -> str:
    """Remove JS/CSS/SQL line and block comments without erasing string literals."""

    output: list[str] = []
    index = 0
    quote: str | None = None
    escaped = False
    while index < len(source):
        character = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if quote is not None:
            output.append(character)
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == quote:
                quote = None
            index += 1
            continue
        if character in {"'", '"', "`"}:
            quote = character
            output.append(character)
            index += 1
            continue
        if character == "/" and following == "/":
            end = source.find("\n", index)
            if end < 0:
                output.append(_preserve_newlines(source[index:]))
                break
            output.append(_preserve_newlines(source[index:end]))
            index = end
            continue
        if character == "/" and following == "*":
            end = source.find("*/", index + 2)
            if end < 0:
                output.append(_preserve_newlines(source[index:]))
                break
            end += 2
            output.append(_preserve_newlines(source[index:end]))
            index = end
            continue
        output.append(character)
        index += 1
    return "".join(output)


def _strip_html_comments(source: str) -> str:
    """Remove multiline HTML comments while keeping text between element tags."""

    output: list[str] = []
    index = 0
    while index < len(source):
        start = source.find("<!--", index)
        if start < 0:
            output.append(source[index:])
            break
        output.append(source[index:start])
        end = source.find("-->", start + 4)
        if end < 0:
            output.append(_preserve_newlines(source[start:]))
            break
        end += 3
        output.append(_preserve_newlines(source[start:end]))
        index = end
    return "".join(output)


def _docstring_lines(source: str) -> set[int]:
    """Identify documentation strings that should not inflate code totals."""

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    result: set[int] = set()
    scopes = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    for node in ast.walk(tree):
        if not isinstance(node, scopes) or not node.body:
            continue
        first = node.body[0]
        if not isinstance(first, ast.Expr) or not isinstance(first.value, ast.Constant):
            continue
        if not isinstance(first.value.value, str):
            continue
        result.update(range(first.lineno, getattr(first, "end_lineno", first.lineno) + 1))
    return result


def _python_effective_lines(source: str) -> int:
    """Count token-bearing physical lines other than comments or docstrings."""

    ignored = {
        tokenize.ENCODING,
        tokenize.ENDMARKER,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.NEWLINE,
        tokenize.NL,
        tokenize.COMMENT,
    }
    active_lines: set[int] = set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in ignored:
            continue
        start_line, end_line = token.start[0], token.end[0]
        active_lines.update(range(start_line, end_line + 1))
    active_lines.difference_update(_docstring_lines(source))
    return len(active_lines)


def count_effective_lines(path: Path) -> int:
    """Count nonblank, noncomment source lines using a language-aware scanner."""

    source = path.read_text(encoding="utf-8", errors="replace")
    suffix = path.suffix.casefold()
    if suffix in {".py", ".pyw"}:
        try:
            return _python_effective_lines(source)
        except (tokenize.TokenError, IndentationError):
            return sum(bool(line.strip()) and not line.lstrip().startswith("#") for line in source.splitlines())
    if suffix == ".html":
        uncommented = _strip_html_comments(source)
    elif suffix in {".js", ".mjs", ".cjs", ".ts", ".tsx", ".css", ".sql"}:
        uncommented = _strip_c_style_comments(source)
    elif suffix in {".sh", ".ps1"}:
        uncommented = "\n".join(line for line in source.splitlines() if not line.lstrip().startswith("#"))
    else:
        uncommented = source
    return sum(bool(line.strip()) for line in uncommented.splitlines())


def effective_lines(path: Path) -> int:
    """Public line counter used by file-scope tests."""

    return count_effective_lines(path)


def remove_c_like_comments(source: str, suffix: str = ".js") -> list[str]:
    """Remove comments from source text while preserving its line structure."""

    if suffix.casefold() == ".html":
        uncommented = _strip_html_comments(source)
    else:
        uncommented = _strip_c_style_comments(source)
    return uncommented.splitlines()


def is_first_party_code(path: Path, root: Path) -> bool:
    """Exclude ignored output directories and non-code resources from the audit."""

    if path.suffix.casefold() not in CODE_SUFFIXES or path.is_symlink():
        return False
    try:
        relative_parts = path.relative_to(root).parts
    except ValueError:
        return False
    return not any(part.casefold() in IGNORED_DIRECTORIES for part in relative_parts[:-1])


def audit(root: Path) -> tuple[list[FileResult], dict[str, object]]:
    """Scan the requested project only and calculate both hard thresholds."""

    resolved_root = root.resolve(strict=True)
    paths = sorted(
        (path for path in resolved_root.rglob("*") if path.is_file() and is_first_party_code(path, resolved_root)),
        key=lambda path: path.relative_to(resolved_root).as_posix().casefold(),
    )
    records: list[FileResult] = []
    for path in paths:
        line_count = count_effective_lines(path)
        records.append(
            FileResult(
                path=path.relative_to(resolved_root).as_posix(),
                effective_lines=line_count,
                meets_line_limit=line_count >= MINIMUM_EFFECTIVE_LINES,
            )
        )
    below = [record for record in records if not record.meets_line_limit]
    qualifying = len(records) - len(below)
    summary: dict[str, object] = {
        "root": str(resolved_root),
        "counted_first_party_files": len(records),
        "files_at_least_101_effective_lines": qualifying,
        "files_below_101_effective_lines": len(below),
        "minimum_required_files": MINIMUM_FILES,
        "minimum_effective_lines_per_file": MINIMUM_EFFECTIVE_LINES,
        "all_files_meet_line_limit": not below,
        "scale_requirement_met": len(records) >= MINIMUM_FILES and not below,
    }
    return records, summary


def discover_files(root: Path) -> list[Path]:
    """Return deterministic eligible paths under one explicit project root."""

    resolved_root = root.resolve(strict=True)
    return sorted(
        (path for path in resolved_root.rglob("*") if path.is_file() and is_first_party_code(path, resolved_root)),
        key=lambda path: path.relative_to(resolved_root).as_posix().casefold(),
    )


def measure(root: Path) -> list[FileResult]:
    """Return file metrics without filtering short source or test files."""

    records, _ = audit(root)
    return records


def summary(records: Iterable[FileResult]) -> dict[str, object]:
    """Recalculate exact totals from a supplied file list."""

    items = list(records)
    qualifying = sum(record.meets_line_limit for record in items)
    below = len(items) - qualifying
    return {
        "eligible_files": len(items),
        "qualifying_files": qualifying,
        "below_line_limit": below,
        "counted_first_party_files": len(items),
        "files_at_least_101_effective_lines": qualifying,
        "files_below_101_effective_lines": below,
        "minimum_required_files": MINIMUM_FILES,
        "minimum_effective_lines": MINIMUM_EFFECTIVE_LINES,
        "minimum_effective_lines_per_file": MINIMUM_EFFECTIVE_LINES,
        "all_files_meet_line_limit": below == 0,
        "scale_requirement_met": len(items) >= MINIMUM_FILES and below == 0,
    }


def render_text(records: Iterable[FileResult], summary_values: dict[str, object] | None = None) -> str:
    """Render every counted path with an explicit pass or below-limit label."""

    totals = summary_values or summary(records)
    eligible = totals.get("eligible_files", totals.get("counted_first_party_files", 0))
    qualifying = totals.get("qualifying_files", totals.get("files_at_least_101_effective_lines", 0))
    below = totals.get("below_line_limit", totals.get("files_below_101_effective_lines", 0))
    lines = [
        f"{('PASS' if record.meets_line_limit else 'BELOW'):<5} {record.effective_lines:>5}  {record.path}"
        for record in records
    ]
    lines.extend(
        [
            "",
            f"Eligible first-party code files: {eligible}",
            f"Files with at least 101 effective lines: {qualifying}",
            f"Files below 101 effective lines: {below}",
            f"Required files: {totals['minimum_required_files']}",
            f"Scale requirement met: {'yes' if totals['scale_requirement_met'] else 'no'}",
        ]
    )
    return "\n".join(lines)


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    """Accept one optional project root and a machine-readable output switch."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true", help="emit the file list and summary as JSON")
    parser.add_argument("--strict", action="store_true", help="return status 1 if the requested limits are unmet")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the audit and return a nonzero result when the requested scale is unmet."""

    arguments = parse_arguments(argv)
    records, totals = audit(arguments.root)
    if arguments.json:
        file_data = [
            {
                "path": record.path,
                "effective_lines": record.effective_lines,
                "meets_line_limit": record.meets_line_limit,
                "qualifies": record.meets_line_limit,
            }
            for record in records
        ]
        print(json.dumps({"files": file_data, "summary": totals}, indent=2))
    else:
        print(render_text(records, totals))
    return 0 if totals["scale_requirement_met"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
