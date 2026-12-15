# 如何设计 RDS、多 AZ、只读副本、备份与加密 的权限、安全和访问边界？

# 题目：如何设计 RDS、多 AZ、只读副本、备份与加密 的权限、安全和访问边界？

## 面试官考察点

- 能否分层设计 RDS 安全模型：网络层（VPC 子网组 + SG）、IAM 层（管理 API 的权限和 RDS IAM DB Authentication 的数据层登录）、传输层（SSL/TLS 强制）、数据层（KMS 加密 + 密钥轮换）——并说出每层的典型配置和常见破裂面。
- 是否理解 RDS IAM Database Authentication 的 token 机制（用 IAM 临时凭证获取 15 分钟有效的认证 token）及其在连接池和长时间运行任务中的局限性。
- 能否区分 RDS 的 `PubliclyAccessible` 参数和实际 VPC 路由表 / 互联网网关 / NAT 的关系——这三者需要同时正确配置才能真正对公网开放或关闭。

## 回答思路

1. 从"攻击者可能从哪个方向进来"出发，逆推每一层应该怎么封堵。网络层（公网暴露面最小化）、身份层（管理 API 和数据登录分离认证）、数据层（静态 + 传输双加密）。
2. 重点讲 IAM DB Auth 的"为什么好但为什么不完美"——它是替代密码的方案，但不是万能钥匙。
3. 最后讲 Secrets Manager 的自动轮换与 RDS 的配合，以及跨账户快照共享的 KMS 信任策略配置。

## 标准答案

RDS 的安全边界至少要画四层防御。第一层——网络——通过 VPC 子网组和安全组（SG）控制来源 IP 和端口。最佳实践是 RDS 放在私有子网（路由表没有互联网网关），只允许应用层 SG 入站。`PubliclyAccessible=true` 只是给 RDS 分配公网 DNS 名称，但如果子网没有 IGW、NAT 和路由，实例仍然无法从公网访问。很多新手误以为这个参数关了就是"安全的"，其实在 VPC 里它的安全效果和安全组才是真正的门。

第二层——IAM 管理权限——控制谁能调用 RDS 管理 API（创建、删除、修改、拍快照、恢复）。用 IAM policy 做细颗粒控制：限制对特定实例的操作、限制可选的实例类型（防升配到超大类型产生巨额账单）、限制对生产 vs 开发环境的权限隔离。RDS 的资源级权限可以精确到实例 ARN。

第三层——数据库登录认证。传统模式是数据库本地账户 + 密码（存在 Secrets Manager 中）。进阶方案是 RDS IAM Database Authentication——用户通过 IAM 角色获取一个 15 分钟有效的认证 token，用这个 token 作为密码登录数据库。好处是免密码管理、集成 IAM 审计、自动过期。限制也很明确：① token 15 分钟过期，连接池中连接超过 15 分钟后新鉴权会失败，需要应用层重连逻辑；② 支持 MySQL 和 PostgreSQL，不支持 Oracle/SQL Server/MariaDB；③ 每个 RDS 实例最大每秒 20 次 IAM 认证请求，高并发场景可能有 throttle；④ 不支持 RDS Proxy IAM 认证之外的数据库层 proxy 鉴权。

第四层——数据加密。静态加密用 KMS，创建时确定（如前所述）。传输加密用 SSL/TLS——需要下载 RDS CA 证书并在应用连接字符串中指定（如 MySQL 的 `ssl-ca` 参数）。重要但容易被忽略的细节：RDS 的 CA 证书有有效期（通常 5 年），AWS 会在过期前发布新 CA 包，需要用户在到期前把数据库实例更新到新 CA 并应用更新。如果 CA 过期且未更新，TLS 连接会失败。

Secrets Manager 自动轮换：开启后 Secrets Manager 会按你设定的频率（如 30 天）自动生成新密码、更新 RDS 实例密码、更新 Secrets 中的值。轮换过程需要 Lambda 函数执行——这个 Lambda 需要放在能同时访问 Secrets Manager 和 RDS 的 VPC 子网内。一个生产坑：Lambda 在私有子网且没有 NAT 网关时无法访问 Secrets Manager 的 public endpoint，轮换失败但很少有团队注意到轮换失败的 CloudWatch 告警。

跨账户共享加密快照：需要两步权限——首先是快照的共享权限（IAM 或 RDS 的 snapshot sharing），其次更关键的是 KMS 权限。你需要允许目标账户使用源账户的 KMS 密钥——在 KMS 密钥的策略中添加目标账户的 ARN。目标账户从共享快照恢复时，需要 `kms:CreateGrant` 和 `kms:Decrypt` 权限。没有 KMS 权限的加密快照共享会报 `KMSKeyNotAccessible` 错误。

## 简短回答

