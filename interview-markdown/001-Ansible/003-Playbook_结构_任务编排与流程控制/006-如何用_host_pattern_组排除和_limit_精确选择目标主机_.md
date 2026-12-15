# 如何用 host pattern、组排除和 limit 精确选择目标主机？

# 题目：如何用 host pattern、组排除和 limit 精确选择目标主机？

## 面试官考察点

- 是否熟悉 Ansible host pattern，例如 `all:!controllers`。
- 是否能区分 Playbook `hosts` 和命令行 `--limit`。
- 是否有生产执行范围验证习惯。

## 回答思路

1. 先说明 host pattern 用于表达目标集合。
2. 再讲并集、交集、排除和 `--limit` 的组合。
3. 最后给执行前验证和配置部署示例。

## 标准答案

Ansible 的 `hosts` 支持 host pattern，用来从 Inventory 中选择目标主机。常见语法包括 `web`、`web:db` 表示并集，`web:&prod` 表示交集，`all:!controllers` 表示排除 controllers 组。题目中要在除 controllers 之外的所有主机上部署 `/tmp/system_info`，可以使用 `hosts: all:!controllers`。

`hosts` 是 Playbook 设计时的范围，`--limit` 是运行时进一步收窄范围。比如 Playbook 写 `hosts: all:!controllers`，执行时加 `--limit prod`，最终目标是生产环境中非 controllers 的主机。上线时通常先 `--list-hosts` 确认，再执行。

生产部署文件时还要注意内容来自 Facts 或变量，文件权限明确，必要时用 `copy` 或 `template` 模块。不要为了排除某组在任务内部写 when 跳过所有 controllers，直接在 host pattern 层排除更清晰。

## 简短回答

用 host pattern 表达目标集合，例如 `all:!controllers` 排除 controllers 组。`hosts` 定义 Playbook 范围，`--limit` 在运行时进一步收窄，执行前应用 `--list-hosts` 验证。

## 实战场景

需要给所有业务节点下发 `/tmp/system_info`，但 controllers 组运行控制面服务不能被修改。Playbook 使用 `hosts: all:!controllers`，上线时再用 `--limit prod` 限定生产环境。

## 常见追问

### 追问 1：`all:!controllers` 是交集还是排除？

是从 all 中排除 controllers 组。感叹号表示排除。

### 追问 2：`--limit` 会扩大 hosts 范围吗？

不会。`--limit` 只能在 Playbook 已匹配的主机集合上继续收窄。

### 追问 3：如何确认最终目标？

执行 `ansible-playbook play.yml --list-hosts`，并带上实际 Inventory 和 limit 参数。

## 易错点

- 以为 `--limit` 可以选中 `hosts` 没有覆盖的主机。
- 排除组写错，执行前未 `--list-hosts`。
- 在任务层用 when 大量跳过，导致执行范围不直观。

## 相关命令 / 配置 / 示例

```yaml
- name: Deploy system info
  hosts: all:!controllers
  tasks:
    - copy:
        dest: /tmp/system_info
        content: |
          host={{ inventory_hostname }}
          os={{ ansible_facts.distribution }} {{ ansible_facts.distribution_version }}
```

```bash
ansible-playbook system-info.yml -i inventories/prod/hosts --list-hosts --limit prod
```
