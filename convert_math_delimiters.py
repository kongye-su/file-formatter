"""按文件后缀转换段间公式定界符。

该脚本会在 Markdown 文件中将 LaTeX equation 环境转换为 $$，
并在 TeX 文件中将 $$ 转换为带编号的 equation 环境。

未指定 --output 时会原地覆盖输入文件；指定 --output 时会写入新文件，并保持输入文件不变。
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


EQUATION_PATTERN = re.compile(
    r"\\begin\{(?P<environment>equation\*?)\}"
    r"(?:\[[^\]\r\n]*\])?"
    r"(?P<body>.*?)"
    r"\\end\{(?P=environment)\}",
    re.DOTALL,
)
INLINE_OR_DISPLAY_DOLLAR_PATTERN = re.compile(
    r"(?s)(?P<prefix>\$)?\$\$(?P<body>.*?)\$\$"
)
BEGIN_EQUATION_LINE_PATTERN = re.compile(r"([^\n])(\\begin\{equation\})")
END_EQUATION_LINE_PATTERN = re.compile(r"(\\end\{equation\})(?=[^\n])")


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _trim_boundary_newlines(body: str) -> str:
    if body.startswith("\n"):
        body = body[1:]
    if body.endswith("\n"):
        body = body[:-1]
    return body


def _make_block(start_marker: str, body: str, end_marker: str) -> str:
    inner = _trim_boundary_newlines(body)
    if not inner:
        return f"{start_marker}\n{end_marker}"
    return f"{start_marker}\n{inner}\n{end_marker}"


def _equation_to_dollars(match: re.Match[str]) -> str:
    return _make_block("$$", match.group("body"), "$$")


def _dollars_to_equation(match: re.Match[str]) -> str:
    prefix = match.group("prefix") or ""
    body = match.group("body")
    return prefix + _make_block(r"\begin{equation}", body, r"\end{equation}")


def _normalize_equation_block_boundaries(text: str) -> str:
    text = BEGIN_EQUATION_LINE_PATTERN.sub(r"\1\n\2", text)
    text = END_EQUATION_LINE_PATTERN.sub(r"\1\n", text)
    return text


def convert_text_for_suffix(text: str, suffix: str) -> str:
    normalized_text = _normalize_newlines(text)
    normalized_suffix = suffix.lower()

    if normalized_suffix == ".md":
        return EQUATION_PATTERN.sub(_equation_to_dollars, normalized_text)
    if normalized_suffix == ".tex":
        converted = INLINE_OR_DISPLAY_DOLLAR_PATTERN.sub(
            _dollars_to_equation, normalized_text
        )
        return _normalize_equation_block_boundaries(converted)

    raise ValueError(f"Unsupported file suffix {suffix!r}; expected .md or .tex.")


def convert_file(input_path: Path, output_path: Path | None = None) -> None:
    source_text = input_path.read_text(encoding="utf-8")
    converted_text = convert_text_for_suffix(source_text, input_path.suffix)
    destination = output_path or input_path
    destination.write_text(converted_text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert Markdown and LaTeX display math delimiters by file suffix."
    )
    parser.add_argument("input_file", help="Path to the input .md or .tex file.")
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
