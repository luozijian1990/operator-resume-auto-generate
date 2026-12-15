# `trap` 如何捕捉信号并清理临时资源？

# 题目：`trap` 如何捕捉信号并清理临时资源？

## 面试官考察点

- 是否理解 `trap` 可处理 EXIT、INT、TERM、ERR 等事件。
- 是否能用 trap 清理临时文件、释放锁和记录中断。
- 是否知道信号处理不能替代完整事务和回滚。

## 回答思路

1. 先说明 trap 的基本语法和触发时机。
2. 再设计 cleanup 函数处理临时目录和锁。
3. 最后补充 SIGKILL 捕捉不了、清理逻辑要幂等。

## 标准答案

`trap` 用于在脚本收到信号或退出时执行指定动作，常见写法是 `trap cleanup EXIT`。无论脚本正常结束、错误退出，还是收到 INT/TERM，只要能进入退出流程，就可以清理临时目录、删除锁文件、记录日志或触发回滚。`trap 'handler' INT TERM` 可处理 Ctrl+C 和终止信号。

生产脚本通常先创建临时目录 `tmpdir=$(mktemp -d)`，再注册 `trap cleanup EXIT`。cleanup 要写成幂等：目录存在才删，锁存在才释放，避免多次执行报错。若脚本用了 `flock`，退出时文件描述符关闭会释放锁，也可以在 cleanup 中记录状态。

注意 `trap` 捕捉不了 SIGKILL，也不能保证系统崩溃、断电时清理完成。高风险操作仍要有事务设计和回滚脚本，不要把 trap 当成万能补偿。

## 简短回答

`trap cleanup EXIT INT TERM` 可在退出或中断时清理临时目录、锁和日志。cleanup 要幂等；SIGKILL 捕捉不了，关键变更仍要设计回滚。

## 实战场景

发布脚本解压包到临时目录，若用户 Ctrl+C 中断，trap 会删除临时目录并释放锁，避免下次发布误用半成品。

## 常见追问

### 追问 1：EXIT 和 ERR 有什么区别？

EXIT 在 shell 退出时触发；ERR 在命令错误且未被处理时触发，受 `set -e` 语义影响。

### 追问 2：能捕捉 `kill -9` 吗？

不能。SIGKILL 无法被捕捉、阻塞或忽略。

### 追问 3：cleanup 里可以直接 `rm -rf "$tmpdir"` 吗？

可以但必须先确认变量非空且路径符合预期，例如在 `/tmp` 下，避免空变量或错误路径。

## 易错点

- cleanup 使用未校验变量执行 `rm -rf`。
- 以为 trap 能处理所有异常，包括 SIGKILL 和主机宕机。
- trap 中再触发错误导致清理不完整。

## 相关命令 / 配置 / 示例

```bash
#!/usr/bin/env bash
set -euo pipefail

tmpdir="$(mktemp -d)"
cleanup() {
  status=$?
  [ -n "${tmpdir:-}" ] && [ -d "$tmpdir" ] && rm -rf "$tmpdir"
  echo "exit status=$status" >&2
}
trap cleanup EXIT INT TERM

cp app.tar.gz "$tmpdir/"
tar -xzf "$tmpdir/app.tar.gz" -C "$tmpdir"
```
