"""Tests for environment parsing helper functions."""
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import format_math_blocks


class EnvironmentHelperTests(unittest.TestCase):
    def test_strip_star_removes_trailing_asterisk(self):
        self.assertEqual(format_math_blocks._strip_star("aligned*"), "aligned")
        self.assertEqual(format_math_blocks._strip_star("equation*"), "equation")

    def test_strip_star_leaves_non_star_unchanged(self):
        self.assertEqual(format_math_blocks._strip_star("array"), "array")
        self.assertEqual(format_math_blocks._strip_star("cases"), "cases")

    def test_strip_star_handles_empty_string(self):
        self.assertEqual(format_math_blocks._strip_star(""), "")

    def test_find_matching_end_simple_case(self):
        text = r"\begin{array} content \end{array}"
        pos, marker = format_math_blocks._find_matching_end(text, 14, "array")
        self.assertEqual(pos, 22)
        self.assertEqual(marker, r"\end{array}")

    def test_find_matching_end_with_nested_same_name(self):
        text = r"\begin{array} \begin{array} inner \end{array} outer \end{array}"
        pos, marker = format_math_blocks._find_matching_end(text, 14, "array")
        self.assertEqual(pos, 52)
        self.assertEqual(marker, r"\end{array}")

    def test_find_matching_end_star_must_match(self):
        # Star must match exactly
        text = r"\begin{aligned*} content \end{aligned}"
        with self.assertRaises(ValueError) as ctx:
            format_math_blocks._find_matching_end(text, 17, "aligned*")
        self.assertIn("aligned*", str(ctx.exception))

    def test_find_matching_end_star_matched(self):
        # When star matches, it works
        text = r"\begin{aligned*} content \end{aligned*}"
        pos, marker = format_math_blocks._find_matching_end(text, 17, "aligned*")
        self.assertEqual(pos, 25)
        self.assertEqual(marker, r"\end{aligned*}")

    def test_find_matching_end_mismatched_names_raises(self):
        text = r"\begin{array} content \end{matrix}"
        with self.assertRaises(ValueError) as ctx:
            format_math_blocks._find_matching_end(text, 14, "array")
        self.assertIn("array", str(ctx.exception))

    def test_find_matching_end_unclosed_raises(self):
        text = r"\begin{array} content without end"
        with self.assertRaises(ValueError) as ctx:
            format_math_blocks._find_matching_end(text, 14, "array")
        self.assertIn("array", str(ctx.exception))


class SplitEnvironmentsTests(unittest.TestCase):
    def test_split_no_environments_returns_single_text(self):
        text = "plain text without environments"
        result = format_math_blocks._split_environments(text)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], text)

    def test_split_single_environment(self):
        text = r"x = \begin{array} a \\ b \end{array} + y"
        result = format_math_blocks._split_environments(text)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], "x = ")
        self.assertIsInstance(result[1], format_math_blocks._EnvironmentFragment)
        self.assertEqual(result[1].env_name, "array")
        self.assertEqual(result[1].begin_marker, r"\begin{array}")
        self.assertEqual(result[1].inner_content, r" a \\ b ")
        self.assertEqual(result[1].end_marker, r"\end{array}")
        self.assertEqual(result[2], " + y")

    def test_split_environment_at_start(self):
        text = r"\begin{cases} a \\ b \end{cases} tail"
        result = format_math_blocks._split_environments(text)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], "")
        self.assertIsInstance(result[1], format_math_blocks._EnvironmentFragment)
        self.assertEqual(result[2], " tail")

    def test_split_environment_at_end(self):
        text = r"lead \begin{gather} x \end{gather}"
        result = format_math_blocks._split_environments(text)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], "lead ")
        self.assertIsInstance(result[1], format_math_blocks._EnvironmentFragment)
        self.assertEqual(result[2], "")

    def test_split_consecutive_environments(self):
        text = r"\begin{array} a \end{array}\begin{cases} b \end{cases}"
        result = format_math_blocks._split_environments(text)
        self.assertEqual(len(result), 5)
        self.assertEqual(result[0], "")
        self.assertIsInstance(result[1], format_math_blocks._EnvironmentFragment)
        self.assertEqual(result[2], "")
        self.assertIsInstance(result[3], format_math_blocks._EnvironmentFragment)
        self.assertEqual(result[4], "")

    def test_split_nested_environments(self):
        text = r"\begin{array} outer \begin{pmatrix} inner \end{pmatrix} \end{array}"
        result = format_math_blocks._split_environments(text)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], "")
        self.assertIsInstance(result[1], format_math_blocks._EnvironmentFragment)
        self.assertIn(r"\begin{pmatrix}", result[1].inner_content)
        self.assertEqual(result[2], "")


if __name__ == "__main__":
    unittest.main()
