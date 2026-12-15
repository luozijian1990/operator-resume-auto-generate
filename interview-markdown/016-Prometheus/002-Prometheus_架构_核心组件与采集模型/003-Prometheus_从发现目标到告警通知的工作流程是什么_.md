# Prometheus 从发现目标到告警通知的工作流程是什么？

# 题目：Prometheus 从发现目标到告警通知的工作流程是什么？

## 面试官考察点

- 是否能按服务发现、relabel、scrape、TSDB、rule、alert 的链路回答。
- 是否知道抓取失败、样本写入、规则评估和通知之间的时间关系。
- 是否能用该流程定位采集或告警问题。

## 回答思路

1. 先描述 target 发现和标签处理。
2. 再说明 scrape 和 TSDB 写入。
3. 最后讲查询、规则、告警和展示。

## 标准答案

Prometheus 启动后读取配置，通过 `static_configs`、file_sd、Kubernetes SD、云厂商 SD 等发现 target。target 标签先经过 `relabel_configs` 处理，可以保留、丢弃、改写地址或补充业务标签。随后 Prometheus 按 scrape interval 访问 `/metrics`，解析文本格式样本，把样本追加到 head block 和 WAL，再周期性切成 block、压缩和索引。

查询由 PromQL 引擎读取本地 TSDB 或远程读结果；recording rule 会把常用表达式提前计算成新时间序列；alerting rule 在 evaluation interval 周期内评估表达式，满足条件且超过 `for` 后进入 firing，再发给 Alertmanager。Alertmanager 继续做分组、去重、抑制、静默和通知。

## 简短回答

流程是发现目标、relabel 处理、按周期抓取 metrics、写入 WAL/head/block、本地查询和规则评估，告警触发后交给 Alertmanager 通知，Grafana 通过 API 查询展示。

## 实战场景

某服务没有告警但 Grafana 也查不到指标，应先看 target 是否 discovered，再看 scrape error、up 指标、样本是否写入，最后才看规则和 Alertmanager。

## 常见追问

### 追问 1：scrape_interval 和 evaluation_interval 有什么关系？

scrape_interval 控制采样频率，evaluation_interval 控制规则计算频率。告警延迟通常同时受二者、`for` 和 Alertmanager 分组参数影响。

### 追问 2：WAL 的作用是什么？

WAL 先记录新写入样本，Prometheus 崩溃后可重放恢复 head 中尚未落成 block 的数据。

### 追问 3：target 标签什么时候变成指标标签？

抓取目标的标签经过 relabel 后会附加到该 target 抓到的样本上，metric_relabel_configs 则在样本写入前处理指标标签。

## 易错点

- 跳过 relabel 和服务发现，无法解释 target 为什么出现或消失。
- 把数据写入和规则评估混成一个步骤。
- 告警没收到只查 Alertmanager，忽略规则是否已 firing。

## 相关命令 / 配置 / 示例

```bash
curl -s http://localhost:9090/api/v1/targets | jq .
curl -s http://localhost:9090/metrics | head
up{job="node"}
prometheus_tsdb_head_series
```
