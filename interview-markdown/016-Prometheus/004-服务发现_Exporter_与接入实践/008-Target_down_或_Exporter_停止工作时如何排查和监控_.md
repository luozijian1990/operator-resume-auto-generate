# Target down 或 Exporter 停止工作时如何排查和监控？

# 题目：Target down 或 Exporter 停止工作时如何排查和监控？

## 面试官考察点

- 是否能沿 Prometheus Targets、up、scrape error、网络、进程、日志排查。
- 是否知道 Exporter 自身也要被进程管理和告警覆盖。
- 是否能区分 exporter 挂、目标系统挂、网络/TLS/认证失败和 relabel 错误。

## 回答思路

1. 先从 Prometheus 侧确认 up 和错误。
2. 再检查网络、端口、metrics、进程和权限。
3. 最后补充自监控和恢复策略。

## 标准答案

Target down 排查从 Prometheus UI Targets 或 `up` 指标开始，查看 last scrape、scrape duration、error。若是连接失败，查 DNS、路由、防火墙、安全组、Service/Endpoints；若是 401/403，查认证和 TLS；若是超时，查 Exporter 或目标系统慢；若 target 根本不存在，查服务发现和 relabel。

Exporter 停止工作要用 systemd、Kubernetes probes、进程监控和 `up{job="exporter"} == 0` 告警覆盖。还要监控 scrape timeout、sample limit、Exporter 采集失败指标和自身日志。恢复时不要只重启，要确认是否由权限、目标后端慢、版本升级或资源耗尽导致。

## 简短回答

先看 Prometheus Targets 和 `up`，再查 scrape error、网络、端口、/metrics、进程、权限和 relabel。Exporter 本身要有进程管理、健康检查和 up 告警。

## 实战场景

MySQL 图表突然无数据，发现 `mysql_up=0` 且 scrape 超时；继续查 mysqld_exporter 日志，定位为监控账号密码轮换后 Secret 未更新。

## 常见追问

### 追问 1：up=0 和指标缺失有什么区别？

`up=0` 表示 Prometheus 抓取目标失败；指标缺失可能是 exporter 不再暴露该指标、relabel 丢弃、采集源无数据或 target 不存在。

### 追问 2：Exporter 进程正常但 target down 怎么办？

curl `/metrics`，查 scrape path、TLS、认证、超时、sample limit 和 Prometheus 到 Exporter 的网络。

### 追问 3：如何避免 Exporter 停止无人知道？

给所有 exporter job 配置 `up == 0` 告警，Kubernetes 加 probe，主机用 systemd restart 和进程监控。

## 易错点

- 只重启 Exporter，不看 scrape error。
- 没有对 Exporter 自身配置告警。
- 把 relabel 过滤导致的 target 消失误判为网络故障。

## 相关命令 / 配置 / 示例

```bash
up{job="mysql"} == 0
curl -v http://10.0.0.10:9104/metrics
systemctl status mysqld_exporter
kubectl get endpoints -n <ns> <svc>
```
