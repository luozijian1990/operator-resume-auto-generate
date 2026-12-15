# Python Web 框架如何选型，Django MVT 架构怎么讲？

# 题目：Python Web 框架如何选型，Django MVT 架构怎么讲？

## 面试官考察点

- 是否能比较 Flask、FastAPI、Django 的适用场景。
- 是否理解 Django MVT 中 Model、View、Template 的职责。
- 是否能结合内部运维平台而不是泛泛讲 Web。

## 回答思路

1. 先按项目规模和团队能力选框架。
2. 再解释 Django MVT 分层。
3. 最后说明内部平台的认证、权限、任务和审计需求。

## 标准答案

框架选型要看场景：Flask 轻量灵活，适合小服务和自定义度高的 API；FastAPI 类型提示友好、异步支持好，适合现代 API 服务；Django 内置 ORM、Admin、认证、表单、迁移和安全机制，适合中大型内部平台和后台管理系统。

Django 的 MVT 中，Model 负责数据模型和数据库访问，View 负责接收请求、执行业务逻辑并返回响应，Template 负责页面展示。运维平台通常还需要权限、审计、任务队列、API、导入导出和后台管理，Django 的“全家桶”能减少基础设施重复建设，但也要避免把所有逻辑塞进 View。

## 简短回答

小服务可选 Flask/FastAPI，中大型内部平台常选 Django。Django MVT 是 Model 数据、View 业务响应、Template 展示。

## 实战场景

建设发布平台时，Django 提供用户权限、Admin、ORM 和迁移能力，适合快速搭建审批、任务和审计页面。

## 常见追问

### 追问 1：FastAPI 一定比 Django 好吗？

不一定。FastAPI 适合 API 服务，Django 在后台管理、ORM 和内部平台能力上更完整。

### 追问 2：Django View 是 MVC 里的 Controller 吗？

大体承担请求处理和调度职责，但 Django 使用 MVT 术语。

### 追问 3：内部平台最容易漏什么？

权限、审计、操作日志、任务状态和失败重试。

## 易错点

- 只按性能选框架，不看团队和生态。
- 把所有业务逻辑写进 View。
- 忽略认证、权限和审计这些平台基础能力。

## 相关命令 / 配置 / 示例

```text
Django MVT 简化链路
URLConf -> View -> Model/Service -> Template 或 JSON Response
```