RDS 安全四层：VPC+SG（网络）、IAM policy（管理 API）、DB 认证（IAM DB Auth 或密码）、KMS+SSL（加密）。IAM DB Auth 有 15 分钟 token 过期和 20 TPS 限流。加密快照跨账户共享要同时配快照共享和 KMS key policy。面试核心：你能按"外面的人怎么进来"逐层推演防御。

## 实战场景

安全审计中发现生产 RDS 的 `PubliclyAccessible` 为 `true` 且安全组对 `0.0.0.0/0` 开放 3306 端口——这是一个典型的误配置。紧急修复：① 立即将安全组入站规则从 `0.0.0.0/0` 改为应用层 SG 的 ID；② 将 `PubliclyAccessible` 改为 `false`；③ 开启 `rds-force-ssl` 参数强制所有连接走 SSL；④ 审计 CloudTrail 中近期从非应用 IP 的连接尝试；⑤ 启用 GuardDuty RDS Protection 持续监测可疑访问模式。

## 常见追问

### 追问 1：IAM Database Authentication 的 token 过期后连接池中的连接会怎样？

Token 只在连接建立时验证一次——连接建立之后 token 的 15 分钟过期不会影响已经建立的连接。但如果应用使用连接池且池中连接因为空闲超时或其他原因被断开后自动重连，重连时 token 已过期则重连失败。解决方案：① 应用层的 token 生成逻辑在每次创建新连接前刷新 token（而非在应用启动时生成一次）；② 将连接池的 `maxLifetime` 设为小于 15 分钟（如 10 分钟），确保连接在 token 过期前被正常回收；③ 不用连接池或使用 RDS Proxy 代理认证。

### 追问 2：RDS 的加密快照跨账户共享时 KMS 策略要怎么配？

步骤：① 源账户在 KMS 密钥的 key policy 中添加目标账户 ID（如 `"AWS": "arn:aws:iam::222222222222:root"`），允许 `kms:DescribeKey`、`kms:Decrypt`、`kms:CreateGrant` 操作；② 源账户通过 RDS 控制台或 CLI 将快照共享给目标账户；③ 目标账户在 RDS 控制台"与我共享的快照"中可以看到该快照；④ 目标账户从共享快照恢复为新实例时需要指定目标账户自己的 KMS 密钥来重新加密。关键：源账户不能只共享快照不共享 KMS 密钥——两种权限缺一不可。

### 追问 3：Secrets Manager 自动轮换 RDS 密码时如何避免应用连接中断？

轮换的机制是"创建新用户或更新密码→测试新凭证→在生产中切换→保留旧凭证一段时间"。对于单用户场景（Secrets Manager 直接更新主用户的密码），密码变更瞬间旧密码就失效，任何持有旧密码的连接在下次鉴权或重连时会失败。缓解：① 应用在连接失败时重试（从 Secrets Manager 取最新密码）；② 用 RDS Proxy 隔离密码变更——应用连 Proxy（Proxy 内部处理密码轮换）；③ 启用轮换的"多用户模式"：Secrets Manager 创建两个交替轮换的数据库用户——`master` 和 `master_clone`，确保至少有一个凭证在任意时刻有效。

## 易错点

- `PubliclyAccessible=false` 就认为数据库在公网上不可见——实际上如果 RDS 在公有子网且 SG 开放 0.0.0.0/0，仍然可以从公网连接（`PubliclyAccessible` 只控制 DNS 分配）。
- 开启 IAM DB Auth 后忘了给 RDS 实例设置 `EnableIAMDatabaseAuthentication=true`——API 调用成功但数据库拒绝了所有 IAM 认证连接。
- 跨区域复制加密快照时在目标区域没有同名的 KMS 别名或没给 RDS 服务的 KMS 权限，复制直接失败。

## 相关命令 / 配置 / 示例

```bash
# 开启 IAM Database Authentication
aws rds modify-db-instance \
  --db-instance-identifier prod-mysql \
  --enable-iam-database-authentication \
  --apply-immediately

# 生成 IAM DB Auth token（MySQL）
TOKEN=$(aws rds generate-db-auth-token \
  --hostname prod-mysql.xxxxx.us-east-1.rds.amazonaws.com \
  --port 3306 --username db_admin)
mysql -h prod-mysql.xxxxx.us-east-1.rds.amazonaws.com -u db_admin --password=$TOKEN --ssl-ca=rds-ca-2019-root.pem

# 强制 SSL 连接（参数组）
aws rds modify-db-parameter-group \
  --db-parameter-group-name prod-mysql-params \
  --parameters ParameterName=rds.force_ssl,ParameterValue=1,ApplyMethod=immediate

# 查看 RDS 当前 CA 证书过期时间
aws rds describe-db-instances --db-instance-identifier prod-mysql \
  --query 'DBInstances[0].{CACert: CACertificateIdentifier, CertExpiry: CertificateDetails.ValidTill}'

# 跨账户共享加密快照（源账户执行）
aws rds modify-db-snapshot-attribute \
  --db-snapshot-identifier prod-snap \
  --attribute-name restore \
  --values-to-add 222222222222
```
