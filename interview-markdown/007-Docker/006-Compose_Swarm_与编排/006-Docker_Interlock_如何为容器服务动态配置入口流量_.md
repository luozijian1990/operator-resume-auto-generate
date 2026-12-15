# Docker Interlock 如何为容器服务动态配置入口流量？

# 题目：Docker Interlock 如何为容器服务动态配置入口流量？

## 面试官考察点

- 是否理解 Interlock 这类 Swarm 入口代理通过监听 Docker/Swarm 事件生成反向代理配置。
- 是否能说明服务标签、负载均衡、SSL 终止和后端服务发现的关系。
- 是否知道挂载 Docker socket 或管理面权限的安全风险，以及该方案的历史/适用边界。

## 回答思路

1. 先定位 Interlock：面向 Docker Swarm 的动态负载均衡/反向代理方案。
2. 解释工作流：监听事件、读取 service 标签、生成代理后端、热更新负载均衡器。
3. 补充生产注意事项：manager 放置、Docker socket 权限、证书、回滚和替代方案。

## 标准答案

Docker Interlock 是一个面向 Docker Swarm 的动态入口流量方案，本质上是把 Swarm 服务发现和反向代理配置联动起来。服务部署时通过 label 声明域名、端口、是否启用 TLS、后端名称等信息；Interlock 监听 Docker/Swarm 事件，发现 service 创建、更新、扩缩容后，根据这些标签生成或更新负载均衡器配置，把外部请求转发到对应服务副本。

典型链路是：用户请求进入入口代理，代理按 hostname/path/TLS 规则匹配到后端服务，后端服务再通过 Swarm 网络和服务发现定位实际 task。Interlock 负责自动化配置生成，减少手工维护 Nginx/HAProxy 后端列表的成本，也支持滚动发布时动态感知服务变化。它常放在 manager 节点或能访问 Swarm API 的受控位置。

生产上要谨慎评估。Interlock 需要读取 Docker/Swarm API，很多示例会挂载 `/var/run/docker.sock`，这等同于很高的宿主机和集群控制权限，必须限制运行节点、访问权限和镜像来源。还要管理证书、默认路由、配置回滚、代理自身高可用和日志监控。现代环境也可能选择 Traefik、HAProxy/Nginx 控制器、Swarm routing mesh 或 Kubernetes Ingress，Interlock 更像是 Docker Swarm 生态里的历史性动态入口方案。

## 简短回答

Interlock 监听 Swarm 服务事件，读取服务 label，自动生成反向代理/负载均衡配置，把域名或端口流量转到对应服务。关键风险是 Docker API/socket 权限很高，必须受控部署。

## 实战场景

一个 Swarm 集群里多个 Web service 需要按域名暴露。每个 service 在 `deploy.labels` 中声明 hostname 和后端端口，Interlock 自动把新服务加入代理配置；发布新版本扩容副本时，代理后端随服务状态变化更新。

## 常见追问

### 追问 1：Interlock 和普通静态 Nginx 配置有什么差异？

静态 Nginx 需要人工维护 upstream；Interlock 从 Swarm 事件和标签生成配置，服务扩缩容或更新时可自动调整后端。

### 追问 2：为什么挂载 Docker socket 风险很高？

拥有 Docker socket 通常意味着可以创建特权容器、挂载宿主机目录或操作集群资源，相当于接近宿主机 root/集群管理员权限。

### 追问 3：服务标签配置错会怎样排查？

先看 service labels 和 Interlock 日志，再看生成的代理配置、目标服务网络、端口和 task 状态，最后用入口域名发请求验证。

## 易错点

- 把 Interlock 当成业务服务发现本身，而不是入口代理配置自动化工具。
- 无限制挂载 Docker socket，扩大集群控制面风险。
- 只部署一个入口代理实例，没有考虑代理自身故障。

## 相关命令 / 配置 / 示例

```yaml
services:
  web:
    image: nginx:1.25
    networks:
      - frontend
    deploy:
      replicas: 3
      labels:
        - "interlock.hostname=app.example.com"
        - "interlock.domain=example.com"
        - "interlock.port=80"
  interlock:
    image: ehazlett/interlock:latest
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
    networks:
      - frontend
    deploy:
      placement:
        constraints:
          - node.role == manager

networks:
  frontend:
    driver: overlay
```

```bash
docker service inspect web --format '{{json .Spec.Labels}}'
docker service ps web
docker service logs interlock
```
