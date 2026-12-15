# Apache Worker、Prefork 和 worker 并发容量如何理解？

# 题目：Apache Worker、Prefork 和 worker 并发容量如何理解？

## 面试官考察点

- 是否理解 Apache MPM 的进程/线程模型差异。
- 是否能说明 Prefork、Worker、Event 对内存、并发和兼容性的影响。
- 是否会根据 ServerLimit、ThreadsPerChild、MaxRequestWorkers 估算容量。

## 回答思路

1. 先说明 MPM 决定 Apache 如何处理连接和请求。
2. 再对比 Prefork 多进程、Worker 多进程多线程、Event 连接管理优化。
3. 最后讲容量计算、配置检查和生产风险。

## 标准答案

Apache MPM 决定请求处理模型。Prefork 是多进程模型，一个进程通常处理一个连接，隔离性好，适合依赖非线程安全模块的老应用，但内存占用高、并发成本大。Worker 是多进程多线程模型，每个子进程包含多个线程，线程处理请求，比 Prefork 更省内存，适合线程安全模块。Event 在 Worker 基础上优化 Keep-Alive 连接处理，让工作线程更少被空闲连接占住。

worker 并发容量不是固定答案，要看配置。Apache 2.4 中常用 `MaxRequestWorkers` 控制最大并发请求数；在 Worker/Event 模式下理论上与 `ServerLimit * ThreadsPerChild` 相关，不能超过这两个参数组合的上限。Prefork 则更多受进程数和单进程内存限制影响。面试时应说明并发容量要结合内存、CPU、模块、Keep-Alive、后端响应时间和操作系统 fd 限制评估。

生产里调整 MPM 不能只调大并发。需要看 server-status、CPU、内存、连接状态、请求耗时和后端容量。如果 Apache 后面还有 Tomcat/PHP-FPM，前端并发调得过大可能把后端线程池、连接池或数据库打爆。配置变更要先 `apachectl -M` 确认 MPM，再 `apachectl configtest` 验证。

## 简短回答

Prefork 是多进程，隔离好但耗内存；Worker 是多进程多线程，并发效率更高；Event 进一步优化 Keep-Alive 空闲连接。worker 最大并发要看 MaxRequestWorkers、ServerLimit、ThreadsPerChild 以及内存和后端容量。

## 实战场景

站点高峰时 Apache 连接堆积，server-status 显示大量 Keep-Alive 占住 worker。切换到 event MPM 并调低 KeepAliveTimeout 后，活动连接处理能力提升，但同时也要确认后端 Tomcat 没被更高转发并发压垮。

## 常见追问

### 追问 1：Prefork 现在还适合哪些场景？

主要是依赖非线程安全模块或老旧模块的场景。新站点通常优先考虑 event 或 worker，具体看模块兼容性。

### 追问 2：MaxRequestWorkers 调大就能提升吞吐吗？

不一定。如果瓶颈在后端应用、数据库或磁盘，调大只会增加排队和资源争用，甚至放大故障。

### 追问 3：怎么查看当前 Apache 使用哪个 MPM？

可以用 `apachectl -V` 看 Server MPM，用 `apachectl -M` 看加载模块，也可以查看发行版对应的 mpm 配置。

## 易错点

- 把 Worker 当成单进程模型，忽略多进程多线程。
- 背固定并发数，不看实际配置和版本。
- 只调 Apache，不校验后端 Tomcat、PHP-FPM 和数据库容量。

## 相关命令 / 配置 / 示例

```bash
apachectl -V | grep -i mpm
apachectl -M | grep mpm
apachectl configtest
curl http://127.0.0.1/server-status?auto
```
