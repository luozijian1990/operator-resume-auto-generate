# 误删 `/var/run/netns` 下网络命名空间文件后如何恢复？

# 题目：误删 `/var/run/netns` 下网络命名空间文件后如何恢复？

## 面试官考察点

- 是否理解 Linux network namespace 的生命周期由进程引用维持。
- 能否说明 `/var/run/netns` 是给 `ip netns` 使用的入口，不是 namespace 本体。
- 是否能通过容器 PID 和 `/proc/<pid>/ns/net` 恢复访问入口并判断无法恢复的情况。

## 回答思路

1. 先判断容器进程是否仍在；进程还在，network namespace 通常仍存在。
2. 用 `docker inspect` 找容器主进程 PID，再把 `/proc/<pid>/ns/net` 重新链接到 `/var/run/netns/<name>`。
3. 用 `ip netns exec` 或 `nsenter` 验证网络；若进程已退出且无其他引用，就不能恢复原 namespace。

## 标准答案

`/var/run/netns` 下的文件通常是 `ip netns` 工具访问 network namespace 的命名入口，本身不是 namespace 的唯一实体。容器的 network namespace 由容器进程持有，只要容器主进程还在，`/proc/<pid>/ns/net` 仍然指向那个 namespace。误删 `/var/run/netns/<name>` 后，通常可以重新创建入口。

恢复步骤是先用 `docker inspect` 获取容器主进程 PID，确认 PID 不为 0 且进程存在。然后创建 `/var/run/netns` 目录，把 `/proc/<pid>/ns/net` 链接回一个名称，例如 `docker-<container>`。之后就可以用 `ip netns exec <name> ip addr`、`ip route` 或 `tcpdump` 继续排查网络。也可以不创建链接，直接用 `nsenter -t <pid> -n` 进入网络命名空间执行命令。

如果容器进程已经退出，且没有其他进程或 bind mount 持有该 namespace，原 network namespace 会被内核释放，这时无法按原状态恢复，只能重建容器或重新连接网络。恢复入口后要避免把名字当成生命周期管理对象，真正要关注的是持有 namespace 的进程引用。

## 简短回答

只要容器进程还在，namespace 通常没丢。用 `docker inspect` 找 PID，把 `/proc/<pid>/ns/net` 链接回 `/var/run/netns/<name>`，再用 `ip netns exec` 验证。容器进程已退出且无其他引用时，原 namespace 已释放，不能恢复。

## 实战场景

排查容器路由时误删了 `/var/run/netns/api`，但容器还在运行。通过 `docker inspect` 找到 PID，把 `/proc/$pid/ns/net` bind mount 回 `/var/run/netns/api` 后继续执行 `ip netns exec api ip route`，没有重启业务容器。

## 常见追问

### 追问 1：为什么删除 `/var/run/netns` 文件不一定影响容器网络？

因为它只是访问入口。真正的 network namespace 由内核对象和进程引用维持，容器进程还在时网络栈仍在。

### 追问 2：`ln -s` 和 bind mount 哪种更常见？

很多 `ip netns` 场景使用 bind mount 管理 namespace 入口；临时排障中符号链接到 `/proc/<pid>/ns/net` 也可用于访问。关键是确认工具在当前系统上能识别。

### 追问 3：不用 `/var/run/netns` 能进入容器网络吗？

可以，用 `nsenter -t <pid> -n <command>` 直接进入该 PID 的 network namespace。

## 易错点

- 以为 `/var/run/netns/<name>` 就是 namespace 本体，误删后立即重启业务。
- 容器已经退出还试图恢复原 namespace。
- 恢复入口后不验证 PID 是否对应目标容器，可能进入了错误 namespace。

## 相关命令 / 配置 / 示例

```bash
cid=<container_id>
pid=$(docker inspect --format '{{.State.Pid}}' "$cid")
ps -p "$pid" -o pid,comm
sudo mkdir -p /var/run/netns
sudo touch /var/run/netns/docker-$cid
sudo mount --bind /proc/$pid/ns/net /var/run/netns/docker-$cid
sudo ip netns exec docker-$cid ip addr
sudo nsenter -t "$pid" -n ip route
```
