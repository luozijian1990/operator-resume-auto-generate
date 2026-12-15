# 一个可复用 Role 应该有哪些目录，如何用于批量加入 K8s 集群？

# 题目：一个可复用 Role 应该有哪些目录，如何用于批量加入 K8s 集群？

## 面试官考察点

- 是否熟悉 Role 标准目录和各目录职责。
- 是否能说明 defaults 与 vars 差异、templates 与 files 差异。
- 是否能把 Role 设计用于真实批量场景，例如节点加入 K8s 集群。

## 回答思路

1. 先列 Role 目录结构和职责。
2. 再讲变量入口、模板、handler、依赖和幂等性。
3. 最后用批量加入 K8s worker 节点说明 Role 设计。

## 标准答案

一个标准 Role 通常包含 `tasks/`、`handlers/`、`templates/`、`files/`、`defaults/`、`vars/`、`meta/`、`tests/`。`tasks/main.yml` 是主要任务入口；`handlers` 放 reload/restart；`templates` 放 Jinja2 模板；`files` 放无需渲染的静态文件；`defaults` 放可覆盖默认变量；`vars` 放较高优先级变量；`meta` 声明依赖和元数据。

可复用 Role 要有稳定变量接口。例如 `k8s_join` Role 可以暴露 `k8s_api_endpoint`、`k8s_join_token`、`k8s_ca_hash`、`container_runtime`、`kubelet_extra_args`。任务应幂等：检查 kubelet 是否已安装、节点是否已加入、配置是否一致，避免重复执行 `kubeadm join` 导致错误。敏感 token 用 Vault 或短期生成，不写明文仓库。

批量加入 K8s 集群时，Inventory 把新节点放到 `new_workers`，Playbook 对该组执行 Role：系统预检、关闭 swap、安装运行时和 kubelet、配置内核参数、渲染 kubelet 配置、执行 join、最后从控制端验证节点 Ready。失败时要能指出是网络、token、证书 hash、CRI 还是 kubelet 日志问题。

## 简短回答

Role 常见目录有 tasks、handlers、templates、files、defaults、vars、meta、tests。批量加入 K8s 可封装成 Role，通过变量传入 API 地址、join token 和 CA hash，并用幂等检查避免重复 join。

## 实战场景

扩容 20 台 worker 节点时，把它们加入 `new_workers` 组，执行 `k8s_worker_join` Role。Role 完成系统准备、安装 kubelet、执行 join，并在最后检查 `kubectl get nodes` 是否 Ready。

## 常见追问

### 追问 1：defaults 和 vars 有什么区别？

defaults 优先级低，适合给调用方覆盖；vars 优先级高，适合 Role 内部少量固定值，但不应滥用。

### 追问 2：templates 和 files 怎么选？

需要变量渲染用 templates；完全静态、不需要 Jinja2 处理的文件用 files。

### 追问 3：重复执行 kubeadm join 怎么避免？

先检查 kubelet 配置、节点证书或 `kubectl get node` 状态，已加入则跳过 join；必要时明确 reset 流程，不要盲目重跑。

## 易错点

- join token 明文写在 Role defaults 中。
- Role 没有幂等检查，重复 join 报错或破坏节点状态。
- 把 K8s 控制面验证和 worker 本地配置边界混乱。

## 相关命令 / 配置 / 示例

```bash
ansible-galaxy init roles/k8s_worker_join
ansible-playbook -i inventories/prod/hosts join-workers.yml --limit new_workers
```

```yaml
- name: Join worker nodes
  hosts: new_workers
  become: true
  roles:
    - k8s_worker_join
```
