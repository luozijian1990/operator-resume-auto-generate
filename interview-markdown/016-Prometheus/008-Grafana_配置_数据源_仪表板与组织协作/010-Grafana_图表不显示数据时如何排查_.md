# Grafana 图表不显示数据时如何排查？

# 题目：Grafana 图表不显示数据时如何排查？

## 面试官考察点

- 是否能从时间范围、变量、PromQL、数据源、权限和 Prometheus target 分层排查。
- 是否知道 Query Inspector、Explore 和 Prometheus UI 的作用。
- 是否能区分 Grafana 展示问题和后端无数据。

## 回答思路

1. 先确认是单面板、单变量还是全数据源问题。
2. 再用 Explore/Prometheus UI 验证查询。
3. 最后排查数据源、权限、时间和采集链路。

## 标准答案

Grafana 无数据先看范围：是否选错时间、时区、变量、datasource、面板重复维度或 max data points。用 Query Inspector 查看实际发送的 PromQL、step、返回状态和耗时；复制 PromQL 到 Grafana Explore 或 Prometheus UI 验证。如果 Prometheus UI 也无数据，再查 target、up、指标名、标签、relabel 和 scrape。

如果 Prometheus 有数据但 Grafana 无数据，常见原因是变量值为空、数据源 UID 错误、权限不足、面板 transformation 过滤掉结果、单位/阈值无关但显示方式误解、Grafana 到数据源网络或认证失败。新接入指标还要确认 scrape 周期、时间范围和 label 是否匹配。

## 简短回答

Grafana 无数据按层排查：时间范围和变量、实际 PromQL、Query Inspector、Prometheus UI、数据源连通/权限、target up 和指标标签。先区分展示问题还是采集问题。

## 实战场景

社区大盘导入后所有面板空白，Query Inspector 显示变量 `$job` 为空，原因是本地 node_exporter job 名叫 `node-exporter` 而不是 `node`。

## 常见追问

### 追问 1：Prometheus UI 有数据但 Grafana 没有怎么办？

检查数据源、变量、时间范围、step、权限、面板 transformation 和 datasource UID。

### 追问 2：Grafana 变量为空怎么查？

查看变量查询语句，在 Explore 或 Prometheus API 中执行，确认 label 名和 match 条件。

### 追问 3：只有长时间范围无数据是什么原因？

可能本地 retention 不够、远程数据源没配置、downsampling/step 设置或查询超时。

## 易错点

- 直接认为 Prometheus 采集坏了。
- 不看 Query Inspector。
- 导入大盘后不适配 job、cluster、namespace 等标签。

## 相关命令 / 配置 / 示例

```bash
Query Inspector -> Query -> Copy PromQL
up{job="$job"}
curl -G http://prometheus:9090/api/v1/query --data-urlencode "query=up"
label_values(up, job)
```
