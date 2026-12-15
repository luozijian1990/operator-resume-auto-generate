# Prometheus 本地 TSDB 的写入、Block、WAL 和保留机制是什么？

# 题目：Prometheus 本地 TSDB 的写入、Block、WAL 和保留机制是什么？

## 面试官考察点

- 是否理解 Prometheus 本地 TSDB 由 head、WAL、block、index、chunks 组成。
- 是否能说明保留策略按时间/大小控制本地数据。
- 是否知道本地 TSDB 适合近期查询，不等于长期数据仓库。

## 回答思路

1. 先讲样本写入 head 和 WAL。
2. 再讲 block 形成、压缩和索引。
3. 最后说明 retention、磁盘和恢复。

## 标准答案

Prometheus 抓取样本后先写入内存 head，并追加到 WAL。WAL 用于崩溃恢复，避免 head 中尚未落盘成 block 的数据丢失。随着时间推移，head 中的数据会切成不可变 block，block 内包含 chunks、index、tombstones 和元数据，后台 compaction 会把小 block 合并成更大时间范围的 block。

本地保留由 `--storage.tsdb.retention.time` 和 `--storage.tsdb.retention.size` 控制，到期或超过大小后删除旧 block。TSDB 查询近期数据性能好、部署简单，但单机磁盘、内存和索引会受 series 数、样本频率、保留时间影响。生产要监控 head series、WAL fsync、block compaction、磁盘剩余和查询延迟。

## 简短回答

Prometheus 样本先写 head 和 WAL，再周期性生成 block，后台 compaction 合并 block；保留策略按时间或大小清理旧数据。本地 TSDB 适合近期指标查询和规则计算。

## 实战场景

Prometheus 重启后会重放 WAL 恢复最近样本；如果磁盘快满，旧 block 会按 retention 清理，但 WAL 和 head 压力仍可能导致故障。

## 常见追问

### 追问 1：WAL 可以直接删吗？

不能随意删。WAL 用于恢复尚未压成 block 的数据，删除可能丢失近期样本；应先确认停机和备份策略。

### 追问 2：retention.time 和 retention.size 同时设置怎么生效？

通常任一条件达到都会触发清理，因此实际保留可能短于设置时间。

### 追问 3：TSDB 最怕什么？

高基数 series、过短 scrape interval、磁盘 I/O 问题、过长本地保留和昂贵查询。

## 易错点

- 把 Prometheus 本地存储当无限扩展数据库。
- 只看磁盘容量，不看 head series 和 WAL。
- 随意删除 data 目录内文件。

## 相关命令 / 配置 / 示例

```bash
prometheus_tsdb_head_series
prometheus_tsdb_wal_fsync_duration_seconds
prometheus_tsdb_compactions_total
prometheus --storage.tsdb.retention.time=15d --storage.tsdb.retention.size=200GB
```
