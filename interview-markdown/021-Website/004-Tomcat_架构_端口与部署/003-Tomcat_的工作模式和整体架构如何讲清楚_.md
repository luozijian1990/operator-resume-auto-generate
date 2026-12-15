# Tomcat 的工作模式和整体架构如何讲清楚？

# 题目：Tomcat 的工作模式和整体架构如何讲清楚？

## 面试官考察点

- 是否理解 Tomcat 的 Server、Service、Connector、Container 架构。
- 是否能说明 Engine、Host、Context、Wrapper 的请求映射层级。
- 是否知道独立运行、反向代理、AJP/HTTP Connector 和 JVM 进程边界。

## 回答思路

1. 先从一个 Tomcat 进程和 server.xml 顶层结构讲起。
2. 再解释 Connector 接入请求，Container 处理 Servlet。
3. 最后结合 Nginx 反代、虚拟主机和多应用部署说明生产架构。

## 标准答案

Tomcat 可以看成一个运行在 JVM 中的 Java Web 容器。顶层 `Server` 代表一个 Tomcat 实例，里面可以有一个或多个 `Service`。一个 Service 通常包含多个 `Connector` 和一个 `Engine`：Connector 负责接入 HTTP、AJP 等协议，解析连接和请求；Engine 负责把请求交给容器处理。

Container 层级一般是 Engine、Host、Context、Wrapper。Engine 表示请求处理引擎，Host 对应虚拟主机，Context 对应一个 Web 应用，Wrapper 对应具体 Servlet。请求进入 Connector 后，根据域名、上下文路径和 servlet mapping 找到对应应用和 Servlet，经过 Filter、Listener、Session 等机制完成处理。

生产中 Tomcat 常作为后端应用容器，前面由 Nginx、Apache、SLB 或 API Gateway 处理 80/443、TLS、静态资源和限流。Tomcat 可以独立监听 8080，也可以通过 AJP 或 HTTP 被前置代理调用。架构回答要把 JVM、线程池、连接器、应用部署、日志和监控放在一起，而不是只背 XML 标签。

## 简短回答

Tomcat 顶层是 Server，Service 里包含 Connector 和 Engine；Connector 负责接入协议，Engine/Host/Context/Wrapper 负责按虚拟主机、应用和 Servlet 处理请求。生产通常由 Nginx 前置，Tomcat 专注 Java 动态请求。

## 实战场景

同一个 Tomcat 部署多个业务 WAR，访问 `/order` 正常但 `/pay` 404。排查时按 Host、Context path、WAR 解压目录、web.xml 和 servlet mapping 查，最终发现 pay 应用部署失败，Context 没有加载成功。

## 常见追问

### 追问 1：Service 里为什么可以有多个 Connector？

同一个应用容器可以通过不同协议或端口接入请求，例如 HTTP 8080 和 AJP 8009，都交给同一个 Engine 处理。

### 追问 2：Host 和 Context 有什么区别？

Host 对应虚拟主机或域名层，Context 对应具体 Web 应用路径，例如 `/app`。

### 追问 3：Tomcat 架构排障最常看哪些日志？

看 catalina.out、localhost 日志、应用日志、access log 和启动部署日志，确认 Connector、Context 和应用是否正常。

## 易错点

- 把 Connector 当成业务处理模块，而不是协议接入层。
- 只说 Tomcat 能跑 Java，不知道 Host/Context/Wrapper 映射关系。
- 多应用部署时混淆应用路径、ROOT 应用和虚拟主机。

## 相关命令 / 配置 / 示例

```bash
tree $CATALINA_BASE/conf
grep -n "Connector\\|Host\\|Context" $CATALINA_BASE/conf/server.xml
tail -f $CATALINA_BASE/logs/catalina.out
curl -I http://127.0.0.1:8080/manager/html
```
