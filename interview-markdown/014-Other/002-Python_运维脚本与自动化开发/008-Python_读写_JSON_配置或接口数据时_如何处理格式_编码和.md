# Python 读写 JSON 配置或接口数据时，如何处理格式、编码和兼容性？

# 题目：Python 读写 JSON 配置或接口数据时，如何处理格式、编码和兼容性？

## 面试官考察点

- 是否掌握 `json.load`、`json.loads`、`json.dump`、`json.dumps`。
- 是否能处理编码、格式错误、字段缺失和默认值。
- 是否知道配置文件写入要避免半写和敏感信息泄露。

## 回答思路

1. 先区分从文件和字符串读写 JSON。
2. 再处理异常、字段校验、缩进和中文编码。
3. 最后补充原子写入、版本兼容和配置安全。

## 标准答案

Python 处理 JSON 常用 `json.load(file)` 从文件读，`json.loads(str)` 从字符串读，写文件用 `json.dump(obj, file, ensure_ascii=False, indent=2)`，写字符串用 `json.dumps`。运维场景里 JSON 常用于配置、接口响应、资产清单和任务结果，所以不能只解析成功就结束，还要校验字段、类型、默认值和数据版本。

异常方面，文件不存在、权限不足、编码错误和 `json.JSONDecodeError` 要分别处理。接口返回的 JSON 要先确认 HTTP 状态码和 Content-Type，再解析。配置文件更新要避免半写：先写临时文件，flush/fsync 后原子替换，必要时保留备份。

兼容性上，字段新增要向后兼容，删除字段要有迁移策略；敏感字段如 token、密码不应写入明文配置或日志。大 JSON 文件要注意内存，如果是日志流或超大数据，考虑 NDJSON、流式解析或数据库。

## 简短回答

用 `json.load/dump` 处理文件，`loads/dumps` 处理字符串。生产要指定编码、捕获解析异常、校验字段，写配置时用临时文件原子替换并避免泄露敏感信息。

## 实战场景

自动发布脚本读取 JSON 服务清单，某次人工编辑多了尾逗号导致发布中断。脚本增加 JSON 解析错误行列提示、schema 校验和预检查步骤后，错误能在发布前发现。

## 常见追问

### 追问 1：`ensure_ascii=False` 有什么用？

写出中文等非 ASCII 字符时保持可读，不转成 `\u` 序列。

### 追问 2：为什么写配置要原子替换？

防止进程崩溃或磁盘异常导致读到半截配置。

### 追问 3：JSON 适合保存超大日志吗？

单个巨大 JSON 不适合流式处理，日志更常用 NDJSON 或专门存储。

## 易错点

- 不捕获 `JSONDecodeError`。
- 更新配置时直接覆盖原文件。
- 不校验字段，导致后续 KeyError。

## 相关命令 / 配置 / 示例

```python
import json
from pathlib import Path

path = Path("config.json")
with path.open("r", encoding="utf-8") as f:
    cfg = json.load(f)

required = ["service", "env"]
missing = [k for k in required if k not in cfg]
if missing:
    raise ValueError(f"missing fields: {missing}")
```
