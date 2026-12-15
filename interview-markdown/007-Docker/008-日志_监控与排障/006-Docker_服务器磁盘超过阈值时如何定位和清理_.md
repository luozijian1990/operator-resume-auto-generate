# Docker 服务器磁盘超过阈值时如何定位和清理？

# 题目：Docker 服务器磁盘超过阈值时如何定位和清理？

## 面试官考察点

- 是否能先定位 Docker Root Dir、分区和增长来源，而不是直接 prune。
- 能否区分镜像、停止容器、容器可写层、volume、build cache 和日志的清理风险。
- 是否知道 dangling image、unused image、日志轮转和 `--volumes` 的误删风险。

## 回答思路

1. 先确认影响范围：哪个分区超过阈值，Docker Root Dir 在哪里，业务是否已受影响。
2. 用 `docker system df -v`、`docker ps -a --size` 和日志目录检查分类定位。
3. 按风险清理并防复发：停止容器、悬空镜像、构建缓存、日志轮转；volume 和业务目录必须确认和备份。

## 标准答案

Docker 节点磁盘超过阈值时，第一步是定位而不是删除。先用 `df -h` 看哪个分区满，用 `docker info` 确认 Docker Root Dir，再用 `docker system df -v` 查看 images、containers、local volumes、build cache 占用。还要用 `docker ps -a --size` 找容器可写层异常增长，并检查默认 `json-file` 日志是否没有轮转。

清理要按风险分层。悬空镜像通常可以通过 `docker image prune` 清理；构建机上的过期 build cache 可用 `docker builder prune`，但要考虑构建缓存命中率。`docker image prune -a` 会删除所有未被容器使用的镜像，可能影响回滚。停止容器删除前要确认没有排障现场价值。volume 风险最高，`docker volume prune` 或 `docker system prune --volumes` 可能删除业务数据，必须确认无人引用、明确归属并完成备份。

如果日志是主要占用，应优先配置 daemon `log-opts` 或集中采集策略，而不是只手动截断。清理完成后用 `df -h`、`docker system df`、业务健康检查验证效果，并补齐磁盘使用率、Docker Root Dir、日志增长速率和 inode 使用率监控，避免同类问题复发。

## 简短回答

先看分区和 Docker Root Dir，再用 `docker system df -v` 区分镜像、容器、volume、build cache，用 `docker ps -a --size` 查可写层和日志。先清停止容器、悬空镜像、过期缓存；`prune -a` 和 `--volumes` 要谨慎。清理后配置日志轮转、监控和保留策略。

## 实战场景

节点 `/var/lib/docker` 到 86%，`docker system df` 显示镜像占用不高，但一个容器日志文件超过 40GB。处理时先备份故障时间段日志，和业务确认后轮转/截断，随后在 daemon.json 配置 `max-size/max-file` 并重启受影响容器验证。

## 常见追问

### 追问 1：dangling image 和 unused image 有什么区别？

dangling image 通常是无标签、无引用的镜像层；unused image 是当前没有容器使用的镜像，可能仍是回滚版本，清理风险更高。

### 追问 2：为什么不直接执行 `docker system prune -a --volumes`？

它可能删除回滚镜像、停止容器现场和未挂载但有业务数据的 volume。生产要先列清单、确认归属、备份并评估影响。

### 追问 3：磁盘清完后还要做什么？

补日志轮转、构建缓存保留策略、镜像保留策略、磁盘/inode 告警和容量趋势监控，否则问题会再次出现。

## 易错点

- 只清镜像，不查容器日志、可写层和 build cache。
- 把 `docker image prune -a` 当成无风险清理命令。
- 对 volume 归属不清就执行带 `--volumes` 的 prune。

## 相关命令 / 配置 / 示例

```bash
df -h
df -ih
docker info --format 'DockerRootDir={{.DockerRootDir}}'
docker system df -v
docker ps -a --size
docker image ls --filter dangling=true
docker container ls -a --filter status=exited
docker builder du

# 列清单并确认后再执行清理
docker image prune
docker builder prune --filter until=168h
```

```json
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "100m",
    "max-file": "3"
  }
}
```
