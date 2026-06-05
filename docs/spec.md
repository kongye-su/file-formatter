# 工具脚本撰写规范

本文档规定本仓库工具脚本的通用写法。后续新增、修改、评审工具脚本时，
应直接遵循本文档中的规范。

## 适用范围

本规范适用于仓库根目录下的独立 Python 工具脚本。工具脚本应当专注于一个明确的文本处理任务。

测试文件、临时脚本、生成文件不属于本规范约束范围。

## 文件命名

- 工具脚本放在仓库根目录。
- 文件名使用小写蛇形命名，例如 `process_text.py`。
- 每个脚本只承担一个清晰职责，不把多个无关格式化任务混在同一个文件中。

## 文件头说明

每个工具脚本顶部必须添加中文模块说明。

说明应包含以下内容：

- 脚本的主要作用。
- 脚本会处理哪些文本结构或文件类型。
- 是否支持原地覆盖和 `--output` 输出。

推荐格式：

```python
"""简要说明脚本用途。

进一步说明处理对象、核心规则、处理范围。

输入输出行为（单独占一行且与前文空一行）。
"""
```

## 代码结构

工具脚本应采用三层结构：

- 纯文本处理函数：只接收字符串并返回处理后的字符串，不读写文件。
- 文件封装函数：负责 UTF-8 读取、调用纯函数、写入结果。
- CLI 入口函数：负责解析参数并调用文件封装函数。

常用函数命名如下：

- `format_text(text: str) -> str`：适用于对文本做单向格式化的脚本。
- `convert_text_for_suffix(text: str, suffix: str) -> str`：适用于需要根据后缀选择处理方向的脚本。
- `format_file(input_path: Path, output_path: Path | None = None) -> None`：适用于格式化类脚本。
- `convert_file(input_path: Path, output_path: Path | None = None) -> None`：适用于转换类脚本。
- `main(argv: list[str] | None = None) -> int`：所有 CLI 脚本必须提供。

脚本末尾统一使用：

```python
if __name__ == "__main__":
    raise SystemExit(main())
```

## 命令行接口

所有工具脚本默认使用相同的 CLI 形式：

```bash
python <script_name>.py <input_file> [--output <output_file>]
```

参数约定：

- `input_file` 是必填位置参数，表示输入文件路径。
- `--output` 是可选参数，表示输出文件路径。
- 未指定 `--output` 时，脚本原地覆盖 `input_file`。
- 指定 `--output` 时，脚本写入输出文件，并保持输入文件不变。
- 成功时 `main()` 返回 `0`。
- 参数错误或不支持的输入类型应给出明确错误信息。

## 编码与换行

- 文件读写统一使用 UTF-8。
- 纯文本处理函数入口处应将 `\r\n` 和 `\r` 统一转换为 `\n`。
- 输出文本统一使用 `\n` 换行。
- 除非脚本目标明确要求，否则不要改变与任务无关的正文内容、空格或段落结构。

## 依赖约束

- 默认只使用 Python 标准库。
- 当前脚本优先使用 `argparse`、`pathlib`、`re`、`dataclasses`、`unittest` 等标准库能力。
- 如需引入第三方依赖，必须先说明原因，并确保测试和运行方式同步更新。

## 文本处理原则

- 只修改脚本职责范围内的文本结构。
- 保留无关内容的原始顺序和语义。
- 对可预期的非法输入给出明确错误，而不是静默产生不完整结果。
- 正则表达式应尽量限定作用范围，避免误伤普通正文。
- 如果处理对象可能跨行，应显式启用并测试跨行场景。

## 测试规范

每个工具脚本应有对应测试文件：

```text
tests/test_<script_name>.py
```

测试应覆盖：

- 核心纯函数行为。
- 多个典型输入和边界输入。
- CLI 原地覆盖输入文件。
- CLI 使用 `--output` 时保留输入文件。
- 不支持的后缀或参数错误。

测试框架使用 Python 标准库 `unittest`。CLI 测试应使用 `tempfile` 创建临时文件，并通过 `subprocess.run` 调用真实脚本。

推荐验证命令：

```bash
python -m unittest discover -s tests -v
```

## 新增脚本检查清单

新增工具脚本前后应检查：

- 顶部有中文模块说明。
- 脚本职责单一，文件名清晰。
- 核心逻辑是可直接测试的纯函数。
- 文件读写使用 UTF-8。
- CLI 支持 `<input_file> [--output <output_file>]`。
- `main(argv: list[str] | None = None) -> int` 可被测试直接调用。
- 导入脚本不会执行文件读写或命令行逻辑。
- 有对应 `unittest` 测试。
- `python -m unittest discover -s tests -v` 通过。
