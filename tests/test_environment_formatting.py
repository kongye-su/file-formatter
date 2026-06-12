"""Tests for environment formatting within display math."""
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import format_math_blocks


class BasicEnvironmentFormattingTests(unittest.TestCase):
    def test_single_array_environment_with_indentation(self):
        original = "$$\n\\begin{array}{c} a \\\\ b \\end{array}\n$$\n"
        expected = "$$\n\t\\begin{array}{c}\n\t\ta\\\\ \n\t\tb\n\t\\end{array}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_environment_content_indented_deeper_than_delimiters(self):
        original = "$$\n\\begin{cases} a & x > 0 \\\\ b & x \\le 0 \\end{cases}\n$$\n"
        expected = "$$\n\t\\begin{cases}\n\t\ta & x > 0\\\\ \n\t\tb & x \\le 0\n\t\\end{cases}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_environment_with_text_before(self):
        original = "$$\nx = \\begin{array}{c} a \\\\ b \\end{array}\n$$\n"
        expected = "$$\n\tx =\n\t\\begin{array}{c}\n\t\ta\\\\ \n\t\tb\n\t\\end{array}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_environment_with_text_after(self):
        original = "$$\n\\begin{array}{c} a \\\\ b \\end{array} + y\n$$\n"
        expected = "$$\n\t\\begin{array}{c}\n\t\ta\\\\ \n\t\tb\n\t\\end{array}\n\t+ y\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)


class NestedEnvironmentTests(unittest.TestCase):
    def test_two_level_nesting(self):
        original = "$$\n\\begin{array}{c} \\begin{pmatrix} 1 \\\\ 2 \\end{pmatrix} \\end{array}\n$$\n"
        expected = (
            "$$\n"
            "\t\\begin{array}{c}\n"
            "\t\t\\begin{pmatrix}\n"
            "\t\t\t1\\\\ \n"
            "\t\t\t2\n"
            "\t\t\\end{pmatrix}\n"
            "\t\\end{array}\n"
            "$$\n"
        )
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_three_level_nesting(self):
        original = "$$\n\\begin{array}{c} \\begin{cases} \\begin{pmatrix} x \\end{pmatrix} \\end{cases} \\end{array}\n$$\n"
        expected = (
            "$$\n"
            "\t\\begin{array}{c}\n"
            "\t\t\\begin{cases}\n"
            "\t\t\t\\begin{pmatrix}\n"
            "\t\t\t\tx\n"
            "\t\t\t\\end{pmatrix}\n"
            "\t\t\\end{cases}\n"
            "\t\\end{array}\n"
            "$$\n"
        )
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_sibling_environments_at_same_level(self):
        original = "$$\n\\begin{array}{cc} \\begin{pmatrix} 1 \\end{pmatrix} & \\begin{cases} a \\end{cases} \\end{array}\n$$\n"
        expected = (
            "$$\n"
            "\t\\begin{array}{cc}\n"
            "\t\t\\begin{pmatrix}\n"
            "\t\t\t1\n"
            "\t\t\\end{pmatrix}\n"
            "\t\t&\n"
            "\t\t\\begin{cases}\n"
            "\t\t\ta\n"
            "\t\t\\end{cases}\n"
            "\t\\end{array}\n"
            "$$\n"
        )
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)


class EnvironmentNameMatchingTests(unittest.TestCase):
    def test_lenient_star_matching_begin_star_end_no_star(self):
        original = "$$\n\\begin{aligned*} a \\\\ b \\end{aligned}\n$$\n"
        expected = "$$\n\t\\begin{aligned*}\n\t\ta\\\\ \n\t\tb\n\t\\end{aligned}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_mismatched_environment_names_raises(self):
        original = "$$\n\\begin{array} content \\end{matrix}\n$$\n"
        with self.assertRaises(ValueError) as ctx:
            format_math_blocks.format_text(original)
        self.assertIn("array", str(ctx.exception))

    def test_unclosed_environment_raises(self):
        original = "$$\n\\begin{gather} x = y\n$$\n"
        with self.assertRaises(ValueError) as ctx:
            format_math_blocks.format_text(original)
        self.assertIn("gather", str(ctx.exception))


class EdgeCaseTests(unittest.TestCase):
    def test_empty_environment(self):
        original = "$$\n\\begin{array}{c}\\end{array}\n$$\n"
        expected = "$$\n\t\\begin{array}{c}\n\t\\end{array}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_consecutive_environments_no_space_between(self):
        original = "$$\n\\begin{array}{c} a \\end{array}\\begin{cases} b \\end{cases}\n$$\n"
        expected = (
            "$$\n"
            "\t\\begin{array}{c}\n"
            "\t\ta\n"
            "\t\\end{array}\n"
            "\t\\begin{cases}\n"
            "\t\tb\n"
            "\t\\end{cases}\n"
            "$$\n"
        )
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_environment_at_formula_start(self):
        original = "$$\n\\begin{cases} a \\\\ b \\end{cases} tail\n$$\n"
        expected = "$$\n\t\\begin{cases}\n\t\ta\\\\ \n\t\tb\n\t\\end{cases}\n\ttail\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_environment_at_formula_end(self):
        original = "$$\nhead \\begin{cases} a \\\\ b \\end{cases}\n$$\n"
        expected = "$$\n\thead\n\t\\begin{cases}\n\t\ta\\\\ \n\t\tb\n\t\\end{cases}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)


class InteractionWithExistingFeaturesTests(unittest.TestCase):
    def test_line_breaks_within_environment_preserved(self):
        original = "$$\n\\begin{array}{c} a \\\\ b \\cr c \\end{array}\n$$\n"
        expected = "$$\n\t\\begin{array}{c}\n\t\ta\\\\ \n\t\tb\\cr \n\t\tc\n\t\\end{array}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_trailing_punctuation_removed_only_at_outermost_level(self):
        original = "$$\n\\begin{cases} a, \\end{cases},\n$$\n"
        # Inner comma preserved, outer comma removed
        expected = "$$\n\t\\begin{cases}\n\t\ta,\n\t\\end{cases}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)

    def test_non_environment_text_still_joins_lines(self):
        original = "$$\na + b\nc + d \\begin{array}{c} x \\end{array}\n$$\n"
        expected = "$$\n\ta + b c + d\n\t\\begin{array}{c}\n\t\tx\n\t\\end{array}\n$$\n"
        result = format_math_blocks.format_text(original)
        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
