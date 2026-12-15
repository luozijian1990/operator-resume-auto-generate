# Jenkins 用户权限、RBAC 和凭据隔离应该如何设计？

# 题目：Jenkins 用户权限、RBAC 和凭据隔离应该如何设计？

## 面试官考察点

- 是否能区分认证和授权：谁登录、能做什么。
- 是否知道 Matrix Authorization、Role Strategy、Folder 权限和凭据权限的关系。
- 是否能按团队、项目、环境和发布动作做最小权限设计。

## 回答思路

1. 先说明认证来源：内置用户、LDAP/AD、OIDC、SAML、GitLab/GitHub SSO。
2. 再说明授权模型：Matrix 或 Role Strategy，结合 Folder、Job、Node 和 Credentials。
3. 最后补充管理员权限、脚本控制台、匿名访问、审计和临时权限回收。

## 标准答案

Jenkins 权限治理要先分清认证和授权。认证解决“你是谁”，可以使用 Jenkins 内置用户，也可以接 LDAP、AD、OIDC、SAML、GitLab/GitHub SSO。授权解决“你能做什么”，常用 Matrix Authorization 或 Role Strategy Plugin 来授予读取、构建、配置、凭据、节点和管理权限。

生产推荐按团队和项目组织 Folder，再把权限绑定到用户组而不是个人。开发可以拥有自己项目的 Job read/build、查看日志和重跑构建权限；修改 Job 配置、管理凭据和发布生产需要更高权限或审批；Jenkins 管理员、脚本控制台、插件安装和系统配置权限必须严格限制。Folder 级 Credentials 和权限配合使用，避免 A 项目读取 B 项目的 token。

还要控制匿名访问、CSRF、防止普通用户执行危险脚本、限制 Agent 和节点配置权限。权限变更要走审批，离职、转岗和临时发布权限要及时回收。审计时重点看谁能修改 Jenkinsfile、谁能引用生产凭据、谁能配置 Job、谁有脚本控制台和管理员权限。

## 简短回答

认证确定用户身份，授权决定权限。Jenkins 可接 LDAP/OIDC/SAML，授权用 Matrix 或 Role Strategy，按 Folder、团队、项目和环境做最小权限。凭据按 Folder/Domain 隔离，生产发布和管理员权限严格控制并保留审计。

## 实战场景

开发团队需要自助触发测试环境构建，但不能发布生产。设计为开发组有项目 Folder 的 read/build 权限和测试凭据引用权限；生产发布 Job 位于 prod Folder，只允许发布组触发，且需要审批。

## 常见追问

### 追问 1：Matrix 和 Role Strategy 有什么区别？

Matrix 更像权限矩阵，直接给用户或组配置权限；Role Strategy 可以定义全局、项目、节点等角色，并用模式匹配 Job，适合多团队多项目。

### 追问 2：为什么凭据权限比 Job 权限更敏感？

因为能读取或使用凭据就可能访问 Git、镜像仓库、Kubernetes、云资源或生产系统。Job 权限和凭据权限必须一起看。

### 追问 3：临时发布权限怎么处理？

用临时组、审批、限时凭据或发布流水线参数控制，发布完成后回收，不应长期授予管理员权限。

## 易错点

- 所有人都是 admin。
- 匿名访问、脚本控制台或 Job 配置权限未限制。
- 全局凭据被所有 Job 复用，Folder 隔离形同虚设。

## 相关命令 / 配置 / 示例

```text
推荐权限层次：
认证源 -> 用户组 -> Folder 权限 -> Job 权限 -> Credentials 权限 -> 发布审批 -> 审计
```

```groovy
// Jenkinsfile 中只引用本 Folder 授权的凭据
withCredentials([usernamePassword(
  credentialsId: 'harbor-staging',
  usernameVariable: 'REG_USER',
  passwordVariable: 'REG_PASS'
)]) {
  sh '''
    set +x
    echo "$REG_PASS" | docker login harbor.example.com -u "$REG_USER" --password-stdin
  '''
}
```
