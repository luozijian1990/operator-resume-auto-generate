# Thanos 架构中 Sidecar、Querier、Store、Compactor、Ruler 等组件如何分工？

# 题目：Thanos 架构中 Sidecar、Querier、Store、Compactor、Ruler 等组件如何分工？

## 面试官考察点

- 是否能说明 Thanos 通过对象存储和全局查询扩展 Prometheus。
- 是否知道 Sidecar、Querier、Store Gateway、Compactor、Ruler、Receive 的职责。
- 是否能描述查询路径和数据路径。

## 回答思路

1. 先说明 Thanos 解决的问题。
2. 再按组件讲数据上传、查询和压缩。
3. 最后补充 HA 去重和对象存储依赖。

## 标准答案

Thanos 目标是在不改变 Prometheus 核心模型的前提下提供长期存储、全局查询和多副本去重。Sidecar 与 Prometheus 同部署，读取本地 block 并上传对象存储，同时为 Querier 提供 StoreAPI 查询近期数据。Store Gateway 从对象存储读取历史 block 并对外提供查询。Querier 聚合 Sidecar、Store、Receive、Ruler 等 StoreAPI 端点，执行全局查询和副本去重。

Compactor 负责对象存储中 block 的 compaction、downsampling 和 retention；Ruler/Rule 负责基于 Thanos 全局查询执行 recording/alerting rules；Receive 可接收 Prometheus remote_write，适合集中写入模式。对象存储是长期数据核心，必须关注 bucket 权限、延迟、生命周期、压缩和一致性。

## 简短回答

Thanos 用 Sidecar 上传 Prometheus block 到对象存储，Store Gateway 查询历史 block，Querier 聚合全局数据并去重，Compactor 压缩和降采样，Ruler 执行全局规则，Receive 接收 remote_write。

## 实战场景

多个集群的 Prometheus 通过 Sidecar 上传 block 到 S3，Grafana 查询 Thanos Querier，就能跨集群看服务 QPS 和历史趋势。

## 常见追问

### 追问 1：Querier 会直接读对象存储吗？

通常 Querier 通过 Store Gateway 查询对象存储中的 block，通过 Sidecar 查询 Prometheus 近期数据。

### 追问 2：Compactor 为什么重要？

它负责合并 block、降采样和保留策略，失败会影响存储成本和长周期查询性能。

### 追问 3：Thanos 是否替代 Prometheus？

不替代。Prometheus 仍负责采集和本地规则，Thanos 扩展长期存储、全局查询和去重。

## 易错点

- 把 Thanos 当成单一进程。
- 对象存储权限和生命周期不设计。
- Compactor 多副本运行导致 block 冲突风险。

## 相关命令 / 配置 / 示例

```bash
thanos sidecar --prometheus.url=http://localhost:9090 --objstore.config-file=bucket.yml
thanos query --endpoint=sidecar:10901 --endpoint=store:10901
thanos compact --objstore.config-file=bucket.yml
```
