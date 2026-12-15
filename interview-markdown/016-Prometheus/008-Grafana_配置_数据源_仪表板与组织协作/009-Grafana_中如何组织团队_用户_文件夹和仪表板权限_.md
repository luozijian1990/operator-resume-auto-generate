# Grafana 中如何组织团队、用户、文件夹和仪表板权限？

# 题目：Grafana 中如何组织团队、用户、文件夹和仪表板权限？

## 面试官考察点

- 是否能说明 organization、folder、team、user、role 的关系。
- 是否能设计多团队隔离和共享大盘。
- 是否关注数据源权限、编辑权限和审计。

## 回答思路

1. 先说明组织层级。
2. 再讲团队和文件夹授权。
3. 最后补充数据源和 GitOps 治理。

## 标准答案

Grafana 常用组织方式是按 organization 隔离大范围租户或业务域，按 folder 组织系统、服务、团队或环境大盘，team 用来承载用户组并授权 Viewer/Editor/Admin 权限。Dashboard 放入 folder 后继承或单独配置权限，减少逐个大盘授权成本。

多团队场景中，平台团队维护公共数据源和基础大盘，业务团队拥有各自 folder 的编辑权限，普通用户只读。敏感数据源需要额外权限控制，不能只靠 dashboard 隐藏。生产还要治理命名、标签、UID、版本、审计和离职用户回收。

## 简短回答

Grafana 可用 organization 做大隔离，folder 组织大盘，team 绑定用户组并授权 Viewer/Editor/Admin。多团队要同时治理 dashboard、folder 和 data source 权限。

## 实战场景

支付团队只对 `Payments` folder 有 Editor 权限，对平台基础大盘只有 Viewer；Prometheus 数据源由平台团队统一维护。

## 常见追问

### 追问 1：Organization 和 Folder 怎么选？

需要强租户隔离时用 organization；同一平台内按团队或系统归类通常用 folder。

### 追问 2：只限制 Dashboard 权限够吗？

不一定。用户如果能直接查询数据源，仍可能看到敏感数据，所以数据源权限也要控制。

### 追问 3：团队成员变动怎么管理？

最好接入 SSO/LDAP 组同步，避免手工用户长期残留。

## 易错点

- 所有人共用 Admin 权限。
- 只按大盘隐藏敏感数据，不控制数据源。
- 文件夹和 dashboard 命名混乱，无法维护。

## 相关命令 / 配置 / 示例

```text
Organization: CoreOps
Folder: Payments / Kubernetes / Databases
Team: payments-sre -> Folder Payments: Editor
Data source permissions: Prometheus-prod -> platform + payments-sre
```
