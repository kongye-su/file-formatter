import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "clean_blank_lines.py"
TEST_FILES = Path(__file__).resolve().parent / "test-files"

sys.path.insert(0, str(REPO_ROOT))
from clean_blank_lines import format_text


class TestFormatText(unittest.TestCase):

    def test_colon_english_removes_trailing_blanks(self):
        self.assertEqual(
            format_text("Note:\n\n\ncontent\n"),
            "Note:\ncontent\n",
        )

    def test_colon_chinese_removes_trailing_blanks(self):
        self.assertEqual(
            format_text("说明：\n\n内容\n"),
            "说明：\n内容\n",
        )

    def test_qizhong_removes_leading_blanks(self):
        self.assertEqual(
            format_text("前文\n\n\n其中 a = 1\n"),
            "前文\n其中 a = 1\n",
        )

    def test_qizhong_removes_trailing_blanks(self):
        self.assertEqual(
            format_text("其中 x\n\n\n后文\n"),
            "其中 x\n后文\n",
        )

    def test_qizhong_removes_both_sides(self):
        self.assertEqual(
            format_text("前\n\n其中 a\n\n后\n"),
            "前\n其中 a\n后\n",
        )

    def test_where_removes_leading_blanks(self):
        self.assertEqual(
            format_text("equation\n\n\nwhere x = 1\n"),
            "equation\nwhere x = 1\n",
        )

    def test_where_removes_trailing_blanks(self):
        self.assertEqual(
            format_text("where x = 1\n\n\ntail\n"),
            "where x = 1\ntail\n",
        )

    def test_where_case_insensitive(self):
        self.assertEqual(
            format_text("Lead\n\nWhere x\n\nTail\n"),
            "Lead\nWhere x\nTail\n",
        )

    def test_unrelated_blank_lines_preserved(self):
        text = "段落一\n\n段落二\n"
        self.assertEqual(format_text(text), text)

    def test_crlf_normalized(self):
        self.assertEqual(
            format_text("Note:\r\n\r\ncontent\r\n"),
            "Note:\ncontent\n",
        )

    def test_empty_input(self):
        self.assertEqual(format_text(""), "")

    def test_colon_then_where(self):
        self.assertEqual(
            format_text("定义：\n\n公式\n\n其中 x\n"),
            "定义：\n公式\n其中 x\n",
        )


class TestFormatFile(unittest.TestCase):

    def test_sample_file(self):
        input_path = TEST_FILES / "sample_input.txt"
        expected_path = TEST_FILES / "sample_expected.txt"
        expected = expected_path.read_text(encoding="utf-8")
        self.assertEqual(format_text(input_path.read_text(encoding="utf-8")), expected)

    def test_cli_inplace(self):
        import tempfile, shutil

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir) / "input.txt"
            shutil.copy(TEST_FILES / "sample_input.txt", tmp)

            result = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)

            expected = (TEST_FILES / "sample_expected.txt").read_text(encoding="utf-8")
            self.assertEqual(tmp.read_text(encoding="utf-8"), expected)

    def test_cli_output_flag(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "out.txt"

            result = subprocess.run(
                [sys.executable, str(SCRIPT_PATH),
                 str(TEST_FILES / "sample_input.txt"),
                 "--output", str(output_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)

            expected = (TEST_FILES / "sample_expected.txt").read_text(encoding="utf-8")
            self.assertEqual(output_path.read_text(encoding="utf-8"), expected)

            original = (TEST_FILES / "sample_input.txt").read_text(encoding="utf-8")
            self.assertIn("\n\n", original)


if __name__ == "__main__":
    unittest.main()
