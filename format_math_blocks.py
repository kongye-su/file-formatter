r"""规范化文本中的段间公式块排版。

该脚本用于整理文本文件里的段间数学公式块，支持两类公式标记：
Markdown/LaTeX 常见的 $$ ... $$，以及 LaTeX 的 equation/equation*
环境。脚本会把公式起始标记、公式内容、结束标记拆分成独立行，并规范化公式
内部的换行：仅保留以 \\（两个反斜杠）或 \cr 标记的换行，其余换行一律删除，
相邻行内容用一个空格拼接，避免拼接后相邻记号粘连。脚本还会删除公式末尾多余的
英文标点（半角逗号、句点），但保留 \, \. 这类渲染后并非标点的 LaTeX 命令。

对于公式内的 LaTeX 环境（如 \begin{array}、\begin{aligned}、\begin{cases} 等），
脚本会递归格式化，使每个环境的 \begin{...} 和 \end{...} 起止符各自独占一行，
并按嵌套层级缩进（第 1 层缩进 1 个 tab，第 2 层缩进 2 个 tab，依此类推）。
环境内容比起止符多缩进一层。不含环境的公式保持无缩进（向后兼容）。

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
    is_environment: bool = False  # True for equation/equation*, False for $$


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
                is_environment=True,  # equation/equation* are environments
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
_ENV_BEGIN = re.compile(r"\\begin\{([^}]+)\}")


def _strip_star(env_name: str) -> str:
    r"""去除环境名末尾的星号（如果有）。

    用于宽松匹配 \begin{aligned*} 与 \end{aligned} 这类配对。
    """
    return env_name.rstrip("*")


def _find_matching_end(text: str, start_pos: int, begin_env_name: str) -> tuple[int, str]:
    r"""找到与 \begin{begin_env_name} 配对的 \end{...}。

    采用深度计数法处理同名环境嵌套。宽松匹配：去除星号后比较环境名。

    参数：
        text: 要搜索的文本
        start_pos: 从哪个位置开始搜索（通常是 \begin 匹配结束后的位置）
        begin_env_name: \begin 的环境名（可能带星号）

    返回：
        (end_position, end_marker) 元组
        end_position 是 \end{...} 的起始位置
        end_marker 是完整的 \end{...} 字符串

    抛出：
        ValueError: 如果找不到匹配的 \end
    """
    begin_name_normalized = _strip_star(begin_env_name)
    depth = 1
    position = start_pos

    end_pattern = re.compile(r"\\end\{([^}]+)\}")
    begin_pattern = re.compile(r"\\begin\{([^}]+)\}")

    while depth > 0:
        next_begin = begin_pattern.search(text, position)
        next_end = end_pattern.search(text, position)

        if next_end is None:
            raise ValueError(
                f"Missing closing marker for \\begin{{{begin_env_name}}}"
            )

        if next_begin is not None and next_begin.start() < next_end.start():
            nested_name = next_begin.group(1)
            if _strip_star(nested_name) == begin_name_normalized:
                depth += 1
            position = next_begin.end()
        else:
            end_name = next_end.group(1)
            if _strip_star(end_name) == begin_name_normalized:
                depth -= 1
                if depth == 0:
                    return (next_end.start(), next_end.group(0))
            position = next_end.end()

    raise ValueError(f"Missing closing marker for \\begin{{{begin_env_name}}}")


@dataclass
class _EnvironmentFragment:
    """表示一个环境片段及其内容。"""
    env_name: str
    begin_marker: str
    inner_content: str
    end_marker: str


def _split_environments(text: str) -> list[str | _EnvironmentFragment]:
    """将文本切分为普通文本片段与环境片段交替排列的列表。

    返回列表中：
    - 偶数索引：普通文本片段（str，可能为空）
    - 奇数索引：环境片段（_EnvironmentFragment）

    示例：
        "x = \\begin{array} a \\\\ b \\end{array} + y"
        -> ["x = ", _EnvironmentFragment(...), " + y"]
    """
    fragments: list[str | _EnvironmentFragment] = []
    position = 0

    while True:
        match = _ENV_BEGIN.search(text, position)
        if match is None:
            fragments.append(text[position:])
            break

        env_name = match.group(1)

        # begin_marker 包含 \begin{env_name} 以及紧随其后的任何 {...} 参数
        # 例如 \begin{array}{cc} 中，begin_marker 应该是整个 "\begin{array}{cc}"
        begin_start = match.start()
        cursor = match.end()

        # 跳过紧随 \begin{env_name} 后的所有 {...} 参数
        while cursor < len(text) and text[cursor:cursor+1] == "{":
            brace_count = 1
            cursor += 1
            while cursor < len(text) and brace_count > 0:
                if text[cursor] == "{":
                    brace_count += 1
                elif text[cursor] == "}":
                    brace_count -= 1
                cursor += 1

        begin_marker = text[begin_start:cursor]
        begin_end = cursor

        try:
            end_pos, end_marker = _find_matching_end(text, begin_end, env_name)
        except ValueError:
            raise

        fragments.append(text[position:begin_start])
        fragments.append(
            _EnvironmentFragment(
                env_name=env_name,
                begin_marker=begin_marker,
                inner_content=text[begin_end:end_pos],
                end_marker=end_marker,
            )
        )
        position = end_pos + len(end_marker)

    return fragments


def _strip_trailing_punctuation(text: str) -> str:
    r"""删除行间公式末尾多余的英文标点（半角逗号、句点）。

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


