import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "convert_eqalign_to_aligned.py"


class EqalignConverterTests(unittest.TestCase):
    def load_module(self):
        sys.path.insert(0, str(REPO_ROOT))
        try:
            return importlib.import_module("convert_eqalign_to_aligned")
        except ModuleNotFoundError as exc:
            self.fail(f"convert_eqalign_to_aligned module is missing: {exc}")

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_basic_eqalign_is_converted_to_aligned(self):
        converter = self.load_module()
        original = "\\eqalign{a &= b \\cr c &= d}"
        expected = "\\begin{aligned}a &= b \\cr c &= d\\end{aligned}"

        self.assertEqual(converter.convert_text(original), expected)

    def test_eqalign_body_allows_nested_tex_braces(self):
        converter = self.load_module()
        original = (
            "\\begin{equation}\n"
            "\\eqalign{\n"
            "\t& f\\left( {n + lN} \\right) = {1 \\over {\\sqrt N }} \\cr\n"
            "\t& = {e^{j{k \\over 2}{n^2}}}f\\left( n \\right) \\cr}\n"
            "\\end{equation}\n"
        )
        expected = (
            "\\begin{equation}\n"
            "\\begin{aligned}\n"
            "\t& f\\left( {n + lN} \\right) = {1 \\over {\\sqrt N }} \\cr\n"
            "\t& = {e^{j{k \\over 2}{n^2}}}f\\left( n \\right) \\cr\n"
            "\\end{aligned}\n"
            "\\end{equation}\n"
        )

        self.assertEqual(converter.convert_text(original), expected)

    def test_eqalign_allows_whitespace_before_opening_brace(self):
        converter = self.load_module()
        original = "Start\n\\eqalign   {\na &= b \\cr\n}\nEnd\n"
        expected = "Start\n\\begin{aligned}\na &= b \\cr\n\\end{aligned}\nEnd\n"

        self.assertEqual(converter.convert_text(original), expected)

    def test_multiple_eqalign_blocks_are_all_converted(self):
        converter = self.load_module()
        original = (
            "A\n"
            "\\eqalign{x &= y}\n"
            "B\n"
            "\\eqalign{m &= n}\n"
        )
        expected = (
            "A\n"
            "\\begin{aligned}x &= y\\end{aligned}\n"
            "B\n"
            "\\begin{aligned}m &= n\\end{aligned}\n"
        )

        self.assertEqual(converter.convert_text(original), expected)

    def test_eqalignno_is_left_unchanged(self):
        converter = self.load_module()
        original = "\\eqalignno{x &= y}\n"

        self.assertEqual(converter.convert_text(original), original)

    def test_leqalignno_is_left_unchanged(self):
        converter = self.load_module()
        original = "\\leqalignno{x &= y}\n"

        self.assertEqual(converter.convert_text(original), original)

    def test_missing_opening_brace_raises_clear_error(self):
        converter = self.load_module()

        with self.assertRaisesRegex(ValueError, r"Expected '\{' after \\eqalign\."):
            converter.convert_text("\\eqalign x &= y")

    def test_unclosed_eqalign_raises_clear_error(self):
        converter = self.load_module()

        with self.assertRaisesRegex(ValueError, r"Unclosed \\eqalign block\."):
            converter.convert_text("\\eqalign{a &= b")

    def test_cli_without_output_overwrites_input_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "input.tex"
            input_path.write_text("\\eqalign{a &= b}\n", encoding="utf-8")

            completed = self.run_cli(str(input_path))

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertEqual(
                input_path.read_text(encoding="utf-8"),
                "\\begin{aligned}a &= b\\end{aligned}\n",
            )

    def test_cli_output_flag_keeps_input_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / "input.tex"
            output_path = tmp_path / "output.tex"
            input_text = "\\eqalign{m &= n}\n"
            input_path.write_text(input_text, encoding="utf-8")

            completed = self.run_cli(str(input_path), "--output", str(output_path))

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertEqual(input_path.read_text(encoding="utf-8"), input_text)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "\\begin{aligned}m &= n\\end{aligned}\n",
            )

    def test_cli_reports_conversion_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "broken.tex"
            input_path.write_text("\\eqalign{a &= b\n", encoding="utf-8")

            completed = self.run_cli(str(input_path))

            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("Unclosed \\eqalign block.", completed.stderr)

    def test_cli_non_tex_file_is_left_unchanged(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "input.txt"
            input_text = "\\eqalign{a &= b}\n"
            input_path.write_text(input_text, encoding="utf-8")

            completed = self.run_cli(str(input_path))

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertEqual(input_path.read_text(encoding="utf-8"), input_text)

    def test_cli_non_tex_file_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / "input.md"
            output_path = tmp_path / "output.md"
            input_text = "\\eqalign{m &= n}\n"
            input_path.write_text(input_text, encoding="utf-8")

            completed = self.run_cli(str(input_path), "--output", str(output_path))

            self.assertEqual(completed.returncode, 0, msg=completed.stderr)
            self.assertEqual(input_path.read_text(encoding="utf-8"), input_text)
            self.assertFalse(output_path.exists())


if __name__ == "__main__":
    unittest.main()
