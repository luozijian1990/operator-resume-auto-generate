# 如何迁移 Docker 默认数据目录，风险点有哪些？

# 题目：如何迁移 Docker 默认数据目录，风险点有哪些？

## 面试官考察点

- 是否知道 Docker 默认数据目录和 `daemon.json` 的 `data-root` 配置。
- 是否能给出停机、同步、改配置、验证、回滚的安全迁移流程。
- 是否了解软链接、权限、SELinux/AppArmor、运行中拷贝和容器一致性风险。

## 回答思路

1. 先说明默认 Docker Root Dir 通常是 `/var/lib/docker`，可通过 `data-root` 修改。
2. 给出迁移步骤：停 Docker、同步数据、改配置、启动验证。
3. 补充风险控制：备份、权限、安全上下文、空间、回滚和业务停机窗口。

## 标准答案

Docker 默认数据目录通常是 `/var/lib/docker`，里面包含镜像层、容器层、网络状态、volume、本地元数据和日志等内容。迁移默认目录推荐通过 `/etc/docker/daemon.json` 配置 `"data-root": "/data/docker"`，而不是长期依赖软链接。软链接在升级、排障、权限和安全策略上更容易产生隐性问题。

安全迁移要安排停机窗口。先记录当前 `docker info`、容器清单和关键 volume，停止业务容器和 Docker daemon，确保数据目录不再变化；然后用保留权限、硬链接、xattr 的方式同步旧目录到新磁盘；修改 `daemon.json`；启动 Docker；用 `docker info` 确认 Docker Root Dir 已变化，再检查镜像、容器、volume 和业务健康。验证通过后，旧目录不要马上删除，应保留到回滚窗口结束。

风险主要来自运行中拷贝导致元数据不一致、权限或 SELinux/AppArmor 上下文错误、新磁盘挂载参数不合适、遗漏 volume 备份、配置 JSON 格式错误导致 Docker 起不来。迁移前必须有回滚路径：保留旧目录和旧配置，失败时停 Docker、恢复配置、重新指向旧数据目录。

## 简短回答

在 `daemon.json` 设置 `data-root`，迁移前停止 Docker，完整同步 `/var/lib/docker` 到新目录，重启后用 `docker info` 和业务验证。风险点是运行中拷贝、权限/安全上下文、新盘挂载和回滚缺失。

## 实战场景

系统盘被镜像和日志占满，需要迁到独立数据盘。运维先清点容器和 volume，夜间停机，rsync 到 `/data/docker`，修改 `data-root`，启动 Docker 后验证核心服务，再保留旧目录一周作为回滚依据。

## 常见追问

### 追问 1：为什么迁移前要停止 Docker？

Docker 运行时元数据、容器层和日志会持续变化，运行中拷贝可能得到不一致的数据目录。

### 追问 2：怎么查看当前 Docker Root Dir？

使用 `docker info`，查看 `Docker Root Dir` 字段。

### 追问 3：为什么不建议长期用软链接？

软链接会增加升级、排障、权限和安全策略复杂度；`data-root` 是 Docker 支持的明确配置入口。

## 易错点

- Docker 仍在运行时直接复制 `/var/lib/docker`。
- 只改 `data-root`，没处理新目录权限、磁盘挂载和安全上下文。
- 启动后只看 Docker 进程，不验证 volume、容器和业务数据。

## 相关命令 / 配置 / 示例

```bash
docker info | grep 'Docker Root Dir'
systemctl stop docker
rsync -aHAX --numeric-ids /var/lib/docker/ /data/docker/
```

```json
{
  "data-root": "/data/docker"
}
```

```bash
systemctl start docker
docker info | grep 'Docker Root Dir'
docker ps -a
docker volume ls
journalctl -u docker -xe
```
