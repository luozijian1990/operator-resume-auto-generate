# Azure Storage Account 和 Blob 静态网站托管如何设计与治理？

# 题目：Azure Storage Account 和 Blob 静态网站托管如何设计与治理？

## 面试官考察点

- 是否理解 Azure Storage Account 的服务类型、冗余、访问层和安全配置。
- 是否能说明 Blob 静态网站 `$web` 容器、索引页、错误页、CDN 和自定义域名。
- 是否关注公开访问、生命周期、版本、加密、成本和审计。

## 回答思路

1. 先说明 Storage Account 是 Blob、File、Queue、Table 等服务的账户边界。
2. 再讲静态网站托管如何使用 `$web` 容器提供前端资源。
3. 最后补充生产治理：访问控制、冗余、生命周期、CDN、HTTPS 和成本。

## 标准答案

Azure Storage Account 是多个存储服务的管理边界，常见包括 Blob、Files、Queues 和 Tables。设计时要选择账户类型、区域、冗余策略、访问层、网络访问和加密配置。Blob 适合对象数据，例如图片、备份、日志、构建产物和前端静态资源；访问层可按热、冷、归档降低成本；冗余可根据 RTO/RPO 选择 LRS、ZRS、GRS 或 GZRS。

Blob 静态网站托管通过开启 static website 功能，把特殊 `$web` 容器作为站点根目录，配置 `index.html` 和错误页，上传 HTML、CSS、JS、图片等文件后由存储端点提供访问。它适合 React、Vue 构建产物、文档站和简单静态页面，不支持服务端逻辑。生产一般配合 Azure CDN 或 Front Door 提供 HTTPS、自定义域名、缓存、WAF 和全球加速。

治理重点是公开访问和生命周期。静态网站需要公开读取，但不应把整个存储账户随意开放；管理操作要用 RBAC、SAS 最小权限或托管身份，禁止长期账户密钥散落在脚本里。应启用版本控制、软删除、日志、诊断设置和生命周期规则，把旧版本或历史资源转到冷层或删除。SPA 路由还要处理 404 回退到 index 的方案，避免刷新子路径失败。

## 简短回答

Storage Account 是 Azure Blob、File、Queue、Table 的账户和安全边界。Blob 静态网站通过启用 static website，把前端文件上传到 `$web` 容器，并配置首页和错误页。生产要关注冗余、访问层、公开读取范围、CDN/Front Door、HTTPS、自定义域、生命周期、软删除、版本和日志审计。

## 实战场景

团队把 Vue 管理后台部署为静态网站。CI 构建后上传 `dist/` 到 `$web` 容器，Front Door 绑定自定义域和 HTTPS，并设置缓存规则。存储账户禁用不必要的公共容器，只有静态站点端点公开；旧构建保留 7 天，异常时可回滚到上一版资源。

## 常见追问

### 追问 1：静态网站托管是否支持后端接口？

不支持服务端逻辑，只提供静态文件读取。后端 API 需要 App Service、Functions、AKS 或其他服务，前端通过 API 地址访问。

### 追问 2：SAS、账户密钥和 RBAC 如何选择？

长期自动化优先使用托管身份和 RBAC；临时委托可用短期 SAS；账户密钥权限太大，应严格限制使用和轮换。

### 追问 3：如何控制 Blob 存储成本？

按访问频率选择热/冷/归档层，启用生命周期规则清理旧版本和日志，合理设置 CDN 缓存，监控容量、请求量、出站流量和事务费用。

## 易错点

- 为了静态网站读取，把整个存储账户或无关容器公开。
- 不配置 CDN/HTTPS，自定义域访问体验和安全性差。
- 没有软删除和版本保留，误删静态资源后难以恢复。

## 相关命令 / 配置 / 示例

```bash
az storage blob service-properties update --account-name mystorage --static-website --index-document index.html --404-document error.html
az storage blob upload-batch --account-name mystorage --destination '$web' --source ./dist --overwrite
az storage account management-policy show --account-name mystorage --resource-group prod-rg
az storage blob list --account-name mystorage --container-name '$web' --output table
```
