# Docker daemon 配置文件在哪里，修改后如何安全生效？

# 题目：Docker daemon 配置文件在哪里，修改后如何安全生效？

## 面试官考察点

- 知不知道 `/etc/docker/daemon.json` 是主配置文件及常配项（data-root、log-opts、live-restore 等）。
- 是否会用 `dockerd --validate` 在重启前校验配置，避免 daemon 起不来。
- 了不了解 live-restore 对重启 daemon 时在跑容器的影响。

## 回答思路

1. 给出配置文件位置和典型可配项。
2. 强调改完到生效之间的安全动作：校验、低峰、可回滚。
3. 用 live-restore 和配置冲突两个点考察生产意识。

## 标准答案

Docker daemon 的主配置文件是 `/etc/docker/daemon.json`，常配项包括 `data-root`（数据目录）、`registry-mirrors`、`log-driver`/`log-opts`（日志驱动和轮转）、`insecure-registries`、`exec-opts`、`live-restore` 等。它是 JSON 格式，daemon 启动时读取，运行期不热加载。

改这个文件最大的风险是格式或字段写错导致 dockerd 起不来——而 dockerd 起不来意味着整机容器都受影响。所以安全的修改流程是：改完先用 `dockerd --validate --config-file /etc/docker/daemon.json` 校验配置合法性，再在低峰期 `systemctl reload`（部分配置支持）或 `restart`，并提前备份好旧配置以便回滚。绝不能改完不校验就直接重启。

两个生产细节常被追问。一是 `live-restore`：开启它后，重启或升级 dockerd 时已运行的容器能继续运行不被停掉，daemon 恢复后重新接管；不开则重启 daemon 会停掉容器。生产升级前要确认是否启用以避免业务中断。二是配置来源要单一：daemon.json 和 systemd 的 docker.service 若都配了同一项（比如都设 `--data-root`）会冲突导致 daemon 启动报错；约定优先用 daemon.json，systemd unit 里不要再用 `ExecStart` 重复传相同 flag，需要覆盖就用 drop-in，保持单一来源。

## 简短回答

主配置是 `/etc/docker/daemon.json`，常配 data-root、log-opts、registry-mirrors、live-restore 等，daemon 启动时读取不热加载。安全流程：改完先 `dockerd --validate` 校验、低峰期重启、备份可回滚，否则字段写错会让 dockerd 起不来。live-restore 开了重启 daemon 不停在跑容器；配置别在 daemon.json 和 systemd 里重复，会冲突。

## 实战场景

运维给 daemon.json 加日志轮转时手抖多了个逗号，直接 `systemctl restart docker`，结果 dockerd 启动失败，整机容器全停，业务中断。回滚旧配置才恢复。事后定了规矩：任何 daemon.json 改动必须先 `dockerd --validate` 通过、低峰期操作、且开 live-restore 减少重启对容器的冲击。

## 常见追问

### 追问 1：live-restore 开启后，重启 daemon 对运行中容器有什么影响？

开启 `live-restore` 时重启或升级 dockerd，已运行的容器能继续运行不被停掉，daemon 恢复后重新接管；不开启则重启 daemon 会停掉容器。生产升级前应确认是否启用以避免业务中断。

### 追问 2：daemon.json 写错了一个字段，重启 docker 会怎样？

JSON 格式或字段非法会导致 dockerd 启动失败、服务起不来，影响整机容器；所以改完要先 `dockerd --validate --config-file` 校验，再在低峰期 reload/restart，并准备好回滚旧配置。

### 追问 3：daemon.json 和 systemd 的 docker.service 里都配了参数，谁生效？

两处配置同一项会冲突导致 daemon 启动报错；约定优先用 daemon.json，systemd unit 里不要再用 `ExecStart` 重复传相同 flag。需要的话用 drop-in 覆盖，保持单一来源避免歧义。

## 易错点

- 改完 daemon.json 不 `--validate` 就重启，字段写错导致整机 daemon 起不来。
- 没开 live-restore 就重启 daemon，在跑容器全被停掉造成业务中断。
- daemon.json 和 systemd unit 重复配同一项，启动冲突报错。

## 相关命令 / 配置 / 示例

```json
{
  "data-root": "/data/docker",
  "log-driver": "json-file",
  "log-opts": {"max-size": "100m", "max-file": "3"},
  "live-restore": true
}
```

```bash
dockerd --validate --config-file /etc/docker/daemon.json
sudo systemctl reload docker || sudo systemctl restart docker
```
