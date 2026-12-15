# Grafana 仪表板如何导入，Dashboard JSON 中哪些字段需要关注？

# 题目：Grafana 仪表板如何导入，Dashboard JSON 中哪些字段需要关注？

## 面试官考察点

- 是否知道 dashboard 可通过 UI、JSON、API、provisioning 或 Terraform 导入。
- 是否能说明 uid、title、panels、templating、datasource、folder 等关键字段。
- 是否理解跨环境迁移时数据源映射和变量适配。

## 回答思路

1. 先列导入方式。
2. 再讲 JSON 模型核心字段。
3. 最后说明可移植性和版本治理。

## 标准答案

Grafana dashboard 可以在 UI 中粘贴 JSON、通过 dashboard ID 导入、调用 HTTP API、provisioning 文件或 Terraform/Grafonnet/Grafana Operator 管理。Dashboard JSON 描述了 title、uid、schemaVersion、tags、templating variables、panels、targets、datasource、fieldConfig、time range、links 等内容。

跨环境迁移最容易出问题的是数据源 UID 不一致、变量查询不匹配、插件缺失、folder 权限和 dashboard uid 冲突。生产推荐 dashboard-as-code，把 JSON 或生成源纳入 Git，使用 provisioning 或 API 发布，避免多人在 UI 中改出不可追踪的差异。

## 简短回答

Grafana dashboard 可用 UI、JSON、API、provisioning 或 Terraform 导入。JSON 中要关注 uid、panels、targets、datasource、variables、folder、links 和插件依赖，跨环境要做数据源映射。

## 实战场景

从社区导入 node_exporter 大盘后，需要把数据源映射到本地 Prometheus，并检查 `$job`、`$instance` 变量是否匹配自己的标签规范。

## 常见追问

### 追问 1：uid 和 id 有什么区别？

uid 是跨实例更稳定的 dashboard 标识，id 是实例数据库内的数字 ID，迁移时通常关注 uid。

### 追问 2：为什么导入后面板报数据源不存在？

JSON 里引用的数据源名称或 UID 与当前 Grafana 不一致，需要导入时映射或修改。

### 追问 3：如何避免手工修改丢失？

用 provisioning/Terraform/GitOps 管理 dashboard，明确 UI 是否允许编辑。

## 易错点

- 直接导入社区大盘不检查变量和单位。
- 跨环境复制时保留错误 datasource UID。
- 多人 UI 手改，没有版本控制。

## 相关命令 / 配置 / 示例

```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -X POST https://grafana.example.com/api/dashboards/db \
  -d @dashboard.json
```
