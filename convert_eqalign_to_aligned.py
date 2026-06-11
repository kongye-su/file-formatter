r"""将tex文件中的 \eqalign{...} 转换为 \begin{aligned}...\end{aligned}。

该脚本仅在输入文件为 .tex 时处理包含 TeX 数学公式的文本内容，只替换
\eqalign 外层结构，不补其他数学环境。若输入文件不是 .tex，则直接退出且
不修改输入文件，也不创建 --output 指定的输出文件。

未指定 --output 时原地覆盖输入文件；指定 --output 时写入新文件。
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


EQALIGN_PATTERN = re.compile(r"\\eqalign(?![A-Za-z])")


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


def _format_replacement(inner_text: str) -> str:
    if "\n" in inner_text and not inner_text.endswith("\n"):
        inner_text += "\n"

    return f"\\begin{{aligned}}{inner_text}\\end{{aligned}}"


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
        output_parts.append(_format_replacement(inner_text))
        position = close_brace_index + 1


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

    if input_path.suffix.lower() != ".tex":
        return 0

    try:
        convert_file(input_path, output_path)
    except ValueError as exc:
        parser.error(str(exc))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
