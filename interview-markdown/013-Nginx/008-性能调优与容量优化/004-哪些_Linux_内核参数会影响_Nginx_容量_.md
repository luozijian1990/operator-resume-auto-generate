# 哪些 Linux 内核参数会影响 Nginx 容量？

# 题目：哪些 Linux 内核参数会影响 Nginx 容量？

## 面试官考察点

- 是否能准确说明”Linux 内核参数与文件描述符优化”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：nofile 决定进程可打开 fd，上限不足会出现 too many open files。
- 是否能说清风险边界和验证方式：TIME_WAIT、SYN backlog、conntrack 等要结合实际网络路径分析。

## 回答思路

1. 先列出四类关键内核参数：文件描述符（nofile / fs.file-max），连接队列（somaxconn / tcp_max_syn_backlog），端口与连接（ip_local_port_range / tcp_tw_reuse），缓冲区与内存（rmem/wmem / tcp_mem），逐一说明对 Nginx 容量的影响。
2. 再关联典型故障场景：nofile 不足导致 “too many open files” 错误，临时端口耗尽（ip_local_port_range 太小）导致 “cannot assign requested address”，somaxconn 过小导致高并发时 TCP 握手失败。
3. 最后给出注意事项：systemd 的 LimitNOFILE、PAM limits 和 Nginx worker_rlimit_nofile 三处必须对齐，内核参数不能直接照搬网上的配置，要结合内核版本、业务连接模型和压测结果谨慎调整。

## 标准答案

Nginx 高并发受 Linux 文件描述符、端口、队列、TCP 状态和内存限制影响。常见调整包括 nofile、`fs.file-max`、`net.core.somaxconn`、`net.ipv4.ip_local_port_range`、`tcp_tw_reuse`、`tcp_max_syn_backlog` 等。参数要结合内核版本和业务方向谨慎设置。

生产环境回答时要把这个问题拆成几个可验证的点：

1. nofile 决定进程可打开 fd，上限不足会出现 too many open files。
2. `somaxconn` 和 listen backlog 影响接入队列。
3. 本机主动连接大量上游时，本地临时端口范围可能成为瓶颈。
4. TIME_WAIT、SYN backlog、conntrack 等要结合实际网络路径分析。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

Nginx 高并发受 Linux 文件描述符、端口、队列、TCP 状态和内存限制影响。常见调整包括 nofile、`fs.file-max`、`net.core.somaxconn`、`net.ipv4.ip_local_port_range`、`tcp_tw_reuse`、`tcp_max_syn_backlog` 等。参数要结合内核版本和业务方向谨慎设置。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

Nginx 作为反向代理主动连接大量短连接上游，出现 cannot assign requested address，排查发现临时端口耗尽和 TIME_WAIT 堆积。

## 常见追问

### 追问 1：nofile 要在哪些地方改？

systemd unit LimitNOFILE、系统 limits、Nginx worker_rlimit_nofile 都要一致。

### 追问 2：临时端口耗尽常见于什么场景？

Nginx 主动向上游建立大量短连接，且连接复用不足。

### 追问 3：内核参数能直接照搬吗？

不能，要看内核版本、业务连接模型和压测结果。

## 易错点

- 只改 sysctl，不改 systemd LimitNOFILE。
- 看到 TIME_WAIT 就盲目清理，忽略连接复用和协议设计。
- 把内核参数调大但上游容量不变。

## 相关命令 / 配置 / 示例

```bash
sysctl fs.file-max net.core.somaxconn net.ipv4.ip_local_port_range net.ipv4.tcp_max_syn_backlog
ulimit -n
ss -ant state time-wait | wc -l
sysctl -w net.core.somaxconn=65535
```
