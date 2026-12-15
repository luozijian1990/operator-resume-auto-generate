# socket 调用和网络连接生命周期如何串起来？

# 题目：socket 调用和网络连接生命周期如何串起来？

## 面试官考察点

- 是否能从系统调用角度解释 socket、bind、listen、accept、connect、read/write、close。
- 是否理解 TCP 三次握手、连接队列、文件描述符和进程关系。
- 是否能用 `ss`、`lsof`、`strace` 排查监听和连接问题。

## 回答思路

1. 先从服务端和客户端分别讲 socket 生命周期。
2. 再解释连接建立后 fd 与 read/write 的关系。
3. 最后落到生产排障：端口监听、连接状态、队列、TIME_WAIT、fd 和日志。

## 标准答案

网络连接在进程看来也是文件描述符。服务端通常先 `socket()` 创建 socket fd，再 `bind()` 绑定本地 IP 和端口，`listen()` 进入监听状态并设置 backlog，随后循环 `accept()` 接受连接；每个已接受连接会返回新的 fd，用于 `read/recv` 和 `write/send`。客户端通常 `socket()` 后调用 `connect()`，内核发起 TCP 三次握手，连接建立后同样通过 fd 读写数据。

连接终止时，应用调用 `close()` 或 `shutdown()`，内核按 TCP 状态机发送 FIN/RST 并释放资源。fd 不关闭会造成连接泄漏和 `too many open files`；服务端 accept 慢或 backlog 太小会导致连接队列溢出；大量短连接可能出现 TIME_WAIT 增多；进程退出时内核会关闭它持有的 socket，但优雅停机仍要处理在途请求。

排障时先看端口是否监听：`ss -lntp`、`lsof -iTCP:<port> -sTCP:LISTEN -nP`。连接卡住时看 `ss -tan` 的 `SYN-SENT`、`SYN-RECV`、`ESTAB`、`TIME-WAIT`，再配合防火墙、路由、DNS、抓包和应用日志。系统调用层可用 `strace -f -e trace=network -p <pid>` 短时间观察 `socket/connect/accept/sendto/recvfrom` 返回值和错误码。

## 简短回答

服务端通常 `socket -> bind -> listen -> accept -> read/write -> close`，客户端通常 `socket -> connect -> read/write -> close`。每条连接对应进程中的 fd。排障先看监听端口和连接状态，再看 fd、backlog、日志和网络链路。

## 实战场景

应用启动正常但客户端连不上。`systemctl status` active，`ss -lntp` 却没有 8080 监听，`journalctl` 显示配置端口绑定失败。修复配置后端口出现，再用 `curl` 和连接数监控验证。

## 常见追问

### 追问 1：监听 socket 和已连接 socket 是同一个 fd 吗？

不是。监听 fd 用于 accept 新连接；每次 accept 成功会返回一个新的连接 fd，后续数据读写发生在连接 fd 上。

### 追问 2：connection refused 通常说明什么？

目标主机可达，但目标端口没有进程监听，或被本机快速拒绝。要看服务是否监听、地址是否绑定正确、防火墙是否 reject。

### 追问 3：大量 TIME_WAIT 一定是故障吗？

不一定。TIME_WAIT 是 TCP 正常关闭的一部分。是否异常要看数量、端口耗尽、连接失败率、短连接模式和客户端/服务端角色。

## 易错点

- 只看进程存在，不确认端口是否监听。
- 把监听 fd 和连接 fd 混为一谈。
- 遇到连接问题只 ping，不看 TCP 状态、端口、路由和防火墙。

## 相关命令 / 配置 / 示例

```bash
ss -lntp
ss -tan state established
ss -tan state syn-recv
lsof -iTCP:8080 -sTCP:LISTEN -nP
strace -f -e trace=network -p <pid>
cat /proc/<pid>/fdinfo/<fd>
cat /proc/sys/net/core/somaxconn
journalctl -u app.service -n 100 --no-pager
```
