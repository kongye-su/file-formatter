import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "format_math_blocks.py"


class FormatterTests(unittest.TestCase):
    def load_module(self):
        sys.path.insert(0, str(REPO_ROOT))
        try:
            return importlib.import_module("format_math_blocks")
        except ModuleNotFoundError as exc:
            self.fail(f"format_math_blocks module is missing: {exc}")

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_dollar_block_joins_internal_lines_with_single_space(self):
        formatter = self.load_module()
        original = "Para\n\n$$\na+b\n\n c+d\n$$\n\nTail\n"
        expected = "Para\n$$\na+b c+d\n$$\n\nTail\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_double_backslash_splits_into_lines(self):
        formatter = self.load_module()
        original = "$$\na\\\\\nb\n$$\n"
        expected = "$$\na \\\\ \nb\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_mid_line_double_backslash_also_breaks(self):
        formatter = self.load_module()
        original = "$$\na \\\\ b\n$$\n"
        expected = "$$\na \\\\ \nb\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_single_backslash_does_not_break(self):
        formatter = self.load_module()
        original = "$$\n\\frac{a}{b}\n+ c\n$$\n"
        expected = "$$\n\\frac{a}{b} + c\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_intra_line_multiple_spaces_preserved(self):
        formatter = self.load_module()
        original = "$$\na  +  b\n$$\n"
        expected = "$$\na  +  b\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_cr_splits_into_lines_and_is_preserved(self):
        formatter = self.load_module()
        original = "$$\na \\cr b\n$$\n"
        expected = "$$\na \\cr \nb\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_cr_with_newline_around_marker(self):
        formatter = self.load_module()
        original = "$$\na\n\\cr\nb\n$$\n"
        expected = "$$\na \\cr \nb\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_trailing_comma_is_removed(self):
        formatter = self.load_module()
        original = "$$\nx = y,\n$$\n"
        expected = "$$\nx = y\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_trailing_period_is_removed(self):
        formatter = self.load_module()
        original = "$$\nx = y.\n$$\n"
        expected = "$$\nx = y\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_trailing_thinspace_command_is_preserved(self):
        formatter = self.load_module()
        original = "$$\nx = y\\,\n$$\n"
        expected = "$$\nx = y\\,\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_multiple_trailing_punctuation_is_removed(self):
        formatter = self.load_module()
        original = "$$\nx = y.,\n$$\n"
        expected = "$$\nx = y\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_trailing_punctuation_with_space_before_close(self):
        formatter = self.load_module()
        original = "$$\nx = y ,  \n$$\n"
        expected = "$$\nx = y\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_internal_punctuation_is_not_removed(self):
        formatter = self.load_module()
        original = "$$\na, b = c\n$$\n"
        expected = "$$\na, b = c\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_control_word_starting_with_cr_does_not_break(self):
        formatter = self.load_module()
        original = "$$\n\\create x\ny\n$$\n"
        expected = "$$\n\\create x y\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_inline_before_display_adjacent_dollars(self):
        formatter = self.load_module()
        original = "$a$$$b$$\n"
        expected = "$a$\n$$\nb\n$$\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_display_before_inline_adjacent_dollars(self):
        formatter = self.load_module()
        original = "$$a$$$b$"
        expected = "$$\na\n$$\n$b$"
        self.assertEqual(formatter.format_text(original), expected)

    def test_inline_math_with_internal_newline_is_not_rewritten(self):
        formatter = self.load_module()
        original = "x $a +\nb$ y\n"
        expected = "x $a +\nb$ y\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_unclosed_inline_math_raises(self):
        formatter = self.load_module()
        with self.assertRaises(ValueError):
            formatter.format_text("text $a + b\n")

    def test_equation_environment_joins_internal_lines(self):
        formatter = self.load_module()
        original = "\\begin{equation*}[opt]\nx\n= y\n\\end{equation*}\n"
        expected = "\\begin{equation*}[opt]\n\tx = y\n\\end{equation*}\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_dollar_block_splits_same_line_text_before_and_after_formula(self):
        formatter = self.load_module()
        original = "Before $$\na+b\n$$ after\n\nTail\n"
        expected = "Before\n$$\na+b\n$$\nafter\n\nTail\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_equation_block_with_star_and_option_is_split_and_preserves_trailing_blank_lines(self):
        formatter = self.load_module()
        original = (
            "Lead \\begin{equation*}[example]\n"
            "\n"
            "x = y\n"
            "   \n"
            "\\end{equation*} tail\n"
            "\n"
            "\n"
            "Next\n"
        )
        expected = (
            "Lead\n"
            "\\begin{equation*}[example]\n"
            "\tx = y\n"
            "\\end{equation*}\n"
            "tail\n"
            "\n"
            "\n"
            "Next\n"
        )
        self.assertEqual(formatter.format_text(original), expected)

    def test_dollar_block_preserves_blank_lines_after_closing_marker(self):
        formatter = self.load_module()
        original = "Lead\n$$\na+b\n$$\n\n\nNext\n"
        expected = "Lead\n$$\na+b\n$$\n\n\nNext\n"
        self.assertEqual(formatter.format_text(original), expected)

    def test_cli_without_output_overwrites_input_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / "input.txt"
            input_path.write_text("Lead $$\na+b\n\n$$ tail\n", encoding="utf-8")

            completed = self.run_cli(str(input_path))

            self.assertEqual(
                completed.returncode,
                0,
                msg=f"CLI failed with stderr: {completed.stderr}",
            )
            self.assertEqual(
                input_path.read_text(encoding="utf-8"),
                "Lead\n$$\na+b\n$$\ntail\n",
            )

    def test_output_flag_writes_new_file_and_keeps_input(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / "input.txt"
            output_path = tmp_path / "output.txt"
            input_text = "Text $$\na+b\n\n$$ end\n"
            input_path.write_text(input_text, encoding="utf-8")

            completed = self.run_cli(str(input_path), "--output", str(output_path))

            self.assertEqual(
                completed.returncode,
                0,
                msg=f"CLI failed with stderr: {completed.stderr}",
            )
            self.assertEqual(input_path.read_text(encoding="utf-8"), input_text)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "Text\n$$\na+b\n$$\nend\n",
            )


if __name__ == "__main__":
    unittest.main()
