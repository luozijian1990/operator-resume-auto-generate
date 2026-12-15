# Session 共享和 Tomcat Session 管理机制如何设计？

# 题目：Session 共享和 Tomcat Session 管理机制如何设计？

## 面试官考察点

- 是否了解粘性会话、集中式 Session、复制 Session 和无状态 token 的取舍。
- 是否知道 Tomcat StandardManager、PersistentManager 和 Session 生命周期。
- 是否能说明 Session 共享对高可用、发布和容量的影响。

## 回答思路

1. 先说明为什么多实例需要 Session 共享或会话一致性方案。
2. 再比较 sticky、Redis/数据库、Tomcat 集群复制和 token。
3. 最后补充过期、序列化、发布和故障切换风险。

## 标准答案

Tomcat 默认可以用 StandardManager 把 Session 保存在 JVM 内存中，应用重启或实例切换可能导致会话丢失；PersistentManager 可把 Session 持久化到文件或存储，但生产更常用外部集中式方案。Session 生命周期包括创建、访问刷新、过期失效、销毁和可能的钝化/活化。

多实例部署时常见方案有四类。粘性会话让同一用户固定到同一后端，实现简单，但实例故障会丢会话，扩缩容和发布不够灵活。集中式 Session 把会话放 Redis、数据库或专用存储，便于故障切换，但要处理序列化、容量、过期和存储高可用。Tomcat 集群复制能在节点间同步 Session，但大规模下网络和内存成本高。无状态 token 减少服务端会话，但撤销、续期和权限变更要设计。

生产设计要先看业务是否真的需要服务端 Session。登录态、购物车、验证码、CSRF token 等数据要设置合理 TTL；Session 对象不能过大或塞入不可序列化对象；发布时要考虑版本兼容，避免新旧版本 Session 结构不兼容。监控要看 Redis 延迟、命中、内存、淘汰和 Tomcat Session 数。

## 简短回答

Tomcat 默认 Session 在本机 JVM，集群要用 sticky session、Redis/数据库集中式 Session、Tomcat 复制或无状态 token。生产更常用 Redis 等集中式方案，但要关注 TTL、序列化、容量、高可用和发布兼容。

## 实战场景

滚动发布后部分用户被强制退出，原因是新版本更改了 Session 中对象结构，旧 Session 反序列化失败。修复方案是 Session 数据只存简单标识，并让用户详情从缓存或数据库读取。

## 常见追问

### 追问 1：粘性会话有什么优缺点？

优点是实现简单、性能好；缺点是实例故障会丢会话，扩缩容和灰度发布时流量分布不够灵活。

### 追问 2：Redis Session 挂了会怎样？

用户登录态可能大面积失效或接口变慢，应部署 Redis 高可用、超时降级、容量监控和合理重试策略。

### 追问 3：Session 里适合存什么？

只存必要、轻量、可序列化的会话标识和少量状态，避免存大对象、连接对象、缓存全集或敏感明文。

## 易错点

- 认为负载均衡后 Session 会自动共享。
- Session 对象过大，导致 Redis 内存和网络开销高。
- 发布时不考虑 Session 结构兼容和回滚。

## 相关命令 / 配置 / 示例

```xml
<session-config>
    <session-timeout>30</session-timeout>
</session-config>
```
