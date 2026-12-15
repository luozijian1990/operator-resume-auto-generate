# 远程复制和服务器间同步如何选择 `scp`、`rsync`、`tar`？

# 题目：远程复制和服务器间同步如何选择 `scp`、`rsync`、`tar`？

## 面试官考察点

- 是否掌握 `scp` 和 `rsync` 的基本用法与差异。
- 是否能说明增量同步、权限时间保留、删除同步、限速和 dry-run。
- 是否知道跨服务器传输的网络、安全、幂等和一致性风险。

## 回答思路

1. 先按一次性复制、增量同步、归档迁移选择工具。
2. 再给出 `scp`、`rsync -a`、`tar | ssh` 的具体命令。
3. 最后说明 dry-run、校验、限速、排除规则和回滚。

## 标准答案

一次性复制小文件可用 `scp app.tar.gz deploy@10.0.0.12:/tmp/`。目录增量同步更推荐 `rsync -aHAX --numeric-ids --info=progress2 /data/app/ deploy@10.0.0.12:/data/app/`，`-a` 保留常见元数据，`-HAX` 视场景保留硬链接、ACL 和扩展属性，`--numeric-ids` 避免两端用户名映射不同。注意源目录结尾的 `/`：`src/` 表示同步目录内容，`src` 表示把目录本身放到目标下。

执行破坏性同步前先 dry-run：`rsync -an --delete /data/app/ deploy@10.0.0.12:/data/app/`。`--delete` 会删除目标端源端不存在的文件，生产使用必须先看输出。大文件跨机传输可加 `--partial --append-verify --bwlimit=50m`，断点续传并限制带宽。需要边打包边传输可用 `tar -C /data -czf - app | ssh deploy@10.0.0.12 'tar -C /data -xzf -'`。

同步不是备份。镜像同步会把误删同步到对端，所以重要目录要保留快照或历史版本。同步后用 `rsync -ani` 再跑一次确认无差异，或用 `find /data/app -type f -printf '%P\0' | sort -z | xargs -0 sha256sum` 做抽样/全量校验。脚本化同步要记录退出码、锁文件防并发、失败告警，并在 crontab 中使用绝对路径。

## 简短回答

小文件一次性复制用 `scp`，目录增量同步用 `rsync -a`，归档迁移可用 `tar | ssh`。生产同步先 `rsync -an` dry-run，谨慎使用 `--delete`，同步后做差异或校验。

## 实战场景

迁移静态资源目录时，先 `rsync -an --delete /data/static/ new:/data/static/` 看会新增和删除什么；低峰正式执行后再跑一次 `rsync -ani`，确认没有额外差异。

## 常见追问

### 追问 1：`rsync src/ dst/` 和 `rsync src dst/` 区别是什么？

`src/` 同步源目录内容到目标；`src` 会在目标下创建或同步名为 `src` 的目录。

### 追问 2：什么时候不能直接使用 `--delete`？

目标端可能有独有文件、源端不确定完整、或没有快照备份时不能直接用，否则会删除目标数据。

### 追问 3：如何避免同步任务并发执行？

用 `flock` 包住任务，例如 `flock -n /var/run/static-sync.lock rsync ...`，失败时退出并告警。

## 易错点

- 没有 dry-run 就执行带 `--delete` 的同步。
- 忽略源路径末尾 `/` 的语义。
- 认为 rsync 镜像就是备份，误删后两边都没数据。

## 相关命令 / 配置 / 示例

```bash
scp app.tar.gz deploy@10.0.0.12:/tmp/
rsync -an --delete /data/app/ deploy@10.0.0.12:/data/app/
rsync -aHAX --numeric-ids --partial --append-verify --bwlimit=50m /data/app/ deploy@10.0.0.12:/data/app/
tar -C /data -czf - app | ssh deploy@10.0.0.12 'tar -C /data -xzf -'
flock -n /var/run/app-sync.lock rsync -a /data/app/ backup:/data/app/
```
