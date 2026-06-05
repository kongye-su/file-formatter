"""清理文本中特定位置的多余空行。

该脚本会删除冒号、"其中"、"where" 等模式附近不需要的连续空行。
未指定 --output 时会原地覆盖输入文件；指定 --output 时会写入新文件，
并保持输入文件不变。
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


COLON_TRAILING_BLANKS = re.compile(r"([:：][ \t]*\n)(?:[ \t]*\n)+")
KEYWORD_TRAILING_BLANKS = re.compile(
    r"(^[ \t]*(?:其中|where)[^\n]*\n)(?:[ \t]*\n)+", re.MULTILINE | re.IGNORECASE
)
KEYWORD_LEADING_BLANKS = re.compile(
    r"(\n)(?:[ \t]*\n)+(?=[ \t]*(?:其中|where))", re.IGNORECASE
)


def format_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    result = COLON_TRAILING_BLANKS.sub(r"\1", normalized)
    result = KEYWORD_TRAILING_BLANKS.sub(r"\1", result)
    result = KEYWORD_LEADING_BLANKS.sub(r"\1", result)
    return result


def format_file(input_path: Path, output_path: Path | None = None) -> None:
    source_text = input_path.read_text(encoding="utf-8")
    formatted_text = format_text(source_text)
    destination = output_path or input_path
    destination.write_text(formatted_text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Remove unnecessary blank lines around specific patterns."
    )
    parser.add_argument("input_file", help="Path to the input file.")
    parser.add_argument("--output", help="Write the formatted result to this file.")
    args = parser.parse_args(argv)

    input_path = Path(args.input_file)
    output_path = Path(args.output) if args.output else None
    format_file(input_path, output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
