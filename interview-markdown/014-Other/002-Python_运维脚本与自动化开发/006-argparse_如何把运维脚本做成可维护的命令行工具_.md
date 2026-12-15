# argparse 如何把运维脚本做成可维护的命令行工具？

# 题目：argparse 如何把运维脚本做成可维护的命令行工具？

## 面试官考察点

- 是否掌握位置参数、可选参数、类型、默认值、choices 和 help。
- 是否能为脚本设计清晰的参数契约和错误提示。
- 是否关注 dry-run、环境选择、确认开关和退出码。

## 回答思路

1. 先说明 argparse 用于定义和解析命令行参数。
2. 再讲参数类型、校验、帮助信息和子命令。
3. 最后结合运维脚本说明安全开关和可用性。

## 标准答案

`argparse` 是 Python 标准库中构建命令行工具的常用方式。它可以定义位置参数、可选参数、布尔开关、默认值、类型转换、choices 和帮助文档，让脚本从“改代码运行”变成“参数化执行”。运维脚本尤其需要明确输入边界，例如 `--env prod|staging`、`--dry-run`、`--force`、`--limit`、`--timeout`。

好的参数设计应让危险动作默认不可执行。比如批量删除、重命名、重启服务等操作，默认 dry-run 或要求 `--confirm`；生产环境需要额外确认；参数错误时由 argparse 自动给出帮助并返回非零。复杂工具可用 subparsers 拆成 `scan`、`apply`、`rollback` 等子命令。

面试中不要只会写 `parser.add_argument`，还要讲可维护性：参数命名一致、帮助信息可读、默认值安全、错误提示明确、执行日志包含参数快照，方便审计和复现。

## 简短回答

argparse 用来定义位置参数、可选参数、类型校验、choices 和帮助信息。运维脚本要设计 `--dry-run`、`--force`、环境选择和清晰退出码，避免靠改代码执行。

## 实战场景

清理日志脚本从硬编码目录改成 argparse 参数，支持 `--root`、`--days`、`--dry-run` 和 `--force`，上线前先预演输出将删除文件，避免误删业务目录。

## 常见追问

### 追问 1：布尔参数怎么写？

常用 `action='store_true'` 或 Python 新版本中的 `BooleanOptionalAction`。

### 追问 2：choices 有什么价值？

限制参数只能取允许值，减少拼写错误和环境误操作。

### 追问 3：复杂脚本参数很多怎么办？

用子命令、配置文件和参数分组，保持每个命令职责清晰。

## 易错点

- 用 `sys.argv` 手动解析复杂参数。
- 危险操作没有 dry-run 或确认。
- help 文档缺失，导致工具不可交接。

## 相关命令 / 配置 / 示例

```python
import argparse

parser = argparse.ArgumentParser(description="cleanup old logs")
parser.add_argument("--root", required=True)
parser.add_argument("--days", type=int, default=30)
parser.add_argument("--env", choices=["dev", "staging", "prod"], default="prod")
parser.add_argument("--dry-run", action="store_true")
args = parser.parse_args()
```
