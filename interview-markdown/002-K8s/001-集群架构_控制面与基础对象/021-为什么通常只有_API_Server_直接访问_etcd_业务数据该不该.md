# 为什么通常只有 API Server 直接访问 etcd，业务数据该不该放进去？

# 题目：为什么通常只有 API Server 直接访问 etcd，业务数据该不该放进去？

## 面试官考察点

- 能否从安全、解耦、性能三方面解释"只让 API Server 访问 etcd"。
- 是否明确业务数据不该进 etcd 及其理由。
- 能否说出 etcd 作为单一信任入口的运维收益。

## 回答思路

1. 论证为何收口到 API Server 一个入口。
2. 从容量、性能、查询能力论证业务数据不进 etcd。
3. 给出例外和正确替代。

## 标准答案

"只有 API Server 直接访问 etcd"是 K8s 的有意设计，理由有三层。安全层面：etcd 里有整个集群的状态，包括所有 Secret（默认只是编码）。若 scheduler、controller-manager、kubelet 都能直连 etcd，等于把最敏感的数据暴露给一大圈组件，攻击面和误删风险剧增。收口到 API Server 后，etcd 可以只允许 API Server 访问、做网络隔离，所有访问都经过 API Server 的认证、鉴权和审计。解耦层面：组件只需要面对统一的 K8s API（list-watch、REST），不用关心底层是不是 etcd、是哪个版本，将来换存储后端也不影响组件。一致性层面：单一写入入口便于做版本控制、准入校验和并发控制，避免多方直写造成状态混乱。

业务数据不该放 etcd，理由同样清晰。容量：etcd 默认 db 配额只有几个 GB（quota-backend-bytes），设计就是装小而关键的元数据，塞业务数据很快撑爆、触发 NOSPACE alarm 导致集群只读。性能：etcd 每次写要 Raft 多数派 + fsync 落盘，高频大数据写入会让延迟飙升，拖垮整个控制面。查询能力：etcd 只是键值存储，没有业务级的复杂查询、索引、事务模型，根本不适合做业务库。判断题"应用程序数据不存储在 etcd 中"是对的。正确替代是业务用专门的关系型/NoSQL 数据库，etcd 专心服务集群元数据。

## 简短回答

收口到 API Server 一个入口是为了安全（etcd 含全部 Secret，少暴露面、可隔离审计）、解耦（组件只面对统一 K8s API，不绑定存储实现）、一致性（单一写入便于校验和并发控制）。业务数据不进 etcd：容量只有几个 GB 易撑爆、每写要 Raft+fsync 高频大写会拖垮控制面、且没有业务查询能力。业务数据该用专门数据库，etcd 只管集群元数据。

## 实战场景

某团队为图省事，用 CRD 把大量业务配置（每条几十 KB、上万条、频繁更新）存进集群，本质是往 etcd 灌业务数据。结果 etcd db size 暴涨、API 延迟升高。整改方案是把这类数据迁回真正的数据库，CRD 只保留少量真正属于集群配置的对象。这印证了 etcd 不该承载业务数据。

## 常见追问

### 追问 1：CRD 存数据算不算"业务数据进 etcd"？

算，而且是常见误用。CRD 对象同样落 etcd。少量、低频变更的自定义配置可以；但把高频更新、大体积、海量条数的业务数据塞进 CRD，等于拿 etcd 当业务库，会撑爆容量、拖慢控制面。要评估数量级和更新频率。

### 追问 2：etcd db 撑爆会发生什么？

超过配额会触发 NOSPACE alarm，etcd 进入只读保护，集群无法再写入任何对象——新建/更新/删除全部失败，控制面瘫痪。恢复要 compact + defrag 释放空间并清除 alarm。所以要监控 db size 并控制对象数量。

### 追问 3：换掉 etcd 用别的存储可行吗？

理论上 API Server 的存储后端是可替换的（社区有 kine 这类适配层把 etcd 接口转到 MySQL/SQLite/PostgreSQL，k3s 就用它）。但 etcd 是默认且最成熟的选择，替换多见于轻量级或特殊场景，生产标准集群仍用 etcd。

## 易错点

- 让多个组件直连 etcd，破坏安全和解耦设计。
- 用 CRD 变相把大量业务数据塞进 etcd。
- 不监控 etcd db size，撑爆后集群只读才发现。

## 相关命令 / 配置 / 示例

```bash
# 看 etcd db 大小和是否有 alarm
ETCDCTL_API=3 etcdctl endpoint status -w table \
  --endpoints=https://127.0.0.1:2379 --cacert=... --cert=... --key=...
ETCDCTL_API=3 etcdctl alarm list --endpoints=... --cacert=... --cert=... --key=...
# 统计各类对象数量，找出谁在膨胀
kubectl get <crd-plural> -A --no-headers | wc -l
```
