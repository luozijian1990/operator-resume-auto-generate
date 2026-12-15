# Shell 脚本如何调试、静态检查和自动化测试？

# 题目：Shell 脚本如何调试、静态检查和自动化测试？

## 面试官考察点

- 是否掌握 `bash -x`、`set -x`、`PS4`、`trap ERR` 等定位手段。
- 是否知道 ShellCheck、shfmt、bats/shunit2 的用途。
- 是否能把测试放到 CI，覆盖参数错误、边界输入和失败分支。

## 回答思路

1. 先说明临时调试和生产排障的区别。
2. 再给出静态检查、格式化和测试框架组合。
3. 最后说明如何避免调试日志泄露密码和敏感参数。

## 标准答案

调试 Shell 可以从 `bash -n` 做语法检查开始，再用 `bash -x script.sh` 或局部 `set -x` 跟踪命令展开。为了定位行号，可设置 `PS4='+${BASH_SOURCE}:${LINENO}:${FUNCNAME[0]}: '`。复杂脚本还可以用 `trap 'echo "failed at line $LINENO"' ERR` 输出失败位置。

静态质量建议使用 ShellCheck，它能发现未加引号、未定义变量、无效测试表达式、管道子 shell 等常见问题；用 shfmt 保持格式一致。自动化测试可用 bats 或 shunit2，把脚本拆成函数，测试参数校验、dry-run 输出、异常输入、依赖缺失、幂等重复执行和退出码。

生产排障要谨慎开启 `set -x`，因为命令展开会打印 token、密码、连接串和用户输入。包含密钥的命令应临时关闭 xtrace，日志也要脱敏。CI 中至少跑 `bash -n`、ShellCheck 和核心 bats 用例，避免上线后才发现脚本分支不可用。

## 简短回答

调试用 `bash -n`、`bash -x`、`set -x`、`PS4` 和 `trap ERR`；质量用 ShellCheck、shfmt、bats/shunit2，并在 CI 中测试参数、失败分支和退出码。

## 实战场景

发布脚本在 Jenkins 偶发失败，开启带行号的 xtrace 后发现变量展开为空导致 `rsync` 同步到错误路径。修复后新增 bats 用例覆盖空参数。

## 常见追问

### 追问 1：`bash -n` 能发现所有问题吗？

不能。它只做语法检查，无法发现运行时路径、权限、命令退出码和业务逻辑错误。

### 追问 2：ShellCheck 最常见能救什么问题？

未加双引号导致单词拆分和通配符展开、无效变量、错误测试语法、管道子 shell 变量丢失等。

### 追问 3：如何测试会改系统状态的脚本？

优先支持 dry-run，把核心逻辑函数化，使用临时目录和 mock 命令，避免测试直接改真实系统。

## 易错点

- 长期开启 `set -x` 导致日志泄露密码。
- 只测试成功路径，不测参数缺失、命令失败和重复执行。
- 脚本所有逻辑写在全局，无法单独测试函数。

## 相关命令 / 配置 / 示例

```bash
bash -n deploy.sh
shellcheck deploy.sh
shfmt -w deploy.sh
PS4='+${BASH_SOURCE}:${LINENO}: ' bash -x deploy.sh --dry-run

# bats
@test "missing env exits 2" {
  run ./deploy.sh
  [ "$status" -eq 2 ]
}
```
