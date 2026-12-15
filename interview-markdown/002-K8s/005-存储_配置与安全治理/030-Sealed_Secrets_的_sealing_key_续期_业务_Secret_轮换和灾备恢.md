# Sealed Secrets 的 sealing key 续期、业务 Secret 轮换和灾备恢复有什么区别？

# 题目：Sealed Secrets 的 sealing key 续期、业务 Secret 轮换和灾备恢复有什么区别？

## 使用说明

回答重点是分清 Sealed Secrets 控制器的加密密钥与应用使用的业务凭据，并把续期、重加密、备份、迁移和恢复验证连成闭环。不要把控制器自动生成新 key 误解为数据库密码已轮换。

## 元信息

- 分类目录：k8s
- 技术主题：Sealed Secrets 密钥生命周期与灾备
- 难度：中级
- 高频程度：中
- 适合岗位：Kubernetes 运维 / SRE / 平台工程师 / DevSecOps
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要理解 sealing key 与业务 Secret 两层生命周期，并能设计旧 key 保留、密文重加密、密钥备份、集群迁移、权限保护和恢复演练。

## 面试官考察点

- 是否能解释公钥封装、控制器私钥解密与原生 Secret 生成链路。
- 是否区分 sealing key renewal、SealedSecret re-encryption 和业务凭据 rotation。
- 是否理解旧密文可能依赖历史 key，不能生成新 key 后立即删除旧 key。
- 是否能设计受控备份、跨集群恢复与端到端验证。

## 回答思路

1. 先定义两类密钥材料及其责任主体。
2. 分别解释续期、重加密和业务凭据轮换改变了什么。
3. 给出备份、迁移、恢复顺序和访问控制。
4. 用新旧密文、生成 Secret 和业务连接验证闭环。

## 标准答案

Sealed Secrets 至少涉及两层不同生命周期。第一层是控制器持有的 sealing key pair：公钥用于把明文封装成 SealedSecret，私钥用于在集群内解密。第二层是解密后 Secret 中的业务凭据，例如数据库密码、API key 或证书。二者用途、风险和轮换方式完全不同。

sealing key renewal 是为后续封装生成或选用新的加密 key。控制器可以保留历史 key，以便继续解密旧 SealedSecret。它提高的是加密密钥生命周期治理能力，但不会自动改变已有数据库密码，也不会让使用旧公钥生成的密文自动改用新 key。

re-encryption 是把已有 SealedSecret 重新封装到当前活跃 key 下。完成并验证重加密后，才能评估淘汰不再被任何密文依赖的历史 key。删除旧 key 前必须盘点 Git 各分支、灾备仓、离线环境和回滚版本，否则旧清单可能永久不可解密。

业务 Secret rotation 则要在外部系统生成或启用新凭据，把新值重新封装为 SealedSecret，等待控制器生成 Secret，滚动或触发消费者加载，并验证新凭据生效，最后撤销旧凭据。它通常需要双凭据窗口、连接池刷新和回滚方案，不能由 sealing key renewal 替代。

灾备时，sealing 私钥是高敏感恢复材料。备份应覆盖全部仍可能被密文引用的 key，进行加密、访问审批、离线或独立保管，并记录备份时间和恢复演练。迁移到新集群时，应先确认控制器版本和作用域语义，受控恢复 key registry，再启动或重启控制器使其加载，随后同步 SealedSecret；不要先让新控制器生成不相关 key 并误判旧密文损坏。

验证至少包括：新旧样本都能生成 Secret；Secret 的键集合与预期一致；不在日志中暴露明文；依赖工作负载能够启动并完成真实连接；重新封装的新密文能在目标集群解密；旧 key 删除前有依赖清单和回滚点。恢复成功不等于可以马上销毁旧 key，也不等于业务凭据安全。

## 简短回答

sealing key 是控制器解密 SealedSecret 的私钥体系，业务 Secret 是应用真正使用的密码或证书。key renewal 只影响以后用哪把 key 封装；re-encryption 把旧密文迁移到新 key；业务凭据轮换则要在外部系统更换真实凭据并重新封装、发布和撤销旧值。

灾备必须备份所有仍被密文引用的历史 key，并把它们作为最高等级密钥材料保护。迁移时先恢复 key registry，再同步密文，最后验证 Secret 和业务消费者；确认所有旧密文已重加密并完成回滚评估后，才能淘汰旧 key。

## 实战场景

团队计划更换 Kubernetes 集群。正确流程不是只导出“当前最新 key”，而是盘点 Git 与回滚分支中的 SealedSecret，备份所有仍有依赖的 sealing keys，演练在隔离集群中恢复并验证新旧样本。迁移后再逐批重加密密文；数据库密码轮换则作为独立变更，以双凭据窗口和应用连接验证执行。

## 常见追问

### 追问 1：控制器自动续期后可以立即删除旧 key 吗？

不可以。旧 SealedSecret 仍可能由旧 key 加密，Git 历史或灾备版本也可能在回滚时重新出现。必须先盘点并重加密，验证无依赖且保留可审计回滚方案后再淘汰。

### 追问 2：为什么只备份 Git 仓库不够？

Git 中保存的是密文。没有对应私钥，密文不能还原。Git 备份与 sealing key 备份解决的是不同恢复对象，二者都必须存在且要分别控制访问权限。

### 追问 3：如何证明业务 Secret 已完成轮换？

不仅要看 Secret 对象更新，还要验证外部系统已接受新凭据、工作负载实际重新加载、连接或请求成功、旧凭据已撤销，并观察错误率和审计记录。

## 易错点

- 把 sealing key renewal 写成业务密码自动轮换。
- 只备份最新 key，遗漏历史密文依赖。
- 在新 key 生效后立即删除旧 key。
- 把 Secret 对象创建成功当作业务恢复成功。
- 在终端、工单或日志中输出私钥或明文 Secret 做验证。

## 相关命令 / 配置 / 示例

```bash
# 只检查对象、事件和状态；不要把密钥或明文输出到普通日志
kubectl get sealedsecret -A
kubectl describe sealedsecret <name> -n <namespace>
kubectl get events -n <namespace> --sort-by=.lastTimestamp
kubectl logs -n <controller-namespace> deploy/<controller> --since=30m
```

```yaml
apiVersion: bitnami.com/v1alpha1
kind: SealedSecret
metadata:
  name: application-credential
  namespace: application
spec:
  encryptedData:
    password: <sealed-ciphertext>
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：状态变化 / 故障恢复
- 动画说明：展示业务凭据、公钥封装、历史 sealing key 解密、密文重加密和旧 key 淘汰之间的两层生命周期。
