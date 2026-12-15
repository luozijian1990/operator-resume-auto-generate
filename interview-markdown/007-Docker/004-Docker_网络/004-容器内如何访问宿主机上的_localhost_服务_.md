# 容器内如何访问宿主机上的 localhost 服务？

# 题目：容器内如何访问宿主机上的 localhost 服务？

## 面试官考察点

- 是否理解容器内 `localhost` 指向容器自身，而不是宿主机。
- 是否知道 `host.docker.internal`、`host-gateway`、bridge 网关 IP 和 host 网络的差异。
- 是否能说明防火墙、服务监听地址和 Docker Desktop/Linux 行为差异。

## 回答思路

1. 先澄清容器与宿主机有不同 network namespace，`127.0.0.1` 语义不同。
2. 分别给出推荐访问方式：`host.docker.internal` 映射、bridge 网关 IP、host 网络。
3. 补充安全和排障：宿主机服务监听地址、防火墙、平台差异和最小暴露原则。

## 标准答案

容器内访问 `localhost` 访问的是容器自己的 loopback，不是宿主机 loopback。bridge 模式下要访问宿主机服务，常见做法是在 Linux 上使用 Docker 20.10+ 的 `host-gateway` 映射：启动容器时加 `--add-host=host.docker.internal:host-gateway`，容器内访问 `http://host.docker.internal:<port>`。Docker Desktop 环境通常内置了 `host.docker.internal`，但 Linux 服务器上是否可用要看版本和配置。

另一种方式是访问 bridge 网关 IP，例如默认 bridge 常见为 `172.17.0.1`，但这个地址不应在所有环境中硬编码，最好从路由或 Docker 网络配置确认。对少数 Linux 场景，也可以用 `--network host`，这时容器共享宿主机网络命名空间，容器内 `localhost` 才等于宿主机 `localhost`；代价是端口隔离消失，不适合随意使用。

还要确认宿主机服务是否允许来自容器网络访问。如果宿主机进程只监听 `127.0.0.1`，bridge 容器从网关地址访问可能被拒绝，可能需要服务监听宿主机 bridge 地址或 `0.0.0.0`，并用防火墙限制来源。排障时在容器里看路由、解析结果和 `curl -v`，在宿主机看服务监听与防火墙日志。

## 简短回答

容器内的 `localhost` 是容器自己。bridge 模式下优先用 `--add-host=host.docker.internal:host-gateway` 或确认后的宿主机网关 IP；只有明确接受弱隔离时才用 `--network host`。

## 实战场景

应用容器需要访问宿主机上临时启动的调试 API。运维给容器添加 `host.docker.internal:host-gateway`，同时把调试 API 监听在宿主机 bridge 可达地址，并通过防火墙限制只允许 Docker 网段访问。

## 常见追问

### 追问 1：为什么容器内 curl `127.0.0.1:8080` 不到宿主机服务？

因为容器有自己的网络命名空间，`127.0.0.1` 是容器 loopback。宿主机 loopback 在 bridge 容器里不是同一个地址。

### 追问 2：`host.docker.internal` 在所有 Linux 上都能用吗？

不能一概而论。Docker Desktop 通常支持；Linux Docker Engine 上常用 `--add-host=host.docker.internal:host-gateway` 显式添加，旧版本可能不支持。

### 追问 3：什么时候可以用 `--network host`？

适合少数需要直接使用宿主机网络栈的 Linux 场景，例如本机网络诊断或特定代理。生产业务使用前要评估端口冲突和隔离风险。

## 易错点

- 误以为容器内 `localhost` 总是宿主机。
- 在脚本中硬编码 `172.17.0.1`，迁移到自定义网络或 Docker Desktop 后失效。
- 宿主机服务只监听 `127.0.0.1`，却期望 bridge 容器能从网关 IP 访问。

## 相关命令 / 配置 / 示例

```bash
docker run --rm --add-host=host.docker.internal:host-gateway curlimages/curl:8.7.1 \
  curl -v http://host.docker.internal:8080/health

docker run --rm alpine ip route
ss -lntp | grep 8080
```
