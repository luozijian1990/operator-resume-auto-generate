# 新增 100 台服务器时，Prometheus 如何实现自动化监控接入？

# 题目：新增 100 台服务器时，Prometheus 如何实现自动化监控接入？

## 面试官考察点

- 是否能用 CMDB、配置管理、file_sd 或服务发现自动生成 targets。
- 是否知道标签治理、主机生命周期和下线清理。
- 是否能考虑分片、抓取压力和告警路由。

## 回答思路

1. 先说明主机侧部署和注册。
2. 再说明 Prometheus 发现和标签生成。
3. 最后补充规模、下线和验证。

## 标准答案

新增大量服务器时，不应手工修改 `prometheus.yml`。常见做法是用 Ansible/Salt/云初始化安装 node_exporter，把主机信息写入 CMDB 或资产系统，再由脚本生成 file_sd JSON；或者使用云厂商 SD、Consul、Kubernetes Node 发现等方式。Prometheus 自动加载目标文件后，通过 relabel 生成 env、region、az、role、team、hostname 等标签。

自动化接入还要覆盖下线和变更。主机退役时从 CMDB 移除并清理 file_sd，避免长期 target down；标签规范要统一，否则 Grafana、告警和容量报表无法按团队或环境聚合。上千台规模还要评估 scrape interval、series 数、Prometheus 分片和 remote_write 压力。

## 简短回答

批量主机接入应由配置管理安装 node_exporter，由 CMDB/云发现/file_sd 自动生成 targets，并通过 relabel 统一标签。还要处理下线清理、分片和告警路由。

## 实战场景

新购 100 台机器后，Ansible 安装 node_exporter，CMDB 标记业务和环境，生成 `node_targets.json`，Prometheus 自动加载并按 team 路由磁盘告警。

## 常见追问

### 追问 1：file_sd 文件变更需要重启 Prometheus 吗？

通常不需要。Prometheus 会周期性重新读取 file_sd 文件；主配置变更才需要 reload。

### 追问 2：自动接入怎么避免错误标签？

标签来源以 CMDB 或云标签为准，生成前做校验，Prometheus 侧用 relabel 规范化，CI 检查空标签。

### 追问 3：上千台服务器怎么控制压力？

调整 scrape_interval，关闭无用 collector，按业务或地域分片 Prometheus，使用 recording rule 和远程存储。

## 易错点

- 手工维护几百个 static target。
- 只自动新增，不处理下线。
- 标签没有 owner/team，告警无人接收。

## 相关命令 / 配置 / 示例

```json
[
  {"targets": ["10.0.0.10:9100"], "labels": {"env": "prod", "team": "pay", "role": "mysql"}}
]

file_sd_configs:
  - files: ["/etc/prometheus/file_sd/node_targets.json"]
```
