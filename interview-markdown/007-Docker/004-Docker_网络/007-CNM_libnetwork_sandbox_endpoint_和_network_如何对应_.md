# CNM、libnetwork、sandbox、endpoint 和 network 如何对应？

# 题目：CNM、libnetwork、sandbox、endpoint 和 network 如何对应？

## 面试官考察点

- 是否能准确解释 CNM 的 network、endpoint、sandbox 三个核心对象。
- 是否知道一个 endpoint 只连接一个 network，容器多网卡意味着多个 endpoint。
- 是否理解 libnetwork 提供网络控制面、服务发现和入口负载均衡等能力。

## 回答思路

1. 先把 CNM 对象映射到实际容器网络：network、endpoint、sandbox。
2. 说明容器加入多个网络时对象数量如何变化。
3. 再讲 libnetwork 如何实现 CNM，并关联 Docker 网络驱动和服务发现能力。

## 标准答案

CNM 中的 `network` 可以理解为一组端点的隔离域，类似软件交换机或逻辑网络；Docker 里的一个 bridge、overlay 网络都可以对应一个 network。`sandbox` 是容器的隔离网络栈，包含接口、路由表、DNS 配置和端口空间，基本对应一个容器的 network namespace。`endpoint` 是连接 sandbox 和 network 的虚拟接口抽象，实际实现中可能对应 veth、overlay endpoint 等。

一个 endpoint 只能连接一个 network，所以容器如果要加入两个 Docker 网络，就会有同一个 sandbox 连接两个 endpoint，每个 endpoint 再接入各自的 network。这样容器可以同时有前端网络和后端网络的连通性，但两个网络仍保持隔离，除非容器或路由策略显式转发。

libnetwork 是 Docker 对 CNM 的主要实现，负责创建 network、endpoint、sandbox，调用 bridge、overlay、macvlan 等驱动，并管理内置 DNS、服务发现、控制面和部分入口负载均衡能力。理解这些对象有助于解释 `docker network connect` 为什么会给容器增加网络连接，以及 `docker network inspect` 中为什么能看到 endpoint、别名和 IPAM 信息。

## 简短回答

CNM 里 network 是逻辑网络，sandbox 是容器的网络栈，endpoint 是把 sandbox 接到某个 network 的连接点。一个 endpoint 只连一个 network；容器接多个网络时，是一个 sandbox 对多个 endpoint。libnetwork 负责把这些抽象落到 Docker 网络驱动上。

## 实战场景

一个 API 容器同时接入 `frontend` 和 `backend` 两个网络。它对外只通过 `frontend` 被反向代理访问，对内通过 `backend` 访问数据库；数据库不接入 `frontend`，避免被入口层直接访问。

## 常见追问

### 追问 1：为什么一个容器接多个网络需要多个 endpoint？

因为 endpoint 是 sandbox 到单个 network 的连接，一个 endpoint 不能同时属于多个 network。多网络意味着多个连接点和多组网络属性。

### 追问 2：sandbox 是否等同于容器？

不完全等同。sandbox 指网络栈抽象，通常与容器的 network namespace 对应；容器还包含进程、挂载、资源限制等其他维度。

### 追问 3：libnetwork 除了建网卡还做什么？

它还负责网络控制和管理平面、内置服务发现、部分入口负载均衡，以及与不同网络驱动的对接。

## 易错点

- 把 network、endpoint、sandbox 三个 CNM 对象混成一个概念。
- 以为一个 endpoint 可以同时连接多个网络。
- 只理解 Linux veth，不知道 Docker 上层还有 CNM/libnetwork 抽象。

## 相关命令 / 配置 / 示例

```bash
docker network create frontend
docker network create backend
docker run -d --name api --network frontend nginx:1.25
docker network connect backend api
docker inspect api --format '{{json .NetworkSettings.Networks}}'
docker network inspect backend
```
