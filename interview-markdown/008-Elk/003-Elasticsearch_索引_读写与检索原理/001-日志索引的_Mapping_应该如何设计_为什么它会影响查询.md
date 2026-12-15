# 日志索引的 Mapping 应该如何设计，为什么它会影响查询和聚合？

# 题目：日志索引的 Mapping 应该如何设计，为什么它会影响查询和聚合？

## 面试官考察点

- 是否理解 Mapping 决定字段类型、分词、索引和 doc values。
- 是否能把 text、keyword、date、numeric、object/nested 放到日志字段里选择。
- 是否知道 Mapping 错误通常需要新索引和 reindex 修复。

## 回答思路

1. 先定义 Mapping 是字段结构和检索行为的元数据。
2. 再按日志字段说明类型选择和查询影响。
3. 最后说明动态映射、字段爆炸和变更限制。

## 标准答案

Mapping 是 ES 对索引字段的定义，决定字段类型、是否建倒排索引、是否可排序聚合、是否启用 doc values、使用什么 analyzer 和日期格式。日志平台里，`message` 通常用 `text` 做全文搜索，`service.name`、`host.name`、`trace_id`、`status.keyword` 用 `keyword` 做精确过滤和 terms 聚合，`@timestamp` 用 `date`，耗时、状态码、字节数用 numeric。

Mapping 直接影响运维质量。把 `request_time` 动态识别成 keyword，会让范围查询和排序不准确；把高基数字段全部设成可聚合，会增加磁盘和查询成本；对 `text` 字段做聚合可能触发 fielddata 占用 heap。日志字段来源复杂，生产应通过 index template、component template 或 data stream 模板提前约束关键字段，避免动态字段无限增长。

已有字段类型通常不能原地从 keyword 改成 long，也不能随意修改 analyzer。修复路径一般是创建新模板和新索引，通过 reindex 或让新数据进入新索引，再切换 Kibana Data View 或 alias。面试回答要体现“字段规范先于接入”，而不是等日志写坏后再补救。

## 简短回答

Mapping 决定日志字段怎么存、怎么查、能不能聚合排序。message 用 text，服务名、trace_id 用 keyword，时间用 date，耗时用数值。Mapping 错了通常要新建索引或 reindex。

## 实战场景

Kibana 不能按 `cost_ms` 做范围筛选，排查发现动态映射成 keyword。修复时先在 Logstash 转成数值，再更新模板，创建新索引并让后续日志按新 Mapping 写入。

## 常见追问

### 追问 1：text 和 keyword 的核心区别是什么？

text 会分词，适合全文检索；keyword 不分词，适合精确匹配、terms 聚合、排序和 join-like 过滤。

### 追问 2：Mapping explosion 是什么？

动态字段大量增加导致 Mapping 元数据膨胀、cluster state 变大、heap 和查询成本上升，常见于把 URL 参数或 JSON 动态键当字段。

### 追问 3：字段类型能不能直接改？

多数不能。已有 segment 已按旧类型建立索引，通常要新索引加 reindex 或让新数据写入新模板生成的索引。

## 易错点

- 完全依赖 dynamic mapping，导致时间、数字和状态码类型不可控。
- 对 text 字段做排序聚合，引发 fielddata 和 heap 风险。
- 忽略模板优先级，导致新索引没有套用预期 Mapping。

## 相关命令 / 配置 / 示例

```bash
GET /logs-app-*/_mapping
GET /logs-app-*/_field_caps?fields=@timestamp,service.name,cost_ms,message
GET /_index_template/logs-app-template
```

```json
{
  "mappings": {
    "properties": {
      "@timestamp": { "type": "date" },
      "service.name": { "type": "keyword" },
      "cost_ms": { "type": "long" },
      "message": { "type": "text" }
    }
  }
}
```
