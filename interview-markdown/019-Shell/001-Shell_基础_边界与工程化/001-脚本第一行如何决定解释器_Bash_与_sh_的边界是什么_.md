# 脚本第一行如何决定解释器，Bash 与 sh 的边界是什么？

# 题目：脚本第一行如何决定解释器，Bash 与 sh 的边界是什么？

## 面试官考察点

- 是否理解 shebang 只在直接执行脚本时生效。
- 是否能区分 `/bin/bash`、`/bin/sh` 和 `/usr/bin/env bash` 的差异。
- 是否知道数组、`[[ ]]`、进程替换等 Bash 特性在 POSIX sh 下不兼容。

## 回答思路

1. 先说明 `#!` 的执行机制和第一行要求。
2. 再说明 Bash 专有语法与可移植脚本的取舍。
3. 最后补充生产脚本如何验证解释器、权限和运行方式。

## 标准答案

`#!/bin/bash` 是 shebang，内核在直接执行有执行权限的脚本时，会按这一行指定的解释器启动脚本。它必须在文件第一行，前面不能有空行或 BOM。若执行方式是 `bash script.sh`，实际解释器由命令行里的 `bash` 决定；若执行方式是 `./script.sh`，才会读取 shebang。

生产脚本要先决定目标是“明确依赖 Bash”还是“尽量兼容 POSIX sh”。如果脚本使用数组、`[[ ]]`、`(( ))`、`< <(...)`、`${var^^}`、`wait -n` 等 Bash 特性，就应该写 `#!/usr/bin/env bash` 或明确写 `/bin/bash`，并在发布环境检查 Bash 版本。若脚本要跑在精简容器、busybox 或多类 Unix 系统上，应避免 Bash 专有语法，改用 POSIX 写法。

我还会把 shebang 和运行前检查放进脚本骨架：`set -euo pipefail`、参数校验、依赖检测、日志输出和失败退出码。这样面试官看到的不只是“知道第一行含义”，而是知道解释器选择会影响脚本能否在线上稳定运行。

## 简短回答

`#!/bin/bash` 指定直接执行脚本时由 Bash 解释。使用 Bash 数组、`[[ ]]`、进程替换等特性时不要写成 `/bin/sh`；跨平台脚本则要避免 Bash 专有语法。

## 实战场景

某巡检脚本在测试机正常，放到 Alpine 容器里用 `/bin/sh` 执行后报 `syntax error: unexpected "("`。根因通常是脚本用了 Bash 数组或进程替换，但 shebang 或执行方式没有指定 Bash。

## 常见追问

### 追问 1：`bash script.sh` 会不会读取 shebang？

不会。此时脚本由命令行指定的 `bash` 解释，shebang 主要用于 `./script.sh` 这种直接执行方式。

### 追问 2：为什么常见写法是 `#!/usr/bin/env bash`？

它通过 PATH 查找 bash，适合 bash 不固定在 `/bin/bash` 的系统；但生产环境要保证 PATH 可信，并在脚本或发布流程中检查版本。

### 追问 3：脚本怎么判断自己正在用 Bash 跑？

可检查 `${BASH_VERSION:-}`，为空时提示需要 Bash 并退出；同时在 README、crontab 或 systemd unit 中固定执行方式。

## 易错点

- 脚本里用了 Bash 特性，却写 `#!/bin/sh`。
- shebang 前存在 BOM 或空行，导致直接执行失败。
- 以为所有 Linux 的 `/bin/sh` 都等同 Bash。

## 相关命令 / 配置 / 示例

```bash
#!/usr/bin/env bash
set -euo pipefail

[ -n "${BASH_VERSION:-}" ] || { echo "bash required" >&2; exit 2; }
echo "running with bash $BASH_VERSION"
```
