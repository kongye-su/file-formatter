# `\eqalign` 转 `aligned` 设计

**目标**

实现一个独立 Python 脚本，将文本文件中的 `\eqalign{...}` 转换为 `\begin{aligned}...\end{aligned}`。

脚本只替换 `\eqalign` 的外层包裹结构，不补 `\[...\]`、`equation`、`aligned*` 等额外环境，也不主动修改其他公式环境或普通正文。

## 脚本接口

- 脚本文件名：`convert_eqalign_to_aligned.py`
- 命令行形式：`python convert_eqalign_to_aligned.py <input_file> [--output <output_file>]`
- 传入 `--output` 时，将结果写入指定文件，输入文件保持不变。
- 未传入 `--output` 时，原地覆盖输入文件。
- 成功时 `main()` 返回 `0`。

## 处理范围

- 仅处理 `\eqalign{...}`。
- 允许 `\eqalign` 与左花括号 `{` 之间存在空白字符。
- 允许 `\eqalign` 出现在其他环境内部，例如 `equation` 环境中。
- 允许 `\eqalign` 主体跨多行。
- `\eqalign` 主体内允许出现普通 TeX 花括号嵌套，例如 `{n + lN}`、`{1 \over {\sqrt N}}`。

## 非目标行为

- 不处理 `\eqalignno`、`\leqalignno` 或其他相似宏。
- 不补任何外层数学环境。
- 不修改 `&`、`\cr`、`\\` 等对齐内容。
- 不规范公式周围的空行、缩进或空白。
- 不处理与本需求无关的其他 LaTeX 结构。

## 转换规则

输入：

```tex
\eqalign{
...
}
```

输出：

```tex
\begin{aligned}
...
\end{aligned}
```

其中：

- `...` 内部文本按原样保留。
- 原有换行与缩进保持不变。
- 只替换最外层的起始标记和匹配的结束花括号。

## 解析策略

- 不使用单个正则直接匹配完整 `\eqalign{...}` 块。
- 先扫描文本，定位 `\eqalign` 及其后方的左花括号。
- 从左花括号开始做花括号深度计数：
  - 读到 `{` 时深度加一。
  - 读到 `}` 时深度减一。
  - 深度回到零时，当前 `}` 即为该 `\eqalign` 的匹配结束位置。
- 扫描过程中将普通文本片段和待替换片段重组为输出文本。

这样可以正确处理主体中的普通 TeX 花括号，而不误把内部 `}` 当作 `\eqalign` 结束标记。

## 错误处理

- 如果发现 `\eqalign` 后没有对应的左花括号，报明确错误。
- 如果 `\eqalign{` 启动后直到文件结束仍未找到匹配右花括号，报明确错误。
- 参数错误通过 `argparse` 报错。
- 文件读写统一使用 UTF-8。

## 代码结构

脚本按仓库规范分三层：

- `convert_text(text: str) -> str`
  - 统一换行到 `\n`
  - 扫描并替换所有 `\eqalign{...}`
- `convert_file(input_path: Path, output_path: Path | None = None) -> None`
  - 读取输入文件
  - 调用纯函数
  - 写回目标文件
- `main(argv: list[str] | None = None) -> int`
  - 解析参数
  - 调用文件封装函数

## 测试重点

- 单个 `\eqalign` 基本替换成功。
- `equation` 环境内的真实样例可正确替换。
- 同一文件中多个 `\eqalign` 都能转换。
- `\eqalign` 与 `{` 之间有空白时仍能识别。
- `--output` 模式保留输入文件。
- 原地覆盖模式会更新输入文件。
- 缺失匹配右花括号时抛出明确错误。
