# 自研 Exporter 时应该如何设计指标、采集器和运行方式？

# 题目：自研 Exporter 时应该如何设计指标、采集器和运行方式？

## 面试官考察点

- 是否能说明自研 Exporter 的核心是采集目标状态并暴露规范 metrics。
- 是否能设计指标命名、类型、标签、采集超时和错误处理。
- 是否知道 Collector 模式、缓存、并发和自监控的重要性。

## 回答思路

1. 先明确采集对象和指标契约。
2. 再设计指标类型、标签和采集流程。
3. 最后补充测试、性能和运行治理。

## 标准答案

自研 Exporter 不是把脚本输出简单拼成文本，而是要定义稳定的指标契约。先明确采集对象、采集频率、权限、接口超时和失败语义；再为每个指标选择 Counter、Gauge、Histogram 等类型，命名包含命名空间和单位，标签只保留低基数定位维度，避免把错误详情、SQL、用户 ID 放进标签。

实现上可使用官方 client library 的 Collector，自定义 `Describe/Collect` 或注册 GaugeVec/CounterVec。采集慢的后端要做超时、并发限制和缓存，避免 Prometheus scrape 超时拖垮目标系统。Exporter 自身也要暴露 `up`、采集耗时、失败次数、最后成功时间等自监控指标，并用 `promtool` 或 curl 验证格式。

## 简短回答

自研 Exporter 要先设计指标契约，再实现采集、超时、缓存、错误处理和自监控。重点是指标类型正确、命名规范、标签低基数、采集不拖垮目标系统。

## 实战场景

给内部负载均衡设备写 Exporter 时，不应把每个连接 ID 做标签，而应暴露 VIP、后端、状态、连接数、失败数和采集成功时间。

## 常见追问

### 追问 1：自研 Exporter 最常见的问题是什么？

标签高基数、采集超时、权限过大、错误时返回空数据但不暴露失败指标。

### 追问 2：采集目标接口很慢怎么办？

设置超时和并发上限，必要时后台周期采集缓存，scrape 只读取最近一次结果，并暴露缓存年龄。

### 追问 3：如何证明 Exporter 输出合法？

用 `curl /metrics`、Prometheus Targets 页和 `promtool check metrics` 验证格式、类型和 HELP/TYPE。

## 易错点

- 用字符串拼接随意生成不稳定指标。
- 没有超时和缓存，Prometheus 一抓取就压垮后端。
- 错误时静默返回 200 空指标，造成假正常。

## 相关命令 / 配置 / 示例

```bash
curl -s http://localhost:9108/metrics | promtool check metrics
# 指标命名示例
mydevice_backend_up{vip="pay", backend="10.0.0.1"} 1
mydevice_scrape_duration_seconds 0.23
```
