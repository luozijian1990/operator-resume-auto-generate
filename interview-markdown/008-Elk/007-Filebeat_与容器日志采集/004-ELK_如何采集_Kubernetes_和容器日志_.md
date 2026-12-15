# ELK 如何采集 Kubernetes 和容器日志？

# 题目：ELK 如何采集 Kubernetes 和容器日志？

## 面试官考察点

- 是否能说明 DaemonSet、容器日志路径、CRI 格式和 metadata enrich。
- 是否能比较 Filebeat、Elastic Agent 和 Logstash 在 K8s 日志中的分工。
- 是否知道多行日志、日志路由、字段规范和资源隔离。

## 回答思路

1. 先说明容器日志来源和 DaemonSet 采集方式。
2. 再讲 Kubernetes metadata、解析和输出链路。
3. 最后补充多行、权限、资源和索引设计。

## 标准答案

Kubernetes 容器日志通常由容器运行时写到节点文件，例如 `/var/log/containers/*.log` 符号链接到 pod/container 日志。ELK 采集常用 Filebeat 或 Elastic Agent 以 DaemonSet 部署到每个节点，挂载容器日志目录和 registry 目录，读取 stdout/stderr 日志，解析 CRI 或 Docker JSON 格式，并通过 add_kubernetes_metadata 补充 namespace、pod、container、labels、node 等字段。

链路可以是 Filebeat/Agent 直写 Elasticsearch，也可以先写 Kafka，再由 Logstash 做复杂解析、脱敏和路由。简单 JSON 日志可在 Filebeat 或 Ingest Pipeline 中解析；复杂多行 Java 栈、特殊业务字段和多输出场景更适合 Logstash。索引设计通常按 namespace、环境、业务或日志类型路由到不同 data stream，并用 ILM 控制保留。

生产要处理多行日志、标签高基数、权限、资源限制和噪声。多行规则必须准确，否则会合并错误；不要把 pod UID、container ID 这类高基数字段作为索引名或 Loki label；DaemonSet 要设置 requests/limits，避免日志洪峰影响业务节点；还要排除 kube-system 中无价值噪声或为系统组件单独保留策略。

## 简短回答

K8s 日志通常用 Filebeat/Elastic Agent DaemonSet 读取 `/var/log/containers/*.log`，解析 CRI/Docker 格式，补充 Kubernetes metadata，再写 Kafka/Logstash/ES，并用 ILM 管理索引。

## 实战场景

生产集群为每个节点部署 Filebeat DaemonSet，按 namespace 和 app 补字段，应用日志进入 `logs-app` 数据流，系统组件日志进入独立索引并保留更短时间。

## 常见追问

### 追问 1：为什么要用 DaemonSet？

每个节点都有本地容器日志文件，DaemonSet 能保证每个节点部署一个采集器就近读取。

### 追问 2：多行 Java 栈怎么处理？

在 Filebeat 或 Logstash 配 multiline，以时间戳或日志级别作为新事件起始，规则要用样本充分验证。

### 追问 3：K8s metadata 有什么价值？

便于按 namespace、pod、deployment、container、node 查询、告警和路由，是容器日志排障的核心维度。

## 易错点

- 只采 message，不补 namespace/pod/container 元数据。
- 多行规则错误导致栈日志拆散或吞并后续日志。
- DaemonSet 没有限制资源，日志洪峰影响节点。

## 相关命令 / 配置 / 示例

```yaml
filebeat.inputs:
  - type: filestream
    id: container-logs
    paths: ["/var/log/containers/*.log"]
    parsers:
      - container: ~
processors:
  - add_kubernetes_metadata:
      host: ${NODE_NAME}
      matchers:
        - logs_path:
            logs_path: "/var/log/containers/"
```

```bash
kubectl -n logging get ds
kubectl -n logging logs ds/filebeat
```
