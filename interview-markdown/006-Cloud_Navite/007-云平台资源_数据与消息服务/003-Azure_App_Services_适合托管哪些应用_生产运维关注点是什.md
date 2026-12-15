# Azure App Services 适合托管哪些应用，生产运维关注点是什么？

# 题目：Azure App Services 适合托管哪些应用，生产运维关注点是什么？

## 面试官考察点

- 是否理解 App Service 是托管 Web/API/PaaS 平台，而不是 VM 或 AKS。
- 是否能说明运行时、部署槽、自动伸缩、身份、网络和观测能力。
- 是否能判断哪些场景适合 App Service，哪些应转向 VM/AKS/Functions。

## 回答思路

1. 先定位 App Service：托管应用运行环境，平台负责底层 OS 和负载均衡。
2. 再说明生产能力：多语言、部署槽、自动伸缩、托管身份、监控和网络集成。
3. 最后给出选型边界和运维注意点。

## 标准答案

Azure App Service 适合托管标准 Web 应用、REST API、后台 WebJob、企业内部系统和一些自定义容器应用。它是 PaaS，平台负责底层虚拟机、OS 补丁、负载均衡和运行时基础能力，团队主要管理代码、配置、运行时版本、扩缩容策略、身份权限、网络访问和应用监控。

生产运维重点包括部署和回滚、弹性、配置、安全和可观测性。部署槽可以做蓝绿发布或预热，先把新版本部署到 staging slot，验证健康后 swap 到 production；自动伸缩可基于 CPU、内存、请求量或计划规则调整实例数；配置和连接串应使用 App Settings、Key Vault 引用和托管身份，避免明文密钥。网络上要关注 VNet Integration、Private Endpoint、访问限制和出站固定 IP 需求。

App Service 适合控制需求不强、希望快速上线和降低平台运维成本的应用。如果需要自定义内核参数、DaemonSet、复杂 sidecar、服务网格、GPU、特殊网络插件或大量微服务拓扑，AKS/GKE 类 Kubernetes 更合适；如果是事件驱动短任务，Functions 更轻。App Service 运维仍需要监控请求失败率、响应时间、实例健康、依赖失败、部署槽状态和成本。

## 简短回答

App Service 是托管 Web/API 平台，适合标准业务系统、API 和中小型服务。它支持多语言、自定义容器、部署槽、自动伸缩、托管身份、Application Insights 和网络集成。生产要关注 slot 发布回滚、配置和密钥、伸缩规则、VNet/Private Endpoint、访问限制、日志指标和成本边界。

## 实战场景

一个 Spring Boot 内部 API 部署到 App Service。发布时先部署到 staging slot，接入 Key Vault 获取数据库密码，Application Insights 验证请求和依赖健康，再执行 slot swap。若 production 错误率升高，快速 swap 回旧 slot，并用依赖调用和异常日志定位问题。

## 常见追问

### 追问 1：部署槽有什么价值？

部署槽允许新版本在独立 slot 预热和验证，切换流量时通过 swap 完成，失败可快速换回旧版本，减少冷启动和停机风险。

### 追问 2：App Service 和 AKS 如何选择？

App Service 运维更轻，适合标准 Web/API；AKS 控制权更强，适合复杂微服务、Sidecar、网络治理和自定义运行时，但平台治理成本更高。

### 追问 3：如何安全访问数据库和存储？

优先使用托管身份访问 Azure 资源，密钥放 Key Vault；网络层使用 Private Endpoint 或访问限制，避免数据库暴露公网。

## 易错点

- 把 App Service 当成虚拟机，试图管理底层 OS 和长期本地状态。
- 直接在配置中写数据库密码，不使用 Key Vault 或托管身份。
- 不使用部署槽，生产直接覆盖发布，回滚和预热都困难。

## 相关命令 / 配置 / 示例

```bash
az webapp deployment slot list --resource-group prod-rg --name order-api
az webapp deployment slot swap --resource-group prod-rg --name order-api --slot staging --target-slot production
az webapp identity assign --resource-group prod-rg --name order-api
az webapp log tail --resource-group prod-rg --name order-api
```
