# Nginx、Apache 和 Tomcat 在架构选型上怎么区分？

# 题目：Nginx、Apache 和 Tomcat 在架构选型上怎么区分？

## 面试官考察点

- 是否能准确说明“Nginx 与 Apache、Tomcat 的选型差异”的生产定位，而不是只背概念。
- 是否能落到关键配置、请求链路和排障证据：Nginx 使用事件驱动、异步非阻塞 worker，静态文件和反向代理连接成本低。
- 是否能说清风险边界和验证方式：常见组合是 Nginx 在前做 TLS、压缩、缓存和代理，Tomcat/Apache/PHP-FPM 在后处理动态请求。

## 回答思路

1. 先分别定义三者的定位：入口层 / 通用 Web Server / Servlet 容器。
2. 从并发模型、连接成本和动态内容处理三个维度对比差异。
3. 给出典型组合方案（Nginx 前置 + 后方容器），并说明迁移时的验证要点。

## 标准答案

三者不是简单的谁替代谁。Nginx 偏入口层和高并发连接处理，Apache 是传统通用 Web Server，Tomcat 是 Java Servlet 容器。选型时要看请求类型、并发连接数、模块生态、动态内容处理方式和团队已有栈。

生产环境回答时要把这个问题拆成几个可验证的点：

1. Nginx 使用事件驱动、异步非阻塞 worker，静态文件和反向代理连接成本低。
2. Apache 常见 MPM 是多进程或多线程模型，`.htaccess` 和模块生态灵活，但高并发长连接下资源占用更高。
3. Tomcat 主要运行 Java Web 应用，负责 Servlet、Spring MVC 等业务逻辑，不应直接暴露为公网唯一入口。
4. 常见组合是 Nginx 在前做 TLS、压缩、缓存和代理，Tomcat/Apache/PHP-FPM 在后处理动态请求。

落地变更时不要直接改完就切流。先用 `nginx -t` 或 `nginx -T` 确认实际加载配置，再平滑 reload，随后观察 access log、error log、状态码、上游耗时和业务探活；如果涉及入口策略、证书、缓存、限流或 upstream，必须准备快速回滚路径。

## 简短回答

三者不是简单的谁替代谁。Nginx 偏入口层和高并发连接处理，Apache 是传统通用 Web Server，Tomcat 是 Java Servlet 容器。选型时要看请求类型、并发连接数、模块生态、动态内容处理方式和团队已有栈。 核心是能说清配置位置、默认行为、生产风险和验证命令。

## 实战场景

老系统从 Apache + mod_php 迁到 Nginx + PHP-FPM 或 Nginx + Tomcat 时，先确认重写规则、静态文件路径、真实 IP、上传限制和错误页行为是否一致，再灰度切流。

## 常见追问

### 追问 1：为什么 Nginx 高并发通常优于 Apache prefork？

Nginx 一个 worker 可用事件循环处理大量连接，prefork 每连接进程模型在内存和上下文切换上更重。

### 追问 2：Tomcat 前面为什么还要放 Nginx？

统一做公网入口、TLS、静态资源、限流、日志、负载均衡和故障隔离。

### 追问 3：Apache 的优势还在哪里？

历史模块、`.htaccess`、某些传统 PHP/CMS 生态和复杂目录级重写场景仍有优势。

## 易错点

- 把 Tomcat 当普通静态 Web Server 对比，忽略 Servlet 容器定位。
- 只说 Nginx 性能高，不说明事件模型和连接成本。
- 迁移时照搬 Apache rewrite 语法，忽略 Nginx 的 location/rewrite 上下文差异。

## 相关命令 / 配置 / 示例

```nginx
server {
    listen 443 ssl http2;
    server_name app.example.com;

    location /static/ { root /data/www; expires 30d; }
    location / { proxy_pass http://tomcat_pool; }
}
```
