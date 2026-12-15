# Bash 数组如何支撑批量数据遍历？

# 题目：Bash 数组如何支撑批量数据遍历？

## 面试官考察点

- 是否会定义、索引、追加、长度和遍历数组。
- 是否知道数组是 Bash 特性，不属于 POSIX sh。
- 是否能用数组安全保存带空格的文件名、主机名和命令参数。

## 回答思路

1. 先说明数组语法和引用方式。
2. 再强调遍历时使用 `"${array[@]}"`。
3. 最后结合批量主机、文件列表和命令参数说明使用场景。

## 标准答案

Bash 数组适合保存批量对象，例如主机列表、文件列表、服务名或命令参数。定义可写 `hosts=(web01 web02 "db 01")`，取值用 `${hosts[0]}`，长度用 `${#hosts[@]}`，追加用 `hosts+=(web03)`。遍历时应写 `for h in "${hosts[@]}"; do ...; done`，这样能保留每个元素的边界。

数组是 Bash 特性，脚本 shebang 必须是 bash，不能用 `/bin/sh`。如果数据来自文件，建议用 `mapfile -t hosts < hosts.txt` 读取每行，避免 `for h in $(cat hosts.txt)` 因空格和换行拆分出错。

生产中数组常用于构造命令参数：`cmd=(rsync -az --delete "$src/" "$dst/")`，再用 `"${cmd[@]}"` 执行。这样比拼字符串再 eval 安全得多。

## 简短回答

Bash 数组用 `arr=(a b)`，长度 `${#arr[@]}`，遍历用 `for x in "${arr[@]}"`。数组能安全保存带空格元素，但脚本必须用 Bash。

## 实战场景

批量检查多个 systemd 服务时，把服务名放入数组并逐个 `systemctl is-active`，比把字符串按空格拆分更可靠。

## 常见追问

### 追问 1：`${arr[*]}` 和 `${arr[@]}` 区别？

加双引号时，`"${arr[@]}"` 保留元素边界，`"${arr[*]}"` 合并为一个字符串。

### 追问 2：如何从文件读取数组？

Bash 中用 `mapfile -t arr < file`，保留每行作为一个元素。

### 追问 3：sh 脚本能用数组吗？

POSIX sh 没有 Bash 数组，若需要数组就明确使用 Bash，或改用逐行读取。

## 易错点

- 遍历数组写成 `${arr[@]}` 不加引号。
- 在 `/bin/sh` 下使用 Bash 数组。
- 用字符串拼命令再 `eval` 执行。

## 相关命令 / 配置 / 示例

```bash
#!/usr/bin/env bash
set -euo pipefail

services=(nginx sshd "my app")
for svc in "${services[@]}"; do
  systemctl is-active --quiet "$svc" && echo "$svc ok" || echo "$svc failed"
done

cmd=(find /var/log -type f -name "*.log" -mtime +7 -print)
"${cmd[@]}"
```
