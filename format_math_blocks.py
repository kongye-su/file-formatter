"""规范化文本中的段间公式块排版。

该脚本用于整理文本文件里的段间数学公式块，支持两类公式标记：
Markdown/LaTeX 常见的 $$ ... $$，以及 LaTeX 的 equation/equation*
环境。脚本会把公式起始标记、公式内容、结束标记拆分成独立行，
清理公式块内部的空白行，并处理公式标记与普通正文混在同一行的情况。

脚本只调整公式块周围和内部的排版结构，不改写公式内容本身，也不会主动
整理普通正文段落之间的空行。
未指定 --output 时会原地覆盖输入文件；指定 --output 时会写入新文件，并保持输入文件不变。
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


OPEN_PATTERN = re.compile(r"\$\$|\\begin\{(equation\*?)\}(?:\[[^\]\r\n]*\])?")


@dataclass
class FormulaSegment:
    start_marker: str
    inner_text: str
    end_marker: str


def parse_segments(text: str) -> list[str | FormulaSegment]:
    segments: list[str | FormulaSegment] = []
    position = 0

    while True:
        match = OPEN_PATTERN.search(text, position)
        if match is None:
            segments.append(text[position:])
            return segments

        if match.start() > position:
            segments.append(text[position:match.start()])

        start_marker = match.group(0)
        if start_marker == "$$":
            end_marker = "$$"
        else:
            environment_name = match.group(1)
            end_marker = f"\\end{{{environment_name}}}"

        end_index = text.find(end_marker, match.end())
        if end_index == -1:
            raise ValueError(f"Missing closing marker for {start_marker!r}")

        segments.append(
            FormulaSegment(
                start_marker=start_marker,
                inner_text=text[match.end():end_index],
                end_marker=end_marker,
            )
        )
        position = end_index + len(end_marker)


def _normalize_before_formula(text: str) -> str:
    if not text:
        return ""

    stripped = re.sub(r"(?:\n[ \t\r]*)+\Z", "", text)
    stripped = re.sub(r"[ \t\r]+\Z", "", stripped)

    if stripped.strip(" \t\r\n") == "":
        return ""

    if stripped.endswith("\n"):
        return stripped

    return stripped + "\n"


def _normalize_after_formula(text: str) -> str:
    if not text:
        return ""

    first_line, separator, remainder = text.partition("\n")
    if separator == "":
        stripped = text.lstrip(" \t\r")
        if stripped == "":
            return ""
        return "\n" + stripped

    if first_line.strip(" \t\r") == "":
        return "\n" + remainder

    return "\n" + first_line.lstrip(" \t\r") + separator + remainder


def _format_inner_text(inner_text: str) -> str:
    lines = inner_text.split("\n")
    kept_lines = [line for line in lines if line.strip(" \t\r") != ""]
    if not kept_lines:
        return ""

    first_prefix = lines[0]
    last_suffix = lines[-1]
    if first_prefix.strip(" \t\r") != "":
        kept_lines[0] = kept_lines[0].lstrip(" \t\r")
    if last_suffix.strip(" \t\r") != "":
        kept_lines[-1] = kept_lines[-1].rstrip(" \t\r")

    return "\n".join(kept_lines)


def _format_formula_segment(segment: FormulaSegment) -> str:
    inner = _format_inner_text(segment.inner_text)
    lines = [segment.start_marker]
    if inner:
        lines.append(inner)
    lines.append(segment.end_marker)
    return "\n".join(lines)


def format_text(text: str) -> str:
    normalized_text = text.replace("\r\n", "\n").replace("\r", "\n")
    segments = parse_segments(normalized_text)

    output_parts: list[str] = []
    previous_was_formula = False

    for segment in segments:
        if isinstance(segment, FormulaSegment):
            current_text = "".join(output_parts)
            output_parts = [_normalize_before_formula(current_text)]
            output_parts.append(_format_formula_segment(segment))
            previous_was_formula = True
            continue

        if previous_was_formula:
            output_parts.append(_normalize_after_formula(segment))
        else:
            output_parts.append(segment)
        previous_was_formula = False

    return "".join(output_parts)


def format_file(input_path: Path, output_path: Path | None = None) -> None:
    source_text = input_path.read_text(encoding="utf-8")
    formatted_text = format_text(source_text)
    destination = output_path or input_path
    destination.write_text(formatted_text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Format block math in a text file.")
    parser.add_argument("input_file", help="Path to the input file.")
    parser.add_argument("--output", help="Write the formatted result to this file.")
    args = parser.parse_args(argv)

    input_path = Path(args.input_file)
    output_path = Path(args.output) if args.output else None
    format_file(input_path, output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
