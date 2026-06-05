# Eqalign To Aligned Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a standalone Python CLI script that converts `\eqalign{...}` blocks into `\begin{aligned}...\end{aligned}` while preserving the original inner TeX content.

**Architecture:** Add one focused script at the repository root with three layers: a pure text conversion function, a file wrapper for UTF-8 I/O, and a small CLI entry point. Implement parsing with a command finder plus brace-depth scanning instead of a single regex so nested TeX braces inside the `\eqalign` body are handled correctly.

**Tech Stack:** Python 3 standard library (`argparse`, `pathlib`, `re`, `unittest`, `tempfile`, `subprocess`, `importlib`, `sys`)

---

### Task 1: Add the first failing pure-function test

**Files:**
- Create: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`
- Create: `E:\Sync\Code\file formatter\convert_eqalign_to_aligned.py`
- Test: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`

- [ ] **Step 1: Write the failing test for the basic replacement**

```python
import importlib
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent


class EqalignConverterTests(unittest.TestCase):
    def load_module(self):
        sys.path.insert(0, str(REPO_ROOT))
        try:
            return importlib.import_module("convert_eqalign_to_aligned")
        except ModuleNotFoundError as exc:
            self.fail(f"convert_eqalign_to_aligned module is missing: {exc}")

    def test_basic_eqalign_is_converted_to_aligned(self):
        converter = self.load_module()
        original = "\\eqalign{a &= b \\cr c &= d}"
        expected = "\\begin{aligned}a &= b \\cr c &= d\\end{aligned}"

        self.assertEqual(converter.convert_text(original), expected)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned.EqalignConverterTests.test_basic_eqalign_is_converted_to_aligned -v`
Expected: `FAIL` with a message that `convert_eqalign_to_aligned` is missing.

- [ ] **Step 3: Add the minimal module stub**

```python
"""将文本中的 \\eqalign{...} 转换为 \\begin{aligned}...\\end{aligned}。

该脚本处理包含 TeX 数学公式的文本文件，只替换 \\eqalign 外层结构，
不补其他数学环境。未指定 --output 时原地覆盖输入文件；指定 --output 时写入新文件。
"""

from __future__ import annotations


def convert_text(text: str) -> str:
    raise NotImplementedError
```

- [ ] **Step 4: Run test to verify it still fails for the right reason**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned.EqalignConverterTests.test_basic_eqalign_is_converted_to_aligned -v`
Expected: `ERROR` with `NotImplementedError`.

- [ ] **Step 5: Commit**

```bash
git add tests/test_convert_eqalign_to_aligned.py convert_eqalign_to_aligned.py
git commit -m "test: scaffold eqalign converter"
```

### Task 2: Cover nested braces and whitespace after `\eqalign`

**Files:**
- Modify: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`
- Modify: `E:\Sync\Code\file formatter\convert_eqalign_to_aligned.py`
- Test: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`

- [ ] **Step 1: Add failing tests for nested braces and whitespace**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned -v`
Expected: failures because the parser does not yet replace `\eqalign` blocks.

- [ ] **Step 3: Implement brace-depth parsing and basic conversion**

```python
import re


EQALIGN_PATTERN = re.compile(r"\\eqalign")


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _find_open_brace(text: str, start: int) -> int:
    index = start
    while index < len(text) and text[index].isspace():
        index += 1
    if index >= len(text) or text[index] != "{":
        raise ValueError("Expected '{' after \\eqalign.")
    return index


def _find_matching_brace(text: str, open_brace_index: int) -> int:
    depth = 0
    for index in range(open_brace_index, len(text)):
        character = text[index]
        if character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                return index
    raise ValueError("Unclosed \\eqalign block.")


def convert_text(text: str) -> str:
    normalized_text = _normalize_newlines(text)
    output_parts: list[str] = []
    position = 0

    while True:
        match = EQALIGN_PATTERN.search(normalized_text, position)
        if match is None:
            output_parts.append(normalized_text[position:])
            return "".join(output_parts)

        output_parts.append(normalized_text[position:match.start()])
        open_brace_index = _find_open_brace(normalized_text, match.end())
        close_brace_index = _find_matching_brace(normalized_text, open_brace_index)
        inner_text = normalized_text[open_brace_index + 1:close_brace_index]
        output_parts.append("\\begin{aligned}")
        output_parts.append(inner_text)
        output_parts.append("\\end{aligned}")
        position = close_brace_index + 1
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned -v`
Expected: all current tests pass.

- [ ] **Step 5: Commit**

```bash
git add tests/test_convert_eqalign_to_aligned.py convert_eqalign_to_aligned.py
git commit -m "feat: parse eqalign blocks with nested braces"
```

### Task 3: Protect non-target macros from conversion

**Files:**
- Modify: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`
- Modify: `E:\Sync\Code\file formatter\convert_eqalign_to_aligned.py`
- Test: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`

