# 探针配置错误导致的线上事故——如何从信号、日志、Events 中快速定位 readiness/liveness 失败的根因？

# 题目：探针配置错误导致的线上事故——如何从信号、日志、Events 中快速定位 readiness/liveness 失败的根因？

## 面试官考察点

- 能否区分"探针逻辑错误"（如返回了错误的状态码）和"探针配置错误"（如端口不一致、路径写错、超时设太短）。
- 是否知道用 Events + describe + exec 做三层交叉验证。
- 能否精确定位到"是哪个探针、在哪个时间点、因什么原因失败"。

## 回答思路

1. 先看外部信号：Service Endpoints 为空（readiness 失败）或 RESTARTS 飙升（liveness 失败）。
2. 用 describe 定位具体错误：哪个探针、什么时间、具体错误信息。
3. exec 进容器手工验证探针命令或端点，比对容器内实际状态。
4. 区分两类错误的修复方法。

## 标准答案

探针故障的定位遵循"信号→详情→验证"三层法。

第一层，从外部信号判断是哪个探针出了问题。RESTARTS 列持续增长 → liveness 失败。`kubectl get endpoints <svc>` 为空或缺少 Pod IP → readiness 失败。新 Pod 刚创建就 RESTARTS → 可能是 liveness `initialDelaySeconds` 不够，或是 startupProbe 没配被 liveness 提前打死。Pod 运行了很久突然重启 → liveness 周期性失败（可能依赖了波动性外部服务）。

第二层，`kubectl describe pod` 底部 Events 是核心信息源。Line 会明确写 `Liveness probe failed: HTTP probe failed with statuscode: 500`、`Readiness probe failed: connection refused` 或 `Liveness probe failed: Get "http://10.244.1.5:8080/healthz": context deadline exceeded (Client.Timeout exceeded)`。关键信息：失败类型（statuscode/connection refused/timeout）、具体的 URL 和端口、失败的次数和间隔。如果 Events 已被轮转清理，可用 `kubectl get events --field-selector involvedObject.name=<pod-name>` 从集群事件流获取历史。

第三层，exec 进容器做手工验证。如果探针是 httpGet，`kubectl exec <pod> -- curl -sv localhost:<port>/<path>` 看实际返回码。如果返回 500 → 应用自身的健康接口逻辑有问题。如果 Connection Refused → 端口没监听或监听了不同端口（`kubectl exec <pod> -- netstat -tlnp` 确认实际监听端口）。如果 Timeout → 应用 hang 住了不响应请求。手工验证还可以用 `curl --max-time <probe-timeout-seconds>` 模拟探针的超时条件。

区分两类错误。探针配置错误：端口写错了（YAML 里是 8080 但应用监听 3000）、路径写错了（`/healthz` vs `/health`）、`timeoutSeconds` 比应用响应时间短。修复方法是改 Deployment YAML 中的探针配置。探针逻辑错误：健康接口返回了错误的状态码、接口本身存在 bug、依赖了不应该依赖的外部服务。修复方法是改应用代码或调整探针检查内容。

还有一种特殊情况：探针配置正确、应用也正常，但资源压力导致探针被 CFS 限流（CPU throttling）——kubelet 执行探针命令的 CPU 时间被限制导致超时。`kubectl describe node` 或节点 `top` 可看到 CPU 压力。解决方法是给容器更多 CPU 或调整探针的 timeoutSeconds。

## 简短回答

三层定位：外部信号（RESTARTS↑=liveness，Endpoints空=readiness）→ describe Events（具体错误类型、状态码、URL）→ exec 手工验证（curl localhost 探针端点，对比实际返回）。配置错误（端口/路径/timeout）改 YAML，逻辑错误（探针检查了不该查的外部依赖）改应用代码或探针范围。特殊：CPU throttling 导致探针超时——看节点资源压力。

## 实战场景

某服务发布后所有新 Pod 不断 RESTARTS，老版本稳定。`kubectl describe` 显示 `Liveness probe failed: HTTP probe failed with statuscode: 404`。exec 进容器 curl localhost:8080/healthz 同样 404。检查新版本代码发现重构后健康检查路径从 `/healthz` 改成了 `/actuator/health`，但 Deployment YAML 里的 liveness 配置没同步更新。这是典型的"探针配置与应用代码不同步"。改了探针路径后新 Pod 正常。防止类似问题建议在 CI 中加探针路径校验——在 image build 阶段用容器内脚本验证探针路径返回 200。

## 常见追问

### 追问 1：怎么看一个 Pod 的 readiness/liveness 探针当前的实时状态？

没有直接的 kubectl 子命令显示探针实时状态。间接方法：看 `kubectl get pod <name> -o jsonpath='{.status.containerStatuses[0].state}'` 中如果有 `waiting.reason` 或 `terminated.reason` 可能会涉及探针。最直接的方法是进容器手动执行探针命令或 curl 探针端点，增加 `-v` 看详情。

### 追问 2：探针的 `timeoutSeconds` 和 `periodSeconds` 是什么关系？

`periodSeconds` 是两次探针检查之间的间隔。`timeoutSeconds` 是单次探针检查的超时时间，超过这个时间没返回结果就算失败。必须满足 `timeoutSeconds < periodSeconds`，否则前一次探针还没超时下一次探针已经要开始了。实际上 kubelet 不会并发执行同一容器的同一个探针——如果上一次探针还在执行中，下一次会跳过。

### 追问 3：怎样防止新版本探针配置错误导致线上故障？

Deployment 的 `minReadySeconds` 和 readinessProbe 配合——确保新 Pod Ready 后等一定时间才继续缩旧 Pod，给自己留观察窗口。`progressDeadlineSeconds` 设置合理值，超过时间滚动无进展则暂停。最有效的防护：灰度发布（金丝雀）——只影响一小部分流量，探针问题影响面可控。

## 易错点

- 看到 Events 有 `Liveness probe failed` 就直接改探针配置，不先 exec 验证探针端点是否真的不可用。
- 把 `failureThreshold` 理解为"总共允许失败 N 次"，实际是"连续失败 N 次才生效"——中间有一次成功计数器就重置。
- 忘记探针只有在新容器创建后才会开始生效——老 Pod 的探针配置是在容器创建时确定的，不会因为改了 Yaml 自动更新。

## 相关命令 / 配置 / 示例

```bash
# 三层定位法
# 第一层：信号
kubectl get pods -l app=web -w                     # 看 RESTARTS 列
kubectl get endpoints <svc>                        # 看 Endpoints

# 第二层：Events
kubectl describe pod <pod> | grep -A5 "Liveness\|Readiness"
kubectl get events --sort-by='.lastTimestamp' | grep <pod-name>

# 第三层：手工验证
kubectl exec <pod> -- curl -sv --max-time 5 localhost:8080/healthz
kubectl exec <pod> -- netstat -tlnp | grep <port>  # 确认实际监听端口

# 看探针配置
kubectl get pod <pod> -o jsonpath='{.spec.containers[0].livenessProbe}{"\n"}{.spec.containers[0].readinessProbe}'
```
