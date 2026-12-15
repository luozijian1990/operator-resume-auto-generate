# 如何用 Docker Swarm 部署高可用集群？

# 题目：如何用 Docker Swarm 部署高可用集群？

## 面试官考察点

- 是否知道 Swarm HA 的核心是 manager quorum、worker 承载业务和服务副本分散。
- 是否能说明初始化、加入节点、创建 overlay 网络、部署 service/stack 的流程。
- 是否关注 routing mesh、滚动更新、回滚、监控、备份和节点故障演练。

## 回答思路

1. 先规划节点角色：3 或 5 个 manager 保持 quorum，worker 负责运行主要业务。
2. 搭建集群并创建 overlay 网络，部署多副本 service 或 stack。
3. 配置发布端口、更新策略、资源约束、数据持久化和故障验证。

## 标准答案

Swarm 高可用首先是控制面的可用性。manager 节点通过 Raft 保存集群状态，生产一般使用 3 或 5 个 manager，保持奇数数量以获得多数派；manager 太少无法容错，太多会增加一致性开销。worker 节点用于承载业务容器，数量按容量和故障域规划。初始化时在第一个 manager 上执行 `docker swarm init --advertise-addr <ip>`，再用 join token 加入其他 manager 和 worker。

业务层面要以 service 或 stack 部署，而不是手工在每台机器上 run 容器。服务设置 `--replicas`，并结合 placement constraints、资源限制、健康检查、restart policy 和 update policy，让副本分散到多个节点。跨节点服务互通使用 overlay 网络；对外发布端口可使用 Swarm routing mesh 或外部负载均衡，具体取决于网络架构和流量入口要求。

高可用还包括发布和恢复。滚动更新要设置并行度、间隔、失败动作和回滚策略；有状态服务要明确 volume/外部存储，不要以为副本数能解决数据一致性。还要备份 Swarm manager 状态、监控 manager quorum、节点健康、service task 状态和应用指标，并定期演练 worker 故障、manager 故障和回滚流程。

## 简短回答

用 3/5 个 manager 保障 quorum，worker 跑业务；通过 service/stack 部署多副本，使用 overlay、发布端口、健康检查、滚动更新和回滚策略。数据层要另行设计持久化和备份。

## 实战场景

三台 manager、四台 worker 部署内部 Web 服务。`web` service 设置 4 个副本和滚动更新策略，入口由外部负载均衡指向多台 Swarm 节点；演练时停掉一台 worker，观察 task 是否迁移并确认业务探针正常。

## 常见追问

### 追问 1：为什么不是所有节点都做 manager？

manager 越多，Raft 同步和管理面复杂度越高，暴露面也更大。通常少量奇数 manager 加多个 worker 更稳妥。

### 追问 2：Swarm service 副本能解决数据库高可用吗？

不能直接解决。数据库还需要一致性、主从/集群协议、持久化卷、备份和恢复方案，不能只靠多起几个容器。

### 追问 3：routing mesh 有什么注意点？

它让发布端口在多个节点可访问，但也可能隐藏实际后端位置。生产要结合外部 LB、健康检查、源地址需求和网络策略设计入口。

## 易错点

- 单 manager 集群就宣称高可用。
- 有状态服务只加 replicas，不设计共享/专用存储和数据复制。
- 没有备份 manager 状态，也没有演练 quorum 丢失场景。

## 相关命令 / 配置 / 示例

```bash
docker swarm init --advertise-addr 10.0.0.10
docker swarm join-token manager
docker swarm join-token worker
docker node ls

docker network create --driver overlay app-net
docker service create --name web --replicas 4 --network app-net \
  --publish published=8080,target=80 nginx:1.25
docker service update --image nginx:1.26 --update-parallelism 1 --update-delay 20s web
docker service rollback web
```
