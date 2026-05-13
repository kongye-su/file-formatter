# Math Block Formatter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python script that normalizes `$$...$$` and `\begin{equation...}...\end{...}` block formulas inside text files while preserving the blank lines after closing markers.

**Architecture:** Keep the implementation in one focused script with a small set of helper functions: one parser that scans the full text into plain-text and formula-block segments, one formatter that rewrites only formula segments, and one CLI entry point that handles in-place versus `--output` writes. Use `unittest` for regression tests so the repository has no external dependency requirement.

**Tech Stack:** Python 3 standard library (`argparse`, `pathlib`, `re`, `unittest`, `tempfile`)

---

### Task 1: Scaffold tests and verify the first failure

**Files:**
- Create: `E:\Sync\Code\file formatter\tests\test_format_math_blocks.py`
- Test: `E:\Sync\Code\file formatter\tests\test_format_math_blocks.py`

- [ ] **Step 1: Write the failing test**

```python
def test_dollar_block_is_split_and_internal_blank_lines_removed(self):
    original = "Para\\n\\n$$\\na+b\\n\\n c+d\\n$$\\n\\nTail\\n"
    expected = "Para\\n$$\\na+b\\n c+d\\n$$\\n\\nTail\\n"
    self.assertEqual(format_text(original), expected)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_format_math_blocks.FormatterTests.test_dollar_block_is_split_and_internal_blank_lines_removed -v`
Expected: `FAIL` or `ERROR` because `format_text` is not implemented yet.

- [ ] **Step 3: Write minimal implementation**

```python
def format_text(text: str) -> str:
    raise NotImplementedError
```

- [ ] **Step 4: Run test to verify it still fails for the right reason**

Run: `python -m unittest tests.test_format_math_blocks.FormatterTests.test_dollar_block_is_split_and_internal_blank_lines_removed -v`
Expected: `ERROR` with `NotImplementedError`.

- [ ] **Step 5: Commit**

```bash
git add tests/test_format_math_blocks.py format_math_blocks.py
git commit -m "test: scaffold math block formatter"
```

### Task 2: Cover equation blocks and CLI output behavior

**Files:**
- Modify: `E:\Sync\Code\file formatter\tests\test_format_math_blocks.py`
- Test: `E:\Sync\Code\file formatter\tests\test_format_math_blocks.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_equation_begin_with_star_and_option_is_split(self):
    original = (
        "Lead \\begin{equation*}[example]\\n"
        "\\n"
        "x = y\\n"
        "\\n"
        "\\end{equation*} tail\\n\\n"
    )
    expected = (
        "Lead\\n"
        "\\begin{equation*}[example]\\n"
        "x = y\\n"
        "\\end{equation*}\\n"
        "tail\\n\\n"
    )
    self.assertEqual(format_text(original), expected)

def test_output_flag_writes_new_file_and_keeps_input(self):
    ...
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_format_math_blocks -v`
Expected: failures caused by missing parsing and CLI behavior.

- [ ] **Step 3: Write minimal implementation**

```python
def main(argv: list[str] | None = None) -> int:
    ...
```

- [ ] **Step 4: Run tests to verify target failures are gone**

Run: `python -m unittest tests.test_format_math_blocks -v`
Expected: remaining failures limited to incomplete parsing logic.

- [ ] **Step 5: Commit**

```bash
git add tests/test_format_math_blocks.py format_math_blocks.py
git commit -m "test: add equation and output coverage"
```

### Task 3: Implement parser and formatter logic

**Files:**
- Create: `E:\Sync\Code\file formatter\format_math_blocks.py`
- Modify: `E:\Sync\Code\file formatter\tests\test_format_math_blocks.py`
- Test: `E:\Sync\Code\file formatter\tests\test_format_math_blocks.py`

- [ ] **Step 1: Write the failing tests for same-line text before and after formulas**

```python
def test_inline_text_around_dollar_block_is_split(self):
    original = "Before $$\\na\\n$$ after\\n"
    expected = "Before\\n$$\\na\\n$$\\nafter\\n"
    self.assertEqual(format_text(original), expected)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_format_math_blocks -v`
Expected: failures pointing to missing segment-splitting behavior.

- [ ] **Step 3: Write minimal implementation**

```python
def parse_segments(text: str) -> list[Segment]:
    ...

def format_formula_block(segment: Segment) -> str:
    ...
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_format_math_blocks -v`
Expected: all tests pass.

- [ ] **Step 5: Commit**

```bash
git add tests/test_format_math_blocks.py format_math_blocks.py
git commit -m "feat: format block math in text files"
```

### Task 4: Final verification

**Files:**
- Test: `E:\Sync\Code\file formatter\tests\test_format_math_blocks.py`

- [ ] **Step 1: Run the full test suite**

Run: `python -m unittest tests.test_format_math_blocks -v`
Expected: all tests pass with zero failures.

- [ ] **Step 2: Smoke-test the CLI in place mode**

Run: `python format_math_blocks.py sample.txt`
Expected: the input file is overwritten with formatted content.

- [ ] **Step 3: Smoke-test the CLI with output redirection**

Run: `python format_math_blocks.py sample.txt --output formatted.txt`
Expected: `sample.txt` stays unchanged and `formatted.txt` contains the formatted text.

- [ ] **Step 4: Commit**

```bash
git add format_math_blocks.py tests/test_format_math_blocks.py docs/superpowers
git commit -m "docs: add formatter spec and plan"
```
