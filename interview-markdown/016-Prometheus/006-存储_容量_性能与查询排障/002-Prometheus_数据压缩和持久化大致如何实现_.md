# Prometheus 数据压缩和持久化大致如何实现？

# 题目：Prometheus 数据压缩和持久化大致如何实现？

## 面试官考察点

- 是否知道 WAL、head chunks、block compaction 和 chunk 编码的作用。
- 是否能说明压缩降低磁盘但不能解决高基数根因。
- 是否理解删除、tombstone、compaction 和查询性能的关系。

## 回答思路

1. 先说明写入持久化路径。
2. 再讲 chunk/block 压缩和 compaction。
3. 最后说明容量治理边界。

## 标准答案

Prometheus 持久化不是每个样本立即写成最终文件，而是先写 WAL 和内存 head chunks，之后切成 block。样本在 chunks 中使用适合时间序列的编码压缩，block 内还有倒排索引用于按标签查询。Compaction 会把较小时间范围的 block 合并，清理 tombstone 标记的数据，并优化读取效率。

压缩能降低磁盘使用，但高基数标签会放大 series 数和索引，压缩无法根治。删除 series 通常先写 tombstone，等 compaction 后才真正释放部分空间。生产上要把压缩、保留、采样频率、metric_relabel 和指标规范一起考虑，避免只依赖存储层兜底。

## 简短回答

Prometheus 通过 WAL 保证崩溃恢复，通过 chunks/block 存储和压缩样本，通过 compaction 合并 block 和清理 tombstone。压缩降低成本，但高基数仍要从标签和采集源治理。

## 实战场景

一次发布把 user_id 加到请求指标标签后，磁盘和内存暴涨。即使 TSDB 有压缩，索引和 series 数也会爆炸，必须回滚指标并清理旧 series。

## 常见追问

### 追问 1：删除指标后磁盘为什么没马上下降？

删除通常写 tombstone，空间要等 compaction 后才可能释放，且 WAL/head 中数据仍需按生命周期处理。

### 追问 2：压缩能否解决高基数？

不能。高基数主要增加 series、索引和内存，压缩只能降低部分样本存储成本。

### 追问 3：Compaction 失败会有什么影响？

旧 block 无法合并，磁盘和查询效率可能变差，严重时影响写入和保留清理。

## 易错点

- 认为压缩后就可以随意增加标签。
- 删除 series 后马上期待磁盘释放。
- 忽略 compaction 失败和 WAL 膨胀告警。

## 相关命令 / 配置 / 示例

```bash
prometheus_tsdb_compactions_failed_total
prometheus_tsdb_head_chunks
prometheus_tsdb_storage_blocks_bytes
promtool tsdb analyze /var/lib/prometheus
```
