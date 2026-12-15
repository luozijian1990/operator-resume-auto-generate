# Docker Engine、镜像、容器和仓库如何协同工作？

# 题目：Docker Engine、镜像、容器和仓库如何协同工作？

## 面试官考察点

- 是否能区分 Docker Client、dockerd、containerd、runc、镜像、容器和 Registry。
- 是否知道客户端只是发 API 请求，真正执行在 daemon 和运行时侧。
- 是否能把拉取、创建、启动、分发这条链路讲清楚。

## 回答思路

1. 先说清控制面和运行面分别是谁。
2. 再按请求链路说明镜像拉取、容器创建和启动过程。
3. 最后补一层生产视角：仓库版本管理、网络和运行时故障怎么定位。

## 标准答案

Docker Client 只是入口，负责把 `docker run`、`docker pull`、`docker ps` 这类命令转成 API 请求发给 dockerd。dockerd 是控制面核心，负责镜像管理、网络、卷、构建和容器调度；它把具体容器生命周期工作下发给 containerd，再由 containerd 调用 runc 创建符合 OCI 规范的容器进程。

镜像放在 Registry 里，客户端或 daemon 需要时会先查本地缓存，再按镜像名、标签和摘要去远端仓库拉取。镜像本身是只读模板，容器是镜像启动后的实例，带自己的可写层、进程树、网络命名空间和挂载视图。

这条链路里，仓库解决的是分发和版本控制，daemon 解决的是本机资源编排，运行时解决的是把 namespace、cgroups、rootfs 真正落到内核上。生产排障时，镜像问题先看 pull 和 tag，容器问题看 inspect 和 logs，运行时问题再看 containerd、runc 和 socket 链路。

## 简短回答

Docker Client 只负责发 API，dockerd 管本机资源和容器生命周期，containerd/runc 负责真正把进程跑起来，Registry 负责镜像分发。镜像是只读模板，容器是运行实例。

## 实战场景

部署新版本时，CI 把镜像推到 Registry，生产节点只负责拉取和启动。这样仓库里保留版本号和摘要，回滚时直接切回旧 tag 或 digest，不需要重新构建。

## 常见追问

### 追问 1：为什么容器启动要经过 containerd 和 runc？

因为 dockerd 主要管控制面，不直接做内核级创建。containerd 负责生命周期管理，runc 负责把 OCI 配置转换成真正的容器进程。

### 追问 2：镜像和容器的边界是什么？

镜像是静态只读模板，容器是从模板启动后的动态实例。容器可以改自己的可写层，但不会反写回原镜像。

### 追问 3：Registry 和本地镜像仓库是一回事吗？

不是。本地镜像存储是宿主机上的缓存，Registry 是远端分发服务，负责版本、权限和拉取控制。

## 易错点

- 把 Docker Client 当成真正执行容器的组件。
- 把镜像、容器、仓库混为一个概念。
- 忽略了 containerd/runc 这条运行时链路。

## 相关命令 / 配置 / 示例

```bash
docker pull nginx:1.25
docker image ls
docker inspect nginx:1.25
```
