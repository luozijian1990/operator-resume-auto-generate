# 实际排障中如何使用 kubectl exec，并区分命令式和声明式管理？

# 题目：实际排障中如何使用 kubectl exec，并区分命令式和声明式管理？

## 面试官考察点

- 能否在真实排障中正确、安全地使用 exec（含多容器、无 shell、debug 容器）。
- 是否理解 exec 属于命令式临时操作，不应替代声明式变更。
- 能否给出 exec 的权限和审计实践。

## 回答思路

1. 给出 exec 的实操要点和常见变体。
2. 把 exec 定位为"只读排障"，与声明式变更分开。
3. 讲权限、审计和 debug 容器等更安全的替代。

## 标准答案

实际排障中 exec 的用法要熟练。基本形式 `kubectl exec -it <pod> -- <命令>`，常见在容器里跑 `ls`、`cat`、`curl`、`ss`/`netstat`、`env`、`nslookup` 查 DNS 等。多容器 Pod 必须用 `-c <容器名>` 指定，否则默认进第一个容器、可能进错。很多精简镜像没有 bash，要退而用 `sh`；连 sh 都没有（如 distroless 镜像）时，用 `kubectl debug` 起一个临时 ephemeral 调试容器共享目标 Pod 的命名空间，带上 netshoot 之类的工具镜像，这样不用改原镜像也能排障。

关键认知：exec 进容器手敲命令属于命令式临时操作，适合"看一眼、验证一下"，绝不应该用来"修改运行态把问题压下去"。命令式管理（exec 改文件、kubectl edit、手动 scale）和声明式管理（apply YAML）的根本区别在于：命令式改动不进真相源、重建即丢、无法追溯；声明式才是可复现、可审计、可回滚的变更方式。所以 exec 进去改了配置只能是"临时止血"，事后必须把改动固化进镜像或 ConfigMap 并走正规发布，否则下次 Pod 重建就回退，还埋下配置漂移的坑。

权限和审计是 exec 的安全底线。exec 能读 Secret、改现场，等价于很高的权限，必须用 RBAC 把 pods/exec 限制给少数角色、开启 API 审计记录谁在何时 exec 了哪个 Pod。生产更推荐用日志（kubectl logs）、只读 describe、ephemeral debug 容器这类侵入性更低的方式先行排查，把直接 exec 进业务容器作为最后手段。

## 简短回答

exec 实操：`kubectl exec -it <pod> -c <容器> -- sh`，多容器要指定 -c，没 bash 用 sh，distroless 用 `kubectl debug` 起 ephemeral 调试容器。exec 是命令式临时排障，能看不能"靠它改运行态压问题"——改动重建即丢、不可追溯，要修就改镜像/ConfigMap 走声明式发布。安全上用 RBAC 限制 pods/exec、开审计，优先用 logs/describe/debug 容器等低侵入方式。

## 实战场景

线上 distroless 镜像的服务连不上下游，容器里没有任何 shell 和工具。用 `kubectl debug -it <pod> --image=nicolaka/netshoot --target=<container>` 起一个共享网络命名空间的调试容器，在里面用 curl、dig、ss 排查，定位是 DNS 解析失败。整个过程没动原镜像，排完删掉调试容器即可。

## 常见追问

### 追问 1：容器里没有 shell 怎么进去排障？

不能假设所有镜像都有 bash/sh，distroless、scratch 镜像就没有。用 `kubectl debug` 起 ephemeral 容器，它与目标容器共享进程/网络命名空间，自带工具镜像，不需要改原镜像，是排查精简镜像的标准手段。

### 追问 2：为什么 exec 改了配置重启后就没了？

因为容器是不可变的、由镜像和挂载决定。exec 改的是运行中容器的临时文件层，Pod 一旦重建就用原镜像/ConfigMap 重新生成，临时改动不在真相源里，自然丢失。要持久必须改镜像或挂载的配置对象。

### 追问 3：怎么知道谁 exec 过生产 Pod？

靠 API Server 审计日志。开启审计策略后，pods/exec 这类子资源调用会被记录，包含用户、时间、目标 Pod、命令上下文。生产对 exec 必须开审计，否则无法追责。

## 易错点

- 把 exec 当成修复手段，进去手改运行态当作"解决了问题"。
- 假设容器一定有 bash，遇到精简镜像不会用 debug 容器。
- 生产随意发放 pods/exec 权限且不开审计。

## 相关命令 / 配置 / 示例

```bash
kubectl exec -it <pod> -c app -- sh
kubectl debug -it <pod> --image=nicolaka/netshoot --target=app
kubectl logs <pod> -c app --previous          # 优先用日志而非 exec
kubectl auth can-i create pods/exec -n prod
```
