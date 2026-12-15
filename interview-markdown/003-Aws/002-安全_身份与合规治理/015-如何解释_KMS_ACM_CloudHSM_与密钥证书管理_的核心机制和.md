# 如何解释 KMS、ACM、CloudHSM 与密钥证书管理 的核心机制和生产限制？

# 题目：如何解释 KMS、ACM、CloudHSM 与密钥证书管理 的核心机制和生产限制？

## 面试官考察点

- 能否讲清 KMS 的信封加密原理（数据密钥加密数据、CMK 加密数据密钥）和 key policy 的信任根地位。
- 能否说清 CloudHSM 与 KMS 的边界：何时需要客户独占、FIPS 140-2 Level 3 的专用 HSM。
- 能否区分 ACM 公有证书（免费、自动续期、用于 AWS 服务）与导入证书的差异。

## 回答思路

1. 用信封加密讲 KMS 为什么不让大数据直连 CMK，以及 key policy 的根权地位。
2. 讲 CloudHSM 的差异化场景：单租户、独占密钥材料、自管、特定合规。
3. 讲 ACM 的两类证书和续期机制，落到三者怎么搭配用。

## 标准答案

KMS 的核心是信封加密：CMK（客户主密钥）一般不直接加密大数据，而是生成数据密钥（data key），用数据密钥加密数据、用 CMK 加密数据密钥，密文里存着被加密的数据密钥；解密时先用 CMK 解出数据密钥再解数据。这样既享受 CMK 的集中管控和审计，又不受 CMK 单次加密体积限制。KMS 的访问控制以 key policy 为信任根——key policy 才决定谁能用这把密钥，IAM 策略只有在 key policy 把权限委托给账户/主体后才生效，二者是"且"的关系。

CloudHSM 解决 KMS 满足不了的场景：它给客户独占的、单租户的硬件安全模块集群，符合 FIPS 140-2 Level 3，密钥材料完全由客户掌控、AWS 看不到，适合监管要求"密钥必须在客户独占 HSM 内、厂商不可访问"或需要标准 PKCS#11/JCE 接口、自管 HA 的场景。代价是要自己管理集群、用户、备份和高可用，运维成本远高于 KMS。KMS 也提供"自定义密钥库"把 KMS 接到 CloudHSM，兼顾接口与独占。

ACM 管 TLS 证书，分两类：公有证书由 ACM 签发、免费、DNS 验证后对 AWS 服务自动续期，但只能用于 ACM 集成的 AWS 服务（ALB、CloudFront、API Gateway 等），不能导出到 EC2 自己装；外部 CA 签的证书可导入 ACM，但导入证书不自动续期、需到期前手动重导。

落到生产：常规加密和 TLS 用 KMS + ACM 公有证书（省心、自动续期、可审计）；只有强合规或需独占 HSM 时上 CloudHSM 或自定义密钥库，并接受其运维负担；导入证书要建续期提醒避免过期断网。

## 简短回答

KMS 用信封加密：数据密钥加密数据、CMK 加密数据密钥，key policy 是密钥的信任根、IAM 策略需被它委托才生效。CloudHSM 提供客户独占、FIPS 140-2 L3 的单租户 HSM，适合强合规但要自管。ACM 公有证书免费、DNS 验证后自动续期但只能用于 AWS 服务，导入证书不自动续期。

## 实战场景

支付系统要求主密钥在客户独占 HSM 内、AWS 不可访问。用 CloudHSM 集群托管根密钥，再通过 KMS 自定义密钥库把日常信封加密接到 CloudHSM，应用侧仍用熟悉的 KMS API；对外网站证书用 ACM 公有证书绑 CloudFront，DNS 验证后自动续期。

## 常见追问

### 追问 1：为什么 KMS 要用信封加密而不直接用 CMK 加密数据？

CMK 单次加密的数据体积有限且每次都调 KMS 成本高；信封加密用本地数据密钥加密大数据、只用 CMK 加密数据密钥，既能集中管控审计又不受体积限制、减少 KMS 调用。

### 追问 2：什么情况下必须用 CloudHSM 而不是 KMS？

当监管要求密钥材料在客户独占的单租户 HSM 内、AWS 不可触及，或需要标准 PKCS#11/JCE 接口和自管 HA、FIPS 140-2 Level 3 专用集群时，KMS 的多租户托管满足不了，才用 CloudHSM。

### 追问 3：ACM 的证书都会自动续期吗？

只有 ACM 签发的公有证书且其 DNS 验证记录仍有效时才自动续期；用户导入的外部 CA 证书不自动续期，必须在到期前手动重新导入。

## 易错点

- 以为 IAM 策略给了 Allow 就能用 KMS 密钥，忽略 key policy 才是信任根。
- 把 CloudHSM 当成"更贵的 KMS"无脑选用，低估它自管集群、用户、备份、HA 的运维成本。
- 用导入证书却以为会像公有证书一样自动续期，到期才发现服务中断。

## 相关命令 / 配置 / 示例

```bash
aws kms generate-data-key --key-id alias/prod-data --key-spec AES_256
aws kms describe-key --key-id alias/prod-data \
  --query 'KeyMetadata.{Rotation:KeyManager,Origin:Origin,Store:CustomKeyStoreId}'
aws acm describe-certificate --certificate-arn <arn> \
  --query 'Certificate.{Type:Type,Renew:RenewalEligibility,Status:Status}'
```
