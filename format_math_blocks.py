"""规范化文本中的段间公式块排版。

该脚本用于整理文本文件里的段间数学公式块，支持两类公式标记：
Markdown/LaTeX 常见的 $$ ... $$，以及 LaTeX 的 equation/equation*
环境。脚本会把公式起始标记、公式内容、结束标记拆分成独立行，并规范化公式
内部的换行：仅保留以 \\（两个反斜杠）或 \cr 标记的换行，其余换行一律删除，
相邻行内容用一个空格拼接，避免拼接后相邻记号粘连。脚本还会删除公式末尾多余的
英文标点（半角逗号、句点），但保留 \, \. 这类渲染后并非标点的 LaTeX 命令。

为正确识别 $$$ 这类行内、行间公式紧邻的情形，脚本也会扫描行内公式
（$ ... $）的边界，但行内公式仅用于定界，内容原样保留，不做任何改写。
脚本不整理普通正文段落之间的空行。
未指定 --output 时会原地覆盖输入文件；指定 --output 时会写入新文件，并保持输入文件不变。
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


OPEN_PATTERN = re.compile(r"\$|\\begin\{(equation\*?)\}(?:\[[^\]\r\n]*\])?")


@dataclass
class FormulaSegment:
    start_marker: str
    inner_text: str
    end_marker: str


def parse_segments(text: str) -> list[str | FormulaSegment]:
    """把文本切分为普通文本片段与行间公式片段。

    左到右扫描，区分行内公式（$ ... $）与行间公式（$$ ... $$）。行内公式
    仅用于定界，连同起止符原样并入普通文本片段，不会成为 FormulaSegment。
    这样可以正确处理 $$$ 这类行内、行间公式紧邻的情形。
    """
    segments: list[str | FormulaSegment] = []
    position = 0
    text_start = 0

    while True:
        match = OPEN_PATTERN.search(text, position)
        if match is None:
            segments.append(text[text_start:])
            return segments

        token = match.group(0)

        if token == "$":
            if match.end() < len(text) and text[match.end()] == "$":
                body_start = match.start() + 2
                end_index = text.find("$$", body_start)
                if end_index == -1:
                    raise ValueError("Missing closing '$$' for display math")
                segments.append(text[text_start:match.start()])
                segments.append(
                    FormulaSegment(
                        start_marker="$$",
                        inner_text=text[body_start:end_index],
                        end_marker="$$",
                    )
                )
                position = end_index + 2
                text_start = position
                continue

            end_index = text.find("$", match.end())
            if end_index == -1:
                raise ValueError("Missing closing '$' for inline math")
            position = end_index + 1
            continue

        environment_name = match.group(1)
        end_marker = f"\\end{{{environment_name}}}"
        end_index = text.find(end_marker, match.end())
        if end_index == -1:
            raise ValueError(f"Missing closing marker for {token!r}")

        segments.append(text[text_start:match.start()])
        segments.append(
            FormulaSegment(
                start_marker=token,
                inner_text=text[match.end():end_index],
                end_marker=end_marker,
            )
        )
        position = end_index + len(end_marker)
        text_start = position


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


_NEWLINE_WHITESPACE = re.compile(r"[ \t\r]*\n[ \t\r\n]*")
_LINE_BREAK = re.compile(r"(\\\\|\\cr(?![a-zA-Z]))")


def _strip_trailing_punctuation(text: str) -> str:
    """删除行间公式末尾多余的英文标点（半角逗号、句点）。

    论文中行间公式末尾的 , 或 . 通常是正文句子的标点，不属于公式本身，应删除。
    但 LaTeX 中 \, （细空格）、\. （点重音）等命令在渲染后并非标点，必须保留。
    判定方式：仅当末尾的 , 或 . 之前的连续反斜杠为偶数个（含 0 个）时，才视作
    渲染为标点的字面字符并删除；为奇数个时说明它是 \, / \. 这类命令，保留。
    多个连续的字面标点会被反复删除。
    """
    result = text.rstrip(" \t")
    while result and result[-1] in ",.":
        backslashes = 0
        cursor = len(result) - 2
        while cursor >= 0 and result[cursor] == "\\":
            backslashes += 1
            cursor -= 1
        if backslashes % 2 == 1:
            break
        result = result[: len(result) - 1].rstrip(" \t")

    return result


def _format_inner_text(inner_text: str) -> str:
    """规范化行间公式内部换行，并删除公式末尾多余的英文标点。

    以换行标记 \\（两个反斜杠）或 \cr 切分逻辑行；逻辑行内含换行的空白序列
    压成一个空格，不含换行的空白保持原样；逐行去除首尾水平空白；最后在每个
    换行标记后补 " \n"（空格 + 换行）重新拼接，换行标记按原样保留。整条公式
    末尾若以字面英文逗号或句点结尾（非 \, / \. 等 LaTeX 命令），将其删除。
    """
    if inner_text.strip(" \t\r\n") == "":
        return ""

    pieces = _LINE_BREAK.split(inner_text)
    last_content_index = len(pieces) - 1
    rendered: list[str] = []
    for index, piece in enumerate(pieces):
        if index % 2 == 1:
            rendered.append(piece + " \n")
            continue
        collapsed = _NEWLINE_WHITESPACE.sub(" ", piece)
        stripped = collapsed.strip(" \t")
        if index == last_content_index:
            stripped = _strip_trailing_punctuation(stripped)
        rendered.append(stripped)

    return "".join(rendered)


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
