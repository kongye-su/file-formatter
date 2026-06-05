import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "convert_math_delimiters.py"


class ConvertMathDelimiterTests(unittest.TestCase):
    def load_module(self):
        sys.path.insert(0, str(REPO_ROOT))
        try:
            return importlib.import_module("convert_math_delimiters")
        except ModuleNotFoundError as exc:
            self.fail(f"convert_math_delimiters module is missing: {exc}")

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_md_suffix_converts_equation_environment_to_dollars(self):
        converter = self.load_module()
        original = "Before\n\\begin{equation}\na+b\n\\end{equation}\nAfter\n"
        expected = "Before\n$$\na+b\n$$\nAfter\n"

        self.assertEqual(converter.convert_text_for_suffix(original, ".md"), expected)

    def test_md_suffix_converts_equation_star_with_option_to_dollars(self):
        converter = self.load_module()
        original = (
            "Lead\n"
            "\\begin{equation*}[example]\n"
            "x = y\n"
            "\\end{equation*}\n"
            "Tail\n"
        )
        expected = "Lead\n$$\nx = y\n$$\nTail\n"

        self.assertEqual(converter.convert_text_for_suffix(original, ".md"), expected)

    def test_tex_suffix_converts_dollars_to_numbered_equation(self):
        converter = self.load_module()
        original = "Before\n$$\na+b\n$$\nAfter\n"
        expected = (
            "Before\n"
            "\\begin{equation}\n"
            "a+b\n"
            "\\end{equation}\n"
            "After\n"
        )

        self.assertEqual(converter.convert_text_for_suffix(original, ".tex"), expected)

    def test_tex_suffix_converts_dollars_at_start_without_leading_blank_line(self):
        converter = self.load_module()
        original = "$$\na+b\n$$\n"
        expected = "\\begin{equation}\na+b\n\\end{equation}\n"

        self.assertEqual(converter.convert_text_for_suffix(original, ".tex"), expected)

    def test_tex_suffix_keeps_adjacent_inline_dollar_before_display_block(self):
        converter = self.load_module()
        original = "$bx+c$$$ax+b$$\n"
        expected = "$bx+c$\n\\begin{equation}\nax+b\n\\end{equation}\n"

        self.assertEqual(converter.convert_text_for_suffix(original, ".tex"), expected)

    def test_unknown_suffix_is_rejected(self):
        converter = self.load_module()

        with self.assertRaisesRegex(ValueError, "Unsupported file suffix"):
            converter.convert_text_for_suffix("$$\na\n$$\n", ".txt")

    def test_cli_without_output_overwrites_input_file_based_on_suffix(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "input.tex"
            input_path.write_text("Text\n$$\na+b\n$$\n", encoding="utf-8")

            completed = self.run_cli(str(input_path))

            self.assertEqual(
                completed.returncode,
                0,
                msg=f"CLI failed with stderr: {completed.stderr}",
            )
            self.assertEqual(
                input_path.read_text(encoding="utf-8"),
                "Text\n\\begin{equation}\na+b\n\\end{equation}\n",
            )

    def test_cli_output_flag_keeps_input_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / "input.md"
            output_path = tmp_path / "output.md"
            input_text = "Text\n\\begin{equation}\na+b\n\\end{equation}\n"
            input_path.write_text(input_text, encoding="utf-8")

            completed = self.run_cli(str(input_path), "--output", str(output_path))

            self.assertEqual(
                completed.returncode,
                0,
                msg=f"CLI failed with stderr: {completed.stderr}",
            )
            self.assertEqual(input_path.read_text(encoding="utf-8"), input_text)
            self.assertEqual(output_path.read_text(encoding="utf-8"), "Text\n$$\na+b\n$$\n")


if __name__ == "__main__":
    unittest.main()
