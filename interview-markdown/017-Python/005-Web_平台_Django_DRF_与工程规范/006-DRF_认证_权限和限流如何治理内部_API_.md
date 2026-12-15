# DRF 认证、权限和限流如何治理内部 API？

# 题目：DRF 认证、权限和限流如何治理内部 API？

## 面试官考察点

- 是否能区分认证、权限和限流的职责。
- 是否知道 DRF Authentication、Permission、Throttle 的扩展点。
- 是否能结合内部平台的用户、业务线和脚本调用场景。

## 回答思路

1. 先定义认证、权限和限流。
2. 再说明 DRF 对应组件和执行位置。
3. 最后给出 token、RBAC、审计和限流策略。

## 标准答案

认证回答“你是谁”，权限回答“你能做什么”，限流回答“你能做多频繁”。DRF 中 Authentication 解析用户或服务身份，Permission 根据用户、对象或业务线判断访问权，Throttle 根据用户、IP、接口或 scope 限制请求频率。

内部运维平台不能因为“内网”就裸奔。脚本调用可使用服务账号和 token，敏感操作要按业务线、角色和环境做权限判断，所有变更 API 要记录操作者、来源 IP、request id、对象和参数摘要。限流策略要覆盖普通查询、批量导出、任务提交和失败重试，避免误调用拖垮平台。

## 简短回答

认证识别身份，权限判断动作边界，限流控制访问频率。DRF 用 Authentication、Permission、Throttle 组合治理内部 API。

## 实战场景

发布接口要求用户已登录且拥有业务线发布权限，同一用户每分钟只能创建有限任务，并记录审计日志。

## 常见追问

### 追问 1：认证成功就等于有权限吗？

不是。认证只确认身份，权限还要根据角色、对象和动作判断。

### 追问 2：限流 key 怎么设计？

可按用户、服务账号、IP、接口 scope 或业务线组合设计。

### 追问 3：服务账号 token 怎么管理？

使用密钥管理或配置中心，定期轮换，最小权限，审计调用来源。

## 易错点

- 只做登录认证，不做对象级权限。
- 内部脚本共享一个超级 token。
- 没有限流和审计，误调用无法追踪。

## 相关命令 / 配置 / 示例

```python
class IsBizOwner(permissions.BasePermission):
                        def has_object_permission(self, request, view, obj):
                            return obj.biz_id in request.user.biz_ids
```
