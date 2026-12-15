# 如何查询 Prometheus 标签值，并把它用于 Grafana 变量和元数据探索？

# 题目：如何查询 Prometheus 标签值，并把它用于 Grafana 变量和元数据探索？

## 面试官考察点

- 是否知道 Prometheus HTTP API 和 Grafana label_values 的关系。
- 是否能用标签探索指标、job、instance、service 等维度。
- 是否知道 label 查询只返回元数据，不等于业务数据查询。

## 回答思路

1. 先说明标签值查询的用途。
2. 再给出 Prometheus API、PromQL 和 Grafana 变量方式。
3. 最后补充性能和权限注意事项。

## 标准答案

标签值查询常用于探索有哪些 job、instance、namespace、service，也常用于 Grafana 变量。Prometheus HTTP API 可以用 `/api/v1/label/<label_name>/values` 查询某个标签所有值，也可以通过 `/api/v1/series` 在指定 match 条件下找 series。Grafana 的 Prometheus 变量常用 Label values 查询，本质也是调用 Prometheus API。

面试里要说明：标签值查询服务于元数据探索和仪表板筛选，不是替代 PromQL 聚合。生产中变量应限制数据源、时间范围和 match 条件，避免在高基数标签上全局查询，例如对 pod、path、user_id 这类维度无约束扫描会拖慢 Grafana 和 Prometheus。

## 简短回答

标签值可通过 Prometheus HTTP API 或 Grafana 变量查询，用来发现 job、instance、service 等维度。它是元数据查询，要限制 match 条件，避免高基数标签拖慢系统。

## 实战场景

Grafana 大盘做 `$service` 变量时，可以查询 `label_values(up{cluster="$cluster"}, service)`，让面板按服务过滤。

## 常见追问

### 追问 1：PromQL 里有没有 label_values 函数？

Prometheus 原生 PromQL 没有通用 `label_values()` 函数，Grafana 变量里的 label_values 是 Grafana 对 Prometheus API 的封装。

### 追问 2：为什么变量查询会拖慢 Grafana？

变量如果全局扫描高基数 series，每次打开大盘都会触发大量元数据查询。

### 追问 3：怎么查某个指标有哪些标签？

可以看 `/api/v1/series?match[]=metric`，也可以在 Prometheus UI 或 Grafana Explore 中探索。

## 易错点

- 把 Grafana 的 label_values 当成 PromQL 函数。
- 变量不加 match 条件，全局扫所有 series。
- 把 request path、user_id 这类高基数标签做下拉变量。

## 相关命令 / 配置 / 示例

```bash
curl -G http://localhost:9090/api/v1/label/job/values
curl -G http://localhost:9090/api/v1/series --data-urlencode "match[]=up{job="node"}"
# Grafana variable query: label_values(up{cluster="$cluster"}, instance)
```
