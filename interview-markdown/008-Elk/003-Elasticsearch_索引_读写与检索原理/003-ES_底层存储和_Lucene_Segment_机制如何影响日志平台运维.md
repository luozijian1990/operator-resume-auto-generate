# ES 底层存储和 Lucene Segment 机制如何影响日志平台运维？

# 题目：ES 底层存储和 Lucene Segment 机制如何影响日志平台运维？

## 面试官考察点

- 是否理解 shard 底层是 Lucene index，segment 基本不可变。
- 是否能区分倒排索引、_source、doc values 的用途。
- 是否知道删除不立即释放空间和 merge 的运维影响。

## 回答思路

1. 先说明 index、shard、Lucene segment 的关系。
2. 再讲倒排索引、doc values、_source 和删除更新机制。
3. 最后结合磁盘、merge、force merge 和 Mapping 优化说明实践。

## 标准答案

ES 的一个 shard 底层就是一个 Lucene index。Lucene 把文档写入多个不可变 segment，segment 中包含倒排索引、stored fields、`_source`、doc values、points、norms 等结构。倒排索引用于全文和 term 查询；doc values 是列式磁盘结构，主要服务排序、聚合和脚本；`_source` 保存原始 JSON，便于返回、重放和 reindex，但会占用磁盘。

更新在 Lucene 层通常是旧文档打删除标记、新文档重新写入；删除也只是先标记，磁盘空间要等后台 merge 才能回收。日志平台大量写入会产生很多小 segment，merge 会消耗 CPU、IO 和磁盘临时空间。热写索引上随意 force merge 会明显影响写入，通常只对只读历史索引谨慎执行。

Mapping 会决定存储成本。无用字段如果都建立索引和 doc values，会放大磁盘；高基数字段聚合会增加查询压力；保留 `_source` 有利于排障和重建索引，但也要结合压缩和保留周期评估。运维上要监控 segment count、merge time、store size 和磁盘水位。

## 简短回答

ES shard 底层由 Lucene segment 组成。倒排索引用于搜索，doc values 用于排序聚合，_source 保存原文。segment 不可变，删除要等 merge 释放空间。

## 实战场景

日志索引删除大量历史文档后磁盘没有下降，原因是删除只是打标记。最终改为按 ILM 删除整索引，而不是频繁 delete by query。

## 常见追问

### 追问 1：为什么删除后磁盘不马上下降？

Lucene 只是标记删除，真正释放要等 segment merge；整索引删除通常更快释放空间。

### 追问 2：doc values 和 fielddata 有什么区别？

doc values 是磁盘列式结构，适合 keyword/numeric 聚合排序；fielddata 把 text 字段数据加载到 heap，风险更高。

### 追问 3：force merge 什么时候用？

通常只对不再写入的只读历史索引谨慎使用，避免在热索引上制造 IO 峰值。

## 易错点

- 把 ES 理解成原地更新的关系库。
- 在热写索引上频繁 force merge。
- 用 delete by query 清理大量日志，而不是按索引生命周期删除。

## 相关命令 / 配置 / 示例

```bash
GET /logs-*/_segments
GET /logs-*/_stats/store,segments,merge
GET /_cat/segments/logs-*?v
```