def _format_inner_text(
    inner_text: str,
    indent_level: int = 0,
    force_indent: bool = False,
    strip_tail: bool = True,
) -> str:
    r"""规范化行间公式内部换行，并删除公式末尾多余的英文标点。

    以换行标记 \\（两个反斜杠）或 \cr 切分逻辑行；逻辑行内含换行的空白序列
    压成一个空格，不含换行的空白保持原样；逐行去除首尾水平空白；最后在每个
    换行标记后补 " \n"（空格 + 换行）重新拼接，换行标记按原样保留。整条公式
    末尾若以字面英文逗号或句点结尾（非 \, / \. 等 LaTeX 命令），将其删除。

    对于环境（\begin{...} ... \end{...}），递归格式化其内容，使起止符独占行
    并按嵌套层级缩进。

    参数：
        inner_text: 行间公式内部文本
        indent_level: 当前缩进层级（0 表示公式内最外层；
                      当有环境时，从 1 个 tab 开始；
                      每嵌套一层环境递增 1）
        force_indent: 是否强制应用缩进（即使没有嵌套环境且 indent_level==0）。
                      用于 equation/equation* 等需要缩进内容的环境。
        strip_tail: 当前内容是否位于整个公式的末尾。为 True 时会删除最后的标点，
                    但 cases 环境例外（因为可能有多行各自的标点）。
    """
    if inner_text.strip(" \t\r\n") == "":
        return ""

    # 检查递归深度限制
    if indent_level > 20:
        raise ValueError("Environment nesting too deep (max 20 levels)")

    # 切分环境与普通文本
    fragments = _split_environments(inner_text)

    # 如果没有环境且在最外层（indent_level == 0），且不强制缩进，应用原有的换行拼接逻辑
    # （无缩进，保持向后兼容）。但如果 indent_level > 0，或 force_indent==True，
    # 说明我们在环境内部或被要求缩进，需要应用缩进。
    if len(fragments) == 1 and isinstance(fragments[0], str) and indent_level == 0 and not force_indent:
        pieces = _LINE_BREAK.split(inner_text)
        last_content_index = len(pieces) - 1
        rendered: list[str] = []
        for index, piece in enumerate(pieces):
            if index % 2 == 1:
                # 这是换行标记 (\\ 或 \cr)，前面加空格后面加换行
                rendered.append(" " + piece + " \n")
                continue
            collapsed = _NEWLINE_WHITESPACE.sub(" ", piece)
            stripped = collapsed.strip(" \t")
            # 只在最后一个内容片段且 strip_tail=True 时删除标点
            if index == last_content_index and strip_tail:
                stripped = _strip_trailing_punctuation(stripped)
            if stripped:
                rendered.append(stripped)
        return "".join(rendered)

    # 有环境的情况，或在环境内部（indent_level > 0）：应用缩进
    # indent_level=0 对应 1 个 tab，indent_level=1 对应 2 个 tab，等等
    indent = "\t" * (indent_level + 1)

    # 处理含环境的情况
    output_parts: list[str] = []

    # 先找出最后一个有意义的片段索引（环境或非空文本）
    last_meaningful_index = -1
    for i in range(len(fragments) - 1, -1, -1):
        frag = fragments[i]
        if isinstance(frag, _EnvironmentFragment):
            last_meaningful_index = i
            break
        elif isinstance(frag, str) and frag.strip(" \t\r\n"):
            last_meaningful_index = i
            break

    for i, fragment in enumerate(fragments):
        if isinstance(fragment, str):
            # 普通文本片段：应用换行拼接逻辑
            if fragment.strip(" \t\r\n") == "":
                continue
            pieces = _LINE_BREAK.split(fragment)
            for index, piece in enumerate(pieces):
                if index % 2 == 1:
                    # 这是换行标记 (\\ 或 \cr)，前面加空格后面加换行
                    output_parts.append(" " + piece + " \n")
                    continue
                # 这是普通文本内容
                collapsed = _NEWLINE_WHITESPACE.sub(" ", piece)
                stripped = collapsed.strip(" \t")
                if stripped:
                    # 如果这不是最后一个 piece，或者后面还有环境，需要确保有换行
                    output_parts.append(indent + stripped)
                    # 如果这是最后一个文本片段的最后一个 piece，
                    # 且后面还有内容（环境），则加换行
                    if index == len(pieces) - 1 and i < len(fragments) - 1:
                        output_parts.append("\n")
        else:
            # 环境片段：递归格式化
            env_frag = fragment
            # 确保前面有换行（如果前面有内容）
            if output_parts and not output_parts[-1].endswith("\n"):
                output_parts.append("\n")
            # 输出 \begin{...} 独占一行
            output_parts.append(indent + env_frag.begin_marker + "\n")

            # 判断是否应该删除这个环境内容的末尾标点
            # 条件：(1) 这是最后一个有意义的片段 (2) strip_tail 为 True (3) 不是 cases 环境
            is_last_meaningful = (i == last_meaningful_index)
            is_cases_env = _strip_star(env_frag.env_name).lower() == "cases"
            should_strip = strip_tail and is_last_meaningful and not is_cases_env

            # 递归格式化环境内容（indent_level + 1 会产生更深的缩进）
            formatted_inner = _format_inner_text(
                env_frag.inner_content, indent_level + 1, force_indent=False, strip_tail=should_strip
            )
            if formatted_inner:
                output_parts.append(formatted_inner)
                # 确保环境内容后有换行
                if not formatted_inner.endswith("\n"):
                    output_parts.append("\n")
            # 输出 \end{...} 独占一行
            output_parts.append(indent + env_frag.end_marker)
            # 如果后面还有内容，加换行
            if i < len(fragments) - 1:
                output_parts.append("\n")

    result = "".join(output_parts)

    # 去除末尾的单个换行（如果有），因为 _format_formula_segment 会添加
    if result.endswith("\n"):
        result = result[:-1]

    # 如果需要删除末尾标点（strip_tail=True）
    if strip_tail:
        # 如果内容有多行且带缩进，需要单独处理最后一行
        if "\n" in result and (force_indent or indent_level > 0 or any(line.startswith("\t") for line in result.split("\n"))):
            lines = result.split("\n")
            # 找到最后一个非空行
            for i in range(len(lines) - 1, -1, -1):
                if lines[i].strip():
                    # 提取缩进和内容
                    indent_len = len(lines[i]) - len(lines[i].lstrip("\t"))
                    indent_str = lines[i][:indent_len]
                    content = lines[i][indent_len:]
                    # 删除内容的末尾标点
                    content_stripped = _strip_trailing_punctuation(content)
                    if content_stripped:
                        # 还有内容，保留这一行
                        lines[i] = indent_str + content_stripped
                        # 删除这一行之后的所有行
                        lines = lines[:i+1]
                    else:
                        # 删除标点后变成空行，整行删除
                        lines = lines[:i]
                    break
            result = "\n".join(lines)
        else:
            # 简单情况：直接删除末尾标点
            result = _strip_trailing_punctuation(result)
            # 删除标点后可能留下的尾部空白（包括换行）
            result = result.rstrip(" \t\n")

    return result


def _format_formula_segment(segment: FormulaSegment) -> str:
    # equation/equation* 环境需要缩进其内容，$$ 则不需要
    force_indent = segment.is_environment
    inner = _format_inner_text(segment.inner_text, indent_level=0, force_indent=force_indent)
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