- [ ] **Step 1: Add failing tests for non-target macros**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned -v`
Expected: failures because `\eqalignno` and `\leqalignno` are still matched by the broad `\\eqalign` pattern.

- [ ] **Step 3: Tighten the macro matcher**

```python
EQALIGN_PATTERN = re.compile(r"\\eqalign(?![A-Za-z])")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned -v`
Expected: all current tests pass.

- [ ] **Step 5: Commit**

```bash
git add tests/test_convert_eqalign_to_aligned.py convert_eqalign_to_aligned.py
git commit -m "test: cover repeated and malformed eqalign blocks"
```

### Task 4: Add file I/O, CLI behavior, and conversion errors

**Files:**
- Modify: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`
- Modify: `E:\Sync\Code\file formatter\convert_eqalign_to_aligned.py`
- Test: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`

- [ ] **Step 1: Add failing tests for CLI behavior and malformed input**

```python
import subprocess
import tempfile


SCRIPT_PATH = REPO_ROOT / "convert_eqalign_to_aligned.py"


    # Add these methods to EqalignConverterTests.
    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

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

    def test_missing_opening_brace_raises_clear_error(self):
        converter = self.load_module()

        with self.assertRaisesRegex(ValueError, "Expected '\\{' after \\\\eqalign"):
            converter.convert_text("\\eqalign x &= y")

    def test_unclosed_eqalign_raises_clear_error(self):
        converter = self.load_module()

        with self.assertRaisesRegex(ValueError, "Unclosed \\\\eqalign block"):
            converter.convert_text("\\eqalign{a &= b")

    def test_cli_reports_conversion_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "broken.tex"
            input_path.write_text("\\eqalign{a &= b\n", encoding="utf-8")

            completed = self.run_cli(str(input_path))

            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("Unclosed \\\\eqalign block.", completed.stderr)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned -v`
Expected: CLI tests fail because file I/O, argument parsing, and CLI error reporting are not implemented yet.

- [ ] **Step 3: Implement file and CLI layers with clear conversion errors**

```python
import argparse
from pathlib import Path


def convert_file(input_path: Path, output_path: Path | None = None) -> None:
    source_text = input_path.read_text(encoding="utf-8")
    converted_text = convert_text(source_text)
    destination = output_path or input_path
    destination.write_text(converted_text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert \\eqalign blocks into aligned environments."
    )
    parser.add_argument("input_file", help="Path to the input text file.")
    parser.add_argument("--output", help="Write the converted result to this file.")
    args = parser.parse_args(argv)

    input_path = Path(args.input_file)
    output_path = Path(args.output) if args.output else None
    try:
        convert_file(input_path, output_path)
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_convert_eqalign_to_aligned -v`
Expected: all tests in `tests.test_convert_eqalign_to_aligned` pass.

- [ ] **Step 5: Commit**

```bash
git add tests/test_convert_eqalign_to_aligned.py convert_eqalign_to_aligned.py
git commit -m "feat: add eqalign conversion CLI"
```

### Task 5: Final verification

**Files:**
- Test: `E:\Sync\Code\file formatter\tests\test_convert_eqalign_to_aligned.py`
- Test: `E:\Sync\Code\file formatter\convert_eqalign_to_aligned.py`

- [ ] **Step 1: Run the full test suite**

Run: `python -m unittest discover -s tests -v`
Expected: all repository tests pass with zero failures or errors.

- [ ] **Step 2: Smoke-test the real-world sample in place**

Run:

```powershell
@'
\begin{equation}
\eqalign{
	& f\left( {n + lN} \right) = {1 \over {\sqrt N }} \cr
	& = {e^{j{k \over 2}{n^2}}}f\left( n \right) \cr}
\end{equation}
'@ | Set-Content -Path 'tmp_eqalign_input.tex' -Encoding utf8
python convert_eqalign_to_aligned.py tmp_eqalign_input.tex
Get-Content -Path 'tmp_eqalign_input.tex' -Encoding utf8
```

Expected: the command exits with code `0`, and the file now contains `\begin{aligned}` / `\end{aligned}` in place of `\eqalign{...}`.

- [ ] **Step 3: Smoke-test `--output` mode with a temporary file**

Run:

```powershell
@'
\eqalign{a &= b \cr c &= d}
'@ | Set-Content -Path 'tmp_eqalign_output_input.tex' -Encoding utf8
python convert_eqalign_to_aligned.py tmp_eqalign_output_input.tex --output tmp_eqalign_output.tex
Get-Content -Path 'tmp_eqalign_output_input.tex' -Encoding utf8
Get-Content -Path 'tmp_eqalign_output.tex' -Encoding utf8
```

Expected: `tmp_eqalign_output_input.tex` stays as `\eqalign{a &= b \cr c &= d}` and `tmp_eqalign_output.tex` contains `\begin{aligned}a &= b \cr c &= d\end{aligned}`.

- [ ] **Step 4: Commit**

```bash
git add tests/test_convert_eqalign_to_aligned.py convert_eqalign_to_aligned.py
git commit -m "test: verify eqalign converter end to end"
```
