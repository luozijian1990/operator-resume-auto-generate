# 如何设计一个可回滚的 Ansible 应用灰度发布 Playbook？

# 题目：如何设计一个可回滚的 Ansible 应用灰度发布 Playbook？

## 面试官考察点

- 是否能把 Inventory 分组、serial、health check、handlers、tags 和回滚串起来。
- 是否理解发布不是复制文件，还包括版本、健康检查、流量和失败策略。
- 是否能说明灰度范围、失败停止和审计。

## 回答思路

1. 先说明发布对象和目标范围：canary、批次、生产分组。
2. 再设计流程：预检、下载制品、切换版本、reload、健康检查。
3. 最后设计失败回滚、日志审计和继续扩大批次条件。

## 标准答案

灰度发布的核心是小范围、可观测、可停止、可回滚。Inventory 应有 `web_canary`、`web`、`prod` 等分组，Playbook 使用 `serial` 控制批次，执行时用 `--limit web_canary` 或先让 `serial` 第一批为 1 台。发布版本必须显式传入并记录，不能默认 latest。

流程上先做预检：确认版本号、磁盘空间、制品存在、当前版本和服务健康；再下载或解压制品到版本目录；渲染配置；切换 `current` 软链；通知 handler reload 或 restart；执行本机和负载均衡健康检查；通过后进入下一批。`tags` 可支持只跑 verify 或 rollback。

回滚设计要提前写好。发布前记录 `previous_release`，失败时用 block/rescue 切回旧软链、reload 服务并再次健康检查。对于接入负载均衡的服务，还应考虑摘流、发布、健康恢复、再挂流。最终结果要记录版本、主机、changed/failed 和健康检查结果。

## 简短回答

用 Inventory 和 `--limit` 控制灰度范围，用 `serial` 分批，流程包含预检、制品部署、配置渲染、服务 reload、健康检查。失败时通过 rescue 切回旧版本并重新验证，版本号必须显式传入和审计。

## 实战场景

订单服务发布先对 1 台 canary 执行，健康检查和错误率正常后按 10%、30%、剩余批次扩大。某批健康检查失败，rescue 自动回滚该批主机并停止后续批次。

## 常见追问

### 追问 1：为什么不能直接覆盖应用目录？

覆盖目录难回滚，也难确认当前版本。版本目录加 `current` 软链更容易切换和回退。

### 追问 2：健康检查只看进程在不在够吗？

不够。还要看端口、HTTP 健康接口、关键依赖、日志错误和监控指标，至少覆盖业务可用性。

### 追问 3：灰度发布中如何处理负载均衡？

发布前摘除或降低权重，发布并健康检查通过后再挂回，避免用户流量打到不健康实例。

## 易错点

- 不传版本号，默认部署 latest。
- 没有 previous_release，失败后无法快速回滚。
- 只做进程检查，不做业务健康检查。

## 相关命令 / 配置 / 示例

```bash
ansible-playbook deploy.yml -i inventories/prod/hosts \
  --limit web_canary -e app_version=2026.06.21
ansible-playbook deploy.yml -i inventories/prod/hosts \
  --tags rollback -e rollback_version=2026.06.20
```
