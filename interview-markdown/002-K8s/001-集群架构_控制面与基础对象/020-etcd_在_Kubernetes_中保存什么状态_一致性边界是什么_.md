# etcd 在 Kubernetes 中保存什么状态，一致性边界是什么？

# 题目：etcd 在 Kubernetes 中保存什么状态，一致性边界是什么？

## 面试官考察点

- 是否清楚 etcd 保存的是集群状态而非业务数据。
- 能否说出 etcd 的核心特性（强一致、Raft、watch、MVCC）。
- 能否辨析"etcd 保存任何组件的当前状态"这类判断题的对错。

## 回答思路

1. 定位 etcd 是集群唯一的状态真相源。
2. 说清它存什么、不存什么。
3. 讲它的一致性模型和访问边界。

## 标准答案

etcd 是 Kubernetes 集群的唯一状态存储，集群的"账本"。几乎所有 API 对象都最终落在 etcd 里：Pod、Node、Service、Deployment、ConfigMap、Secret、ServiceAccount、RBAC 规则、Lease、EndpointSlice 等。可以说"集群此刻是什么样"完全由 etcd 决定——etcd 丢了且没备份，集群就回不来了。但要划清边界：etcd 存的是集群的元数据/期望与状态，不存业务数据。应用自己的订单、用户、交易数据放在业务数据库里，绝不该写进 etcd。

判断题"etcd 保存任意 K8s 组件的当前状态"要谨慎。准确说法是：etcd 保存的是 API 对象的状态（含 spec 和 status），各组件把自己产出的状态通过 API Server 写成对象存进 etcd。但组件进程自身的内存运行态、临时缓存并不在 etcd 里。所以"集群状态在 etcd"成立，"组件的一切运行细节都在 etcd"不准确。

一致性边界是关键。etcd 用 Raft 协议提供强一致：写入要多数派确认才算成功，保证任意时刻读到的都是已提交的一致数据。它用 MVCC 保留历史 revision、支持 watch（K8s 的 list-watch 正建立在此之上）。访问上，集群里通常只有 API Server 直接读写 etcd，其余组件都通过 API Server 间接访问——这样 etcd 只暴露给一个可信入口，便于做认证、审计和保护。etcd 适合小而关键、强一致的元数据，不适合大对象、海量数据和高吞吐业务查询。

## 简短回答

etcd 是集群唯一的状态存储，存所有 API 对象（Pod/Node/Service/ConfigMap/Secret/RBAC 等）的 spec 和 status，不存业务数据。它用 Raft 提供强一致（多数派写入）、MVCC 保留历史、支持 watch（list-watch 的基础）。通常只有 API Server 直接访问 etcd，其余组件经 API Server 间接读写。判断题"etcd 存组件一切运行态"不准确——它存的是对象状态，不是进程内存态。

## 实战场景

一次误删，有人想"把订单数据也存进 etcd 做强一致"。要立刻制止：etcd 容量有限（默认 db 配额几个 GB）、不适合高频大数据写入、也没有业务查询能力，塞业务数据会把控制面拖垮。强一致业务数据应该用专门的数据库，etcd 只服务集群元数据。

## 常见追问

### 追问 1：为什么强调只有 API Server 直接访问 etcd？

为了安全和可控。etcd 直接持有整个集群的状态（包括 Secret），如果多个组件都能直连，攻击面和误操作风险都大增。集中到 API Server 一个入口，可以统一做认证、鉴权、审计，并对 etcd 做网络隔离保护。

### 追问 2：Secret 存在 etcd 里安全吗？

默认 Secret 在 etcd 里只是 base64 编码，不是加密，拿到 etcd 数据就能读明文。生产应开启 etcd 静态加密（EncryptionConfiguration）或用 KMS，对 etcd 数据目录和通信做加密和访问控制，并严控谁能访问 etcd 备份文件。

### 追问 3：etcd 的 watch 和 K8s 的 list-watch 是什么关系？

K8s 的 list-watch 底层依赖 etcd 的 watch 能力。API Server 对 etcd 做 watch 拿到对象变化，再以 list-watch 接口对外暴露给各组件。etcd 的 MVCC + watch 是整个控制循环近实时感知变化的物理基础。

## 易错点

- 把 etcd 当业务数据库或缓存来塞数据。
- 以为 Secret 存进 etcd 就天然安全（默认只是编码）。
- 笼统说"etcd 存组件所有状态"，忽略它存的是对象而非进程内存态。

## 相关命令 / 配置 / 示例

```bash
# 在控制面节点查看 etcd 中存了哪些 key 前缀（K8s 对象都在 /registry 下）
ETCDCTL_API=3 etcdctl --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  get /registry --prefix --keys-only | head
```
