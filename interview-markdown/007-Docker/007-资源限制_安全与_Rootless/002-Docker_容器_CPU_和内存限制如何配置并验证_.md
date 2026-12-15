# Docker 容器 CPU 和内存限制如何配置并验证？

# 题目：Docker 容器 CPU 和内存限制如何配置并验证？

## 面试官考察点

- 是否理解 Docker 资源限制最终落到 Linux cgroups。
- 能否区分 CPU 配额、CPU 权重、CPU 绑核和内存/OOM 行为。
- 是否知道如何用 `docker stats`、`inspect`、退出码和内核日志验证限制生效。

## 回答思路

1. 先说明 CPU 和内存限制分别解决什么问题，以及不设限的生产风险。
2. 解释参数语义：`--cpus`、`--cpu-quota/--cpu-period`、`--cpu-shares`、`--cpuset-cpus`、`--memory`、`--memory-swap`、`--pids-limit`。
3. 给出验证路径：查看 HostConfig、运行压测、观察 throttling/OOM、确认监控和告警。

## 标准答案

Docker 通过 cgroups 给容器设置资源控制。CPU 方面，`--cpus=1.5` 是常用写法，等价于按 cfs quota 控制可用 CPU 时间；`--cpu-quota` 和 `--cpu-period` 可以显式表达配额，例如 `25000/100000` 约等于 0.25 个 CPU；`--cpu-shares` 是相对权重，只在多个容器竞争 CPU 时体现，不是硬限制；`--cpuset-cpus` 是绑核运行，用来减少特定场景下的调度抖动或隔离关键业务。

内存方面，`--memory` 设置容器可用内存上限，应用超过限制后可能被内核 OOM kill；`--memory-swap` 控制内存加 swap 的总量，是否可用还取决于宿主机和 daemon 配置。生产中还应加 `--pids-limit`，防止 fork 风暴把宿主机进程表耗尽。资源限制不是容量规划的替代品，过低会造成频繁 throttling、GC 抖动或 OOM，过高又失去隔离意义。

验证时不能只看启动命令。要用 `docker inspect` 确认 HostConfig 中的 NanoCpus、Memory、CpusetCpus、PidsLimit 等字段；用 `docker stats` 看实时使用；容器异常退出时检查 `docker inspect .State.OOMKilled`、退出码和内核日志。在线上还要把 CPU throttling、内存 RSS、OOM 事件纳入监控，否则限制生效后可能表现为接口超时或进程被杀。

## 简短回答

CPU 常用 `--cpus` 做硬配额，`--cpu-shares` 是竞争时的相对权重，`--cpuset-cpus` 是绑核；内存用 `--memory` 和 `--memory-swap`，进程数用 `--pids-limit`。验证看 `docker inspect`、`docker stats`、OOMKilled、退出码和宿主机日志。

## 实战场景

同一台主机上混跑批处理和在线 API。批处理容器设置 `--cpus=1 --memory=1g --pids-limit=512`，在线 API 绑到单独 CPU 集合并保留更多内存；压测时观察 API 延迟、批处理 throttling 和是否出现 OOM，再调整配额。

## 常见追问

### 追问 1：`--cpu-shares` 为什么不是硬限制？

它只是权重。CPU 空闲时容器仍可使用更多 CPU；只有多个 cgroup 同时争抢 CPU 时，权重才参与分配。

### 追问 2：容器 OOM 后怎么确认？

查看 `docker inspect <container> --format '{{.State.OOMKilled}} {{.State.ExitCode}}'`，再结合 `dmesg`、journald 或监控里的 OOM 事件确认是否被内核杀掉。

### 追问 3：为什么还要限制 pids？

内存和 CPU 限制挡不住无限 fork。`--pids-limit` 可以限制容器内进程数量，避免进程表耗尽影响宿主机和其他容器。

## 易错点

- 把 `--cpu-shares=512` 理解为固定半个 CPU。
- 只限制 CPU，不限制内存和进程数，故障仍可能拖垮宿主机。
- 看到容器退出就只查应用日志，忽略 OOMKilled、退出码和内核日志。

## 相关命令 / 配置 / 示例

```bash
docker run -d --name worker \
  --cpus=1.5 \
  --cpuset-cpus=2-3 \
  --memory=768m \
  --memory-swap=1g \
  --pids-limit=512 \
  myworker:1.2

docker stats worker
docker inspect worker --format '{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}} {{.HostConfig.PidsLimit}}'
docker inspect worker --format '{{.State.OOMKilled}} {{.State.ExitCode}}'
```
