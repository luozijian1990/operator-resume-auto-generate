# 如何统计 Nginx 日志 Top IP 并兼顾大文件性能？

# 题目：如何统计 Nginx 日志 Top IP 并兼顾大文件性能？

## 面试官考察点

- 是否能解析 Nginx access log 的 IP 字段。
- 是否能用 Counter 或堆做 Top N 聚合。
- 是否能处理大文件、坏行、压缩日志和内存上限。

## 回答思路

1. 先说明按行读取和字段解析。
2. 再用 Counter 聚合并排序。
3. 最后补充格式变化、异常记录和大规模优化。

## 标准答案

统计 Top IP 的基本流程是按行读取 access log，解析客户端 IP，使用 `collections.Counter` 计数，最后 `most_common(10)` 输出。对于标准 Nginx combined log，IP 通常是第一列，但生产中可能有代理，真实 IP 可能在 `X-Forwarded-For`，要以实际 log_format 为准。

大文件处理不能 `readlines()`。要按行读取、处理编码错误和坏行，定期输出进度。若唯一 IP 数量巨大，Counter 也会占用大量内存，可以按文件、日期、hash 分片，或把结果落到 SQLite/ClickHouse 后聚合。

## 简短回答

逐行读取日志，按实际 log_format 提取 IP，用 Counter 计数并输出 Top N。大文件要处理坏行、编码和 Counter 内存。

## 实战场景

排查访问突增时，快速统计最近一小时 Top IP，判断是正常爬虫、攻击源还是内网探测。

## 常见追问

### 追问 1：反向代理后第一列 IP 一定是真实客户端吗？

不一定，要看 Nginx log_format 和可信代理链。

### 追问 2：Counter 内存过大怎么办？

分片聚合、外部存储或只维护近似 Top N。

### 追问 3：日志格式变化怎么处理？

把解析函数独立出来，增加格式测试和坏行样例日志。

## 易错点

- 默认第一列永远是真实 IP。
- 一次性读取整个日志文件。
- 坏行直接让任务退出。

## 相关命令 / 配置 / 示例

```python
from collections import Counter

                    def top_ip(path, n=10):
                        c = Counter()
                        with open(path, encoding="utf-8", errors="replace") as f:
                            for line in f:
                                parts = line.split()
                                if parts:
                                    c[parts[0]] += 1
                        return c.most_common(n)
```
