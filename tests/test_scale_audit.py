"""Substantive checks for deterministic file discovery and effective-line audit."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
AUDITOR_PATH = PROJECT / "tools" / "audit_scale.py"
SPEC = importlib.util.spec_from_file_location("dgpp_scale_auditor", AUDITOR_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("scale auditor module could not be loaded")
AUDITOR = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = AUDITOR
SPEC.loader.exec_module(AUDITOR)


class ScaleAuditTests(unittest.TestCase):
    """Prove the auditor includes implementation and excludes generated output."""

    def test_real_tree_json_is_reproducible_and_self_reporting(self):
        first = subprocess.run(
            [sys.executable, str(AUDITOR_PATH), "--json"],
            cwd=PROJECT,
            check=False,
            capture_output=True,
            text=True,
        )
        second = subprocess.run(
            [sys.executable, str(AUDITOR_PATH), "--json"],
            cwd=PROJECT,
            check=False,
            capture_output=True,
            text=True,
        )
        report = json.loads(first.stdout)
        repeat = json.loads(second.stdout)
        self.assertEqual(report, repeat)
        self.assertGreater(report["summary"]["counted_first_party_files"], 0)
        paths = {item["path"] for item in report["files"]}
        self.assertIn("tools/audit_scale.py", paths)
        self.assertIn("tests/test_scale_audit.py", paths)
        expected_exit = 0 if report["summary"]["scale_requirement_met"] else 2
        self.assertEqual(expected_exit, first.returncode)
        self.assertEqual(expected_exit, second.returncode)

    def test_each_file_is_individually_classified_by_line_limit(self):
        metrics, totals = AUDITOR.audit(PROJECT)
        for metric in metrics:
            self.assertEqual(
                metric.effective_lines >= AUDITOR.MINIMUM_EFFECTIVE_LINES,
                metric.meets_line_limit,
                metric.path,
            )
        self.assertEqual(
            sum(metric.meets_line_limit for metric in metrics),
            totals["files_at_least_101_effective_lines"],
        )

    def test_temporary_scope_omits_dependency_and_build_directories(self):
        with tempfile.TemporaryDirectory(prefix="dgpp-audit-scope-") as directory:
            root = Path(directory)
            source = root / "src" / "feature.py"
            source.parent.mkdir(parents=True)
            source.write_text("\n".join(f"value_{index} = {index}" for index in range(110)))
            dependency = root / "src" / "node_modules" / "package" / "ignored.py"
            dependency.parent.mkdir(parents=True)
            dependency.write_text("\n".join(f"ignored_{index} = {index}" for index in range(140)))
            build = root / "src" / "build" / "generated.py"
            build.parent.mkdir(parents=True)
            build.write_text("\n".join(f"generated_{index} = {index}" for index in range(160)))
            records, totals = AUDITOR.audit(root)
            self.assertEqual(["src/feature.py"], [record.path for record in records])
            self.assertEqual(110, records[0].effective_lines)
            self.assertTrue(records[0].meets_line_limit)
            self.assertEqual(1, totals["files_at_least_101_effective_lines"])

    def test_python_comments_and_docstrings_do_not_inflate_implementation(self):
        source = (
            '"""module guide\n'
            'continued documentation\n'
            '"""\n'
            '# comment-only line\n'
            'def active(value):\n'
            '    """Function guide."""\n'
            '    # another comment\n'
            '    return value + 1  # inline explanation\n'
        )
        with tempfile.TemporaryDirectory(prefix="dgpp-python-lines-") as directory:
            path = Path(directory) / "sample.py"
            path.write_text(source, encoding="utf-8")
            self.assertEqual(2, AUDITOR.count_effective_lines(path))

    def test_javascript_strings_are_not_cut_at_url_or_comment_markers(self):
        source = "const endpoint = \"https://demo.invalid/a//b\"; // route\n"
        source += "const label = \"/* visible text */\";\n"
        source += "/* hidden\ncomment block */\n"
        lines = AUDITOR._strip_c_style_comments(source).splitlines()
        self.assertIn("https://demo.invalid/a//b", lines[0])
        self.assertIn("/* visible text */", lines[1])
        self.assertEqual("", lines[2].strip())
        self.assertEqual("", lines[3].strip())

    def test_css_comments_can_wrap_declarations_without_counting_comment_text(self):
        source = ".card { /* spacing */\n  padding: 8px;\n}\n/* note\nsecond note */\n"
        lines = AUDITOR._strip_c_style_comments(source).splitlines()
        self.assertEqual(".card {", lines[0].strip())
        self.assertEqual("  padding: 8px;", lines[1])
        self.assertFalse(lines[3].strip())
        self.assertFalse(lines[4].strip())

    def test_html_comments_do_not_count_as_template_code(self):
        source = "<main>\n<!-- hidden label\nmore hidden text -->\n<p>visible</p>\n</main>\n"
        lines = AUDITOR._strip_html_comments(source).splitlines()
        self.assertEqual("<main>", lines[0])
        self.assertEqual("", lines[1].strip())
        self.assertEqual("", lines[2].strip())
        self.assertEqual("<p>visible</p>", lines[3])
        self.assertEqual(3, sum(bool(line.strip()) for line in lines))

    def test_summary_and_text_output_include_failed_paths(self):
        metrics = [
            AUDITOR.FileResult("src/small.py", 4, False),
            AUDITOR.FileResult("tests/full.py", 120, True),
        ]
        totals = AUDITOR.summary(metrics)
        self.assertEqual(2, totals["counted_first_party_files"])
        self.assertEqual(1, totals["files_at_least_101_effective_lines"])
        self.assertEqual(1, totals["files_below_101_effective_lines"])
        self.assertFalse(totals["scale_requirement_met"])
        rendered = AUDITOR.render_text(metrics, totals)
        self.assertIn("src/small.py", rendered)
        self.assertIn("tests/full.py", rendered)
        self.assertIn("Files below 101 effective lines: 1", rendered)

    def test_json_cli_contains_per_file_effective_line_totals(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exit_code = AUDITOR.main(["--json"])
        report = json.loads(stdout.getvalue())
        expected_exit = 0 if report["summary"]["scale_requirement_met"] else 2
        self.assertEqual(expected_exit, exit_code)
        for item in report["files"]:
            self.assertGreaterEqual(item["effective_lines"], 0)
            self.assertIsInstance(item["qualifies"], bool)

    def test_command_parser_resolves_an_explicit_root(self):
        arguments = AUDITOR.parse_arguments(["--root", str(PROJECT), "--json"])
        self.assertEqual(PROJECT, arguments.root)
        self.assertTrue(arguments.json)

    def test_command_exit_status_matches_current_project_summary(self):
        _, totals = AUDITOR.audit(PROJECT)
        expected = 0 if totals["scale_requirement_met"] else 2
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            actual = AUDITOR.main(["--root", str(PROJECT), "--json", "--strict"])
        payload = json.loads(stdout.getvalue())
        self.assertEqual(expected, actual)
        self.assertEqual(totals, payload["summary"])


if __name__ == "__main__":
    unittest.main()
