# Django CSRF 防护原理和 API 边界怎么讲？

# 题目：Django CSRF 防护原理和 API 边界怎么讲？

## 面试官考察点

- 是否理解 CSRF 是利用用户登录态发起非预期请求。
- 是否知道 Django 通过 token、Cookie 和中间件校验。
- 是否能区分浏览器表单、前后端分离和 token API 场景。

## 回答思路

1. 先定义 CSRF 攻击条件。
2. 再说明 Django token 校验流程。
3. 最后补充 SameSite、Referer、API 认证和豁免风险。

## 标准答案

CSRF 是攻击者诱导已登录用户的浏览器向目标站点发送请求，利用浏览器自动携带 Cookie 的特性执行非预期操作。Django 通过 CSRF 中间件给可信页面下发 token，提交 POST/PUT/PATCH/DELETE 等请求时校验表单或请求头中的 token 是否匹配。

运维平台中变更、发布、删除资源等页面必须启用 CSRF。前后端分离场景通常通过 Cookie + `X-CSRFToken` 头传递；纯 token/Bearer API 不依赖浏览器 Cookie 时，CSRF 风险不同，但仍要做好认证、权限和 CORS。不要为了调通接口大面积 `csrf_exempt`。

## 简短回答

CSRF 利用浏览器自动带 Cookie 发起非预期请求。Django 通过 CSRF token 校验保护非安全方法，不能随意豁免变更接口。

## 实战场景

发布平台的回滚按钮是 POST 请求，必须带 CSRF token，避免用户打开恶意页面后被诱导触发回滚。

## 常见追问

### 追问 1：GET 请求需要 CSRF 吗？

GET 应设计为只读无副作用，通常不做 CSRF 校验；有副作用是接口设计问题。

### 追问 2：前后端分离怎么传 CSRF token？

从 Cookie 或接口获取 token，再在 `X-CSRFToken` 头中提交。

### 追问 3：Bearer Token API 有 CSRF 吗？

如果 token 不由浏览器自动携带，CSRF 风险较低，但仍要防 XSS、权限和 CORS 问题。

## 易错点

- 为了方便调试禁用所有 CSRF。
- 让 GET 接口执行变更操作。
- 把 CSRF 和 XSS 混为一谈。

## 相关命令 / 配置 / 示例

```javascript
// fetch 示例
                    fetch("/api/releases/1/rollback/", {
                      method: "POST",
                      headers: {"X-CSRFToken": csrfToken}
                    })
```
