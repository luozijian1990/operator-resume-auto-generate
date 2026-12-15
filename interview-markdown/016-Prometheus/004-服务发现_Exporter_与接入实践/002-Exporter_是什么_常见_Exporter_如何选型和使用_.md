# Exporter 是什么，常见 Exporter 如何选型和使用？

# 题目：Exporter 是什么，常见 Exporter 如何选型和使用？

## 面试官考察点

- 是否理解 Exporter 是把系统或中间件指标暴露为 Prometheus 格式的适配层。
- 是否能列举 node_exporter、mysqld_exporter、blackbox_exporter、kube-state-metrics 等常见组件。
- 是否知道 Exporter 不等于业务埋点，也不应承载复杂控制逻辑。

## 回答思路

1. 先定义 Exporter 的角色。
2. 再按主机、中间件、黑盒、Kubernetes 分类。
3. 最后说明选型、权限和指标质量。

## 标准答案

Exporter 是指标适配器，把操作系统、中间件、数据库、网络探测或第三方系统状态转换成 Prometheus 文本格式并暴露 `/metrics`。常见的有 node_exporter 监控 Linux 主机，mysqld_exporter 监控 MySQL，redis_exporter 监控 Redis，blackbox_exporter 做 HTTP/TCP/ICMP 黑盒探测，kube-state-metrics 暴露 Kubernetes 对象状态。

选型时优先使用官方或社区成熟 Exporter，确认版本维护、权限最小化、指标命名、标签基数和采集开销。Exporter 只负责采集和暴露指标，不应写入 Prometheus，也不应承担自动修复、告警路由等控制逻辑。业务内部指标优先用客户端库直接埋点，而不是绕一层 Exporter。

## 简短回答

Exporter 是把系统、中间件或外部服务状态转成 Prometheus 指标的适配器。选型要看成熟度、权限、指标质量、标签基数和采集开销，业务指标通常直接埋点。

## 实战场景

监控 Linux 用 node_exporter，监控 MySQL 用 mysqld_exporter，监控站点可用 blackbox_exporter，监控 K8s 对象状态用 kube-state-metrics。

## 常见追问

### 追问 1：Exporter 挂了业务会受影响吗？

通常不会直接影响业务，但会造成监控盲区，需要对 exporter 的 up、scrape_error 和进程状态告警。

### 追问 2：Exporter 指标越多越好吗？

不是。无用指标会增加样本量和成本，应关闭高开销 collector 或用 metric relabel 丢弃无用指标。

### 追问 3：Exporter 需要什么权限？

按目标系统最小权限授权，例如 MySQL 只给监控查询所需权限，避免使用高权限业务账号。

## 易错点

- 把 Exporter 当成 Prometheus 服务端插件。
- 用业务高权限账号跑 Exporter。
- 默认打开所有 collector，不评估开销和基数。

## 相关命令 / 配置 / 示例

```bash
./node_exporter --collector.filesystem.mount-points-exclude="^/(dev|proc|sys|run)($|/)"
./mysqld_exporter --config.my-cnf=/etc/mysqld_exporter.cnf
up{job=~"node|mysql|blackbox"}
```
