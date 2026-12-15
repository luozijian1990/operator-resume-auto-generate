# Tomcat 数据源连接池如何配置和排查？

# 题目：Tomcat 数据源连接池如何配置和排查？

## 面试官考察点

- 是否掌握 JNDI Resource、context.xml 和 web.xml 引用方式。
- 是否知道连接池参数、最大连接数、空闲连接、校验 SQL 和泄漏检测。
- 是否能把 Tomcat 连接池与数据库容量、慢 SQL 和应用线程关联起来。

## 回答思路

1. 先说明 Tomcat 数据源通过 JNDI Resource 暴露给应用。
2. 再列关键配置和应用引用方式。
3. 最后讲连接耗尽、慢 SQL、泄漏和数据库保护。

## 标准答案

Tomcat 中可以在全局 context.xml、应用的 META-INF/context.xml 或独立 Context 中配置 JNDI 数据源 Resource，指定 name、type、driverClassName、url、username、password、maxTotal/maxActive、maxIdle、maxWaitMillis、validationQuery 等参数。应用通过 web.xml 的 resource-ref 或框架配置查找 `java:comp/env/jdbc/xxx` 使用连接池。

连接池不是越大越好。Tomcat 应用线程、数据库最大连接数、慢 SQL、事务耗时和下游依赖都会影响连接占用。maxTotal 太小会导致请求等待连接，太大会压垮数据库。需要配置连接有效性检查、空闲连接回收、泄漏检测、连接等待超时，并把敏感账号密码放到安全配置或密钥系统中。

排障时看应用日志中的 `Cannot get a connection`、数据库连接数、慢查询、线程栈和连接池 JMX 指标。若 Tomcat busyThreads 高且数据库连接池也满，通常不是简单扩连接池，而是要查慢 SQL、事务未关闭、连接泄漏或流量突增。

## 简短回答

Tomcat 数据源通常用 JNDI Resource 配在 context.xml，应用通过 java:comp/env 查找。关键参数是最大连接、空闲连接、等待超时、校验和泄漏检测；容量要和数据库最大连接、应用线程和慢 SQL 一起评估。

## 实战场景

接口偶发 500，日志显示获取数据库连接超时。JMX 显示连接池满，jstack 发现大量线程卡在同一个慢 SQL。优化索引并降低查询耗时后，连接池等待消失。

## 常见追问

### 追问 1：maxTotal 应该怎么设置？

要基于数据库可承载连接数、应用实例数、业务并发和压测结果设置，不能每个实例都随意配很大。

### 追问 2：validationQuery 有什么作用？

用于检查连接是否可用，避免应用拿到已被数据库或网络断开的连接，但频率过高也会增加数据库压力。

### 追问 3：连接泄漏怎么发现？

看连接池 active 长期不降、等待线程增加、泄漏日志、线程栈和代码中连接未关闭路径。

## 易错点

- 连接池配大掩盖慢 SQL，把数据库打满。
- 忘记关闭 ResultSet/Statement/Connection 或事务未提交。
- 多个应用实例总连接数超过数据库上限。

## 相关命令 / 配置 / 示例

```xml
<Resource name="jdbc/app"
          auth="Container"
          type="javax.sql.DataSource"
          driverClassName="com.mysql.cj.jdbc.Driver"
          url="jdbc:mysql://db.example.com:3306/app"
          username="app"
          password="secret"
          maxTotal="50"
          maxIdle="10"
          maxWaitMillis="3000"
          validationQuery="SELECT 1" />
```
