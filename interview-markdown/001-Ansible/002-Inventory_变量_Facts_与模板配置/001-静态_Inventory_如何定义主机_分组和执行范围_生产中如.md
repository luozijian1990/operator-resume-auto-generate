# 静态 Inventory 如何定义主机、分组和执行范围，生产中如何避免误操作？

# 题目：静态 Inventory 如何定义主机、分组和执行范围，生产中如何避免误操作？

## 面试官考察点

- 是否理解 Inventory 是 Ansible 执行目标和连接信息的来源。
- 是否能写出主机、分组、嵌套组、连接用户、端口和变量。
- 是否有生产范围控制意识，例如 `hosts`、`--limit`、灰度分组和命名规范。

## 回答思路

1. 先说明 Inventory 的作用：定义主机、组和连接变量。
2. 再给 INI/YAML 静态清单示例和常见变量。
3. 最后讲执行范围保护和多环境隔离。

## 标准答案

Inventory 是 Ansible 判断“对哪些目标执行”的基础文件，可以是 INI、YAML，也可以由脚本或插件动态生成。静态 Inventory 通常定义主机别名、IP、端口、连接用户、私钥、分组和组变量。例如 `web01 ansible_host=10.0.1.11 ansible_user=deploy`，Playbook 中的 `hosts: web` 就会匹配 `web` 组。

生产里 Inventory 不只是主机列表，还承担安全边界。常见做法是按环境拆分 `inventories/dev`、`inventories/stage`、`inventories/prod`，按服务和角色分组，例如 `web`、`api`、`db`、`canary`，并把连接参数和业务变量放到 `group_vars`、`host_vars` 中。执行时再用 `--limit` 控制子范围。

避免误操作要靠命名和流程：生产 Inventory 单独路径，Playbook 默认不写 `hosts: all` 做危险操作；高危任务要求显式传 `-l`；上线先跑 canary；执行前用 `--list-hosts` 确认目标，用 `--check --diff` 预览变更。

## 简短回答

Inventory 定义 Ansible 的目标主机、分组和连接变量。生产中要按环境隔离清单，用清晰分组、`hosts`、`--limit`、`--list-hosts` 和灰度组控制执行范围。

## 实战场景

升级 Web 集群时，Inventory 中有 `web_canary` 和 `web_all`，先对 `web_canary` 执行并验证健康检查，再扩大到 `web_all`，避免一次性影响全部生产主机。

## 常见追问

### 追问 1：主机别名和 ansible_host 有什么区别？

主机别名是 Ansible 里的 inventory_hostname，`ansible_host` 是实际连接地址。别名可稳定表达业务身份，IP 变化时只改连接变量。

### 追问 2：怎么查看某个 Playbook 会影响哪些主机？

使用 `ansible-playbook site.yml --list-hosts`，必要时再加 `--limit` 验证最终匹配范围。

### 追问 3：Inventory 里能放密码吗？

不建议明文放密码。应使用 SSH key、Vault、AWX 凭据或外部密钥系统，Inventory 只引用变量名或凭据入口。

## 易错点

- 使用 `hosts: all` 执行高危任务，未配合 `--limit`。
- dev、stage、prod 混在一个文件里，变量覆盖和误操作风险高。
- 把连接密码、sudo 密码直接写入明文 Inventory。

## 相关命令 / 配置 / 示例

```ini
[web]
web01 ansible_host=10.0.1.11 ansible_user=deploy
web02 ansible_host=10.0.1.12 ansible_user=deploy

[web_canary]
web01
```

```bash
ansible-inventory -i inventories/prod/hosts --graph
ansible-playbook -i inventories/prod/hosts site.yml --list-hosts --limit web_canary
```
