# Grafana 默认配置和自定义配置如何生效，容器化部署要注意什么？

# 题目：Grafana 默认配置和自定义配置如何生效，容器化部署要注意什么？

## 面试官考察点

- 是否知道 defaults.ini 是默认值，不应直接修改。
- 是否能说明 grafana.ini、环境变量、命令行和 provisioning 的覆盖关系。
- 是否能处理容器/Kubernetes 中的配置、Secret 和持久化。

## 回答思路

1. 先说明配置层级。
2. 再列常见自定义项。
3. 最后补充容器和 GitOps 管理。

## 标准答案

Grafana 的 `defaults.ini` 提供默认配置，生产不应直接修改；自定义通常写 `grafana.ini` 或通过环境变量 `GF_<SECTION>_<KEY>` 覆盖。数据源、dashboard、alerting、contact point 等还可以通过 provisioning 文件声明式管理。容器镜像中配置路径、环境变量和挂载文件会共同决定最终配置。

常见自定义包括 server/root_url、database、security、auth、smtp、log、paths、plugins、feature toggles。Kubernetes 中建议用 ConfigMap 管理非敏感配置，用 Secret 管理密码、OAuth client secret、数据源凭据，并保证 dashboards/provisioning 持久化或由 GitOps 重建。修改后要确认是否需要重启 Grafana。

## 简短回答

`defaults.ini` 是默认值，不直接改；生产用 `grafana.ini`、环境变量和 provisioning 覆盖配置。容器化场景用 ConfigMap/Secret/GitOps 管理配置、数据源和大盘。

## 实战场景

把 Grafana 接入公司 SSO 时，通过 Secret 注入 OAuth client secret，通过 grafana.ini 配置 root_url 和 auth.generic_oauth。

## 常见追问

### 追问 1：环境变量优先级如何表达？

Grafana 支持 `GF_SECTION_KEY` 形式覆盖配置，例如 `GF_SERVER_ROOT_URL`。实际优先级要以部署方式和启动参数为准。

### 追问 2：为什么不改 defaults.ini？

升级会被覆盖，也不利于审计和差异管理。

### 追问 3：Dashboard provisioning 和手工导入冲突怎么办？

GitOps 管理的大盘应明确 ownership，避免 UI 手工修改后被下次同步覆盖。

## 易错点

- 直接改 defaults.ini。
- 把密码写进 ConfigMap 或 Git 仓库。
- 容器重启后丢失手工导入大盘。

## 相关命令 / 配置 / 示例

```ini
GF_SERVER_ROOT_URL=https://grafana.example.com/
GF_SECURITY_ADMIN_USER=admin
GF_AUTH_ANONYMOUS_ENABLED=false

[auth.generic_oauth]
enabled = true
```
