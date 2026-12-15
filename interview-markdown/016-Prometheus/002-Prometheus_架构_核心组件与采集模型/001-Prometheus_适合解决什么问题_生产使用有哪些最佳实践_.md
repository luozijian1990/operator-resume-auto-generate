# Prometheus 适合解决什么问题，生产使用有哪些最佳实践？

# 题目：Prometheus 适合解决什么问题，生产使用有哪些最佳实践？

## 面试官考察点

- 是否能准确描述 Prometheus 是指标监控和告警系统。
- 是否能说清标签模型、Pull、PromQL、服务发现和本地 TSDB 的特点。
- 是否知道生产最佳实践包括命名、标签、容量、告警和高可用边界。

## 回答思路

1. 先给出 Prometheus 定位。
2. 再列核心特点。
3. 最后补充生产实践和不适合场景。

## 标准答案

Prometheus 是面向指标的开源监控与告警系统，核心是带标签的时间序列、HTTP Pull 抓取、PromQL 查询、规则计算、本地 TSDB 和 Alertmanager 告警生态。它特别适合云原生应用、Kubernetes、主机、中间件、Exporter 生态和 SLO 指标监控。

生产最佳实践包括：指标命名遵循单位和后缀约定；标签只保留低基数且对定位有价值的维度；先 `rate` 后聚合 Counter；用 recording rule 固化重查询；告警按影响和持续时间设计；Prometheus 本地保留周期不要无限拉长；大规模场景考虑分片、remote_write、Thanos 或 VictoriaMetrics；对 Prometheus 自身也要监控 scrape、rule、TSDB、remote_write 和资源使用。

## 简短回答

Prometheus 是指标监控和告警系统，强在标签时间序列、Pull、PromQL、服务发现和生态。生产要治理指标命名、标签基数、规则、告警、容量和高可用，不适合当日志库或精确计费库。

## 实战场景

平台团队给所有服务接入 Prometheus 时，应提供统一指标规范、ServiceMonitor 模板、公共告警规则和 Grafana 大盘，而不是让每个团队随意命名和加标签。

## 常见追问

### 追问 1：Prometheus 不适合什么场景？

不适合存日志、逐笔审计、强一致计费和无限期明细保存；这些场景要用日志系统、数据库或长期存储平台。

### 追问 2：为什么标签治理是最佳实践重点？

标签决定 series 数和查询维度，高基数标签会直接推高内存、磁盘和查询成本。

### 追问 3：Prometheus 单节点自治有什么好处？

单节点即可采集、查询和告警，故障域清晰，部署简单；但全局查询和长期存储需要额外生态补足。

## 易错点

- 把 Prometheus 当通用时序数据库或日志系统。
- 不限制 label 导致高基数。
- 只安装服务，不监控 Prometheus 自身。

## 相关命令 / 配置 / 示例

```bash
prometheus --config.file=/etc/prometheus/prometheus.yml --storage.tsdb.retention.time=15d
promtool check config /etc/prometheus/prometheus.yml
promtool check rules /etc/prometheus/rules/*.yml
```
