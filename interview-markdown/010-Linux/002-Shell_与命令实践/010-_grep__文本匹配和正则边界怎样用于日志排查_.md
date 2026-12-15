# `grep` 文本匹配和正则边界怎样用于日志排查？

# 题目：`grep` 文本匹配和正则边界怎样用于日志排查？

## 面试官考察点

- 是否会递归查找目录中包含指定字符串的文件。
- 是否能区分普通字符串、基本正则、扩展正则、单词边界和大小写。
- 是否能在大日志中控制范围、输出行号和上下文。

## 回答思路

1. 先给出查文件内容的常用组合：`grep -RIn`、`--include`、`--exclude-dir`。
2. 再解释正则模式、引号、单词边界和固定字符串匹配。
3. 最后说明性能、二进制文件、权限错误和误匹配风险。

## 标准答案

查某目录下包含字符串的文件，可用 `grep -RIn --include='*.conf' 'proxy_pass' /etc/nginx`，其中 `-R` 递归，`-I` 忽略二进制文件，`-n` 显示行号。排查应用日志可用 `grep -n 'ERROR' /var/log/app/app.log | tail -50`，需要上下文时用 `grep -n -C3 'OutOfMemoryError' app.log`。

`grep` 默认是基本正则，`grep -E` 使用扩展正则，`grep -F` 按固定字符串匹配，适合包含 `.`、`[`、`*` 这类特殊字符的日志关键字。`grep '\baaa\b' file` 中 `\b` 表示单词边界，会匹配独立单词 `aaa`，不会匹配 `aaaa` 或 `xaaa`；但中文、下划线和不同 locale 下边界含义要谨慎。生产脚本中模式要用单引号，避免 shell 提前解释反斜杠和 `$`。

大目录搜索要排除无关路径：`grep -RIn --exclude-dir={.git,node_modules,target} 'DB_PASSWORD' /opt/app`。权限错误不要简单 `2>/dev/null` 后下结论，可以先记录到错误文件。统计日志时常见链路是 `grep ' 500 ' access.log | awk '{print $7}' | sort | uniq -c | sort -nr | head`，但状态码位置依赖日志格式，不能照搬。

## 简短回答

内容查找常用 `grep -RIn`，固定字符串用 `-F`，扩展正则用 `-E`，上下文用 `-A/-B/-C`。正则要用引号保护，生产搜索要限制目录、排除大目录并保留错误输出。

## 实战场景

怀疑配置泄露时，执行 `grep -RIn --exclude-dir=.git --exclude='*.jar' -E 'AKIA|password|token' /opt/app 2>/tmp/grep-secret.err`，再人工确认命中项是否是测试数据或真实密钥。

## 常见追问

### 追问 1：`grep -F` 什么时候更合适？

查固定字符串且包含正则特殊字符时用 `-F`，例如查字面量 `10.0.0.1:8080`，避免 `.` 被当成任意字符。

### 追问 2：为什么递归 grep 要加 `--exclude-dir`？

可以跳过 `.git`、依赖目录和构建产物，减少耗时、错误输出和无关命中。

### 追问 3：`grep '\baaa\b'` 为什么不匹配 `aaa_1` 中的 `aaa`？

下划线通常被视为单词字符，`aaa` 后面不是单词边界，所以不会按独立单词匹配。

## 易错点

- 没有给正则加引号，导致 shell 先展开。
- 用 `grep pattern *` 搜索大目录，漏掉子目录和隐藏文件。
- 直接把日志字段位置写死，忽略不同 access log 格式。

## 相关命令 / 配置 / 示例

```bash
grep -RIn --include='*.conf' 'proxy_pass' /etc/nginx
grep -n -C3 'OutOfMemoryError' /var/log/app/app.log
grep -F '10.0.0.1:8080' /var/log/nginx/error.log
grep -RIn --exclude-dir={.git,node_modules,target} 'DB_PASSWORD' /opt/app
grep ' 500 ' /var/log/nginx/access.log | awk '{print $7}' | sort | uniq -c | sort -nr | head
```
