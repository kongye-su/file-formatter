# format_math_blocks.py 接口说明

本文档描述 `format_math_blocks.py` 的输入输出接口，供后续编写同类脚本参考。

## 命令行接口

```
python format_math_blocks.py <input_file> [--output <output_file>]
```

| 参数 | 必填 | 说明 |
|------|------|------|
| `input_file` | 是 | 输入文件路径（位置参数） |
| `--output` | 否 | 输出文件路径；省略时原地覆盖输入文件 |

- 退出码：成功返回 `0`
- 文件编码：统一使用 UTF-8 读写

## Python API

### `format_text(text: str) -> str`

核心纯函数，接收原始文本字符串，返回格式化后的字符串。

- 输入：任意文本（可含 `\r\n`、`\r`、`\n` 换行，内部统一转为 `\n`）
- 输出：格式化后的文本字符串

### `format_file(input_path: Path, output_path: Path | None = None) -> None`

文件级封装，读取 → 格式化 → 写入。

- `input_path`：输入文件的 `Path` 对象
- `output_path`：输出文件的 `Path` 对象；为 `None` 时覆盖原文件

### `main(argv: list[str] | None = None) -> int`

CLI 入口，解析命令行参数后调用 `format_file`。

- `argv`：命令行参数列表；为 `None` 时使用 `sys.argv[1:]`
- 返回值：退出码（`0` 表示成功）

## 编写新脚本的约定

后续脚本应遵循相同模式：

1. **分层设计**：纯文本处理函数 (`format_text`) → 文件 IO 封装 (`format_file`) → CLI 入口 (`main`)
2. **CLI 参数**：第一个位置参数为输入文件，`--output` 可选指定输出路径，省略则原地修改
3. **编码**：读写均使用 UTF-8
4. **换行符**：内部统一为 `\n`，入口处做 `\r\n` / `\r` 转换
5. **入口写法**：`if __name__ == "__main__": raise SystemExit(main())`
6. **可测试性**：`main` 接受 `argv` 参数，方便单元测试直接调用；核心逻辑为纯函数，不依赖文件 IO
