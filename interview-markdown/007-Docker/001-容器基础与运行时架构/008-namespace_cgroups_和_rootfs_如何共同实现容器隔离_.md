# namespace、cgroups 和 rootfs 如何共同实现容器隔离？

# 题目：namespace、cgroups 和 rootfs 如何共同实现容器隔离？

## 面试官考察点

- 是否能把 namespace、cgroups、rootfs 和 OverlayFS 串成一条链。
- 是否知道容器隔离不只是“看起来像独立系统”。
- 是否能区分隔离视图和资源限制两个层面。

## 回答思路

1. 先说明 namespace 负责“看见什么”。
2. 再说明 cgroups 负责“能用多少”。
3. 最后说明 rootfs 和运行时负责“从哪里看到文件系统”。

## 标准答案

容器隔离来自几层能力叠加。namespace 负责把进程看到的系统切成独立视图：PID namespace 让容器看到自己的进程树，NET namespace 给它独立网卡、地址和路由，MNT namespace 隔离挂载点，UTS、IPC、USER 等 namespace 则分别隔离主机名、进程间通信和用户映射。

cgroups 负责资源约束和统计。它让容器进程在 CPU、内存、IO、pids 等维度上有上限，避免一个容器把宿主机资源吃光。rootfs 则是容器看到的根文件系统，通常由镜像分层和 OverlayFS 组合而成，运行时再叠加可写层。

这三者合起来，容器才像一个独立环境：namespace 让它“看见的世界”变小，cgroups 让它“能用的资源”受限，rootfs 让它“看到的文件系统”独立。它们不是物理隔离，宿主机内核仍然是共同基础，所以安全加固、权限收紧和挂载控制仍然必须做。

## 简短回答

namespace 负责隔离视图，cgroups 负责限制资源，rootfs 和 OverlayFS 负责给容器提供独立文件系统。三者叠加后，容器看起来像独立环境，但本质还是宿主机内核上的进程。

## 实战场景

排查容器里为什么看不到宿主机上的某个目录时，先看挂载命名空间和卷挂载；排查为什么 CPU 被限速时，看 cgroup；排查为什么容器内 `ps` 和宿主机不一样时，看 PID namespace。

## 常见追问

### 追问 1：namespace 和 cgroups 哪个更重要？

两者解决的问题不同，不能互相替代。namespace 管视图隔离，cgroups 管资源限制。

### 追问 2：rootfs 和镜像是什么关系？

镜像是打包好的只读层集合，rootfs 是容器启动后看到的根文件系统视图，通常由镜像层叠加出来。

### 追问 3：容器为什么仍然能看到宿主机内核风险？

因为它本来就共享宿主机内核，只是通过 namespace 和 cgroups 做了隔离和限制，不是完整硬件虚拟化。

## 易错点

- 只说 namespace，不说 cgroups 和 rootfs。
- 把隔离视图误认为内核隔离。
- 不了解 rootfs 与镜像层、挂载命名空间之间的关系。

## 相关命令 / 配置 / 示例

```bash
lsns
docker inspect <container>
systemd-cgls
```
