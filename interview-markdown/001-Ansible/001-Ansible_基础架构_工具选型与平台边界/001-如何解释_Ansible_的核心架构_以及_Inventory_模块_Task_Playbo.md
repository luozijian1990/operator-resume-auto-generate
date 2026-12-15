# 如何解释 Ansible 的核心架构，以及 Inventory、模块、Task、Playbook、Role 之间的关系？

# 题目：如何解释 Ansible 的核心架构，以及 Inventory、模块、Task、Playbook、Role 之间的关系？

## 面试官考察点

- 是否能说清控制节点、受控节点、Inventory、模块和 Playbook 的执行链路。
- 是否理解 Ansible 无 Agent、SSH/WinRM 连接、模块临时下发和结果回收的工作方式。
- 是否能把 Role、变量、幂等模块和生产执行范围控制串起来。

## 回答思路

1. 先按控制节点到受控节点的执行链路解释整体架构。
2. 再说明 Inventory 定目标、Playbook 定流程、Task 调模块、Role 做复用。
3. 最后补充生产约束：权限、变量、幂等性、批量范围和失败统计。

## 标准答案

Ansible 的核心是控制节点通过 Inventory 找到目标主机，再按 Playbook 中的 play 和 task 顺序连接受控节点执行模块。Linux 场景通常走 SSH，Windows 场景通常走 WinRM；Ansible 不要求在受控节点常驻 Agent，而是临时传输模块或命令，在远端执行后把 JSON 结果返回控制节点。

Inventory 解决“对哪些机器执行”的问题，可以定义主机、分组、连接用户、端口、私钥和主机变量。Playbook 解决“按什么流程执行”的问题，一个 play 绑定一批 hosts，tasks 逐条调用 module，例如 package、template、service、copy。Role 是工程化封装，把 tasks、handlers、templates、files、defaults、vars、meta 等内容按目录组织，方便复用 Nginx、JDK、Node Exporter 这类标准能力。

生产里不能只背组件名。好的回答要说明 Ansible 的结果状态包括 ok、changed、failed、unreachable；幂等模块会判断远端状态，只有需要变更时才 changed；执行前要用 `--limit` 限定范围，用 `--check --diff` 预览变更，用 become 控制权限，用 handlers 在配置变更后 reload 服务。

## 简短回答

Inventory 定义目标主机，Playbook 定义执行流程，Task 调用模块完成具体动作，Role 把任务、变量、模板和 handler 封装成可复用单元。Ansible 从控制节点通过 SSH/WinRM 无 Agent 执行远端模块，并回收执行结果。

## 实战场景

批量部署 Nginx 时，Inventory 把 `web` 主机分组，Playbook 指定 `hosts: web`，Role 负责安装包、渲染配置、发布站点文件和通知 handler reload。上线时先 `--limit web_canary` 灰度，再扩大到整个 `web` 分组。

## 常见追问

### 追问 1：Ansible 为什么可以不装 Agent？

因为它通常复用 SSH/WinRM 这类已有远程管理通道，在执行时临时下发模块代码或命令，执行完成后删除临时文件并返回结果，不需要常驻进程持续监听。

### 追问 2：Task 和 Module 有什么区别？

Task 是 Playbook 里的一个执行步骤，Module 是这个步骤调用的功能单元。比如一个 task 可以调用 `ansible.builtin.package` 安装软件，也可以调用 `template` 渲染配置。

### 追问 3：Role 解决什么问题？

Role 解决 Playbook 变长、变量散乱和重复逻辑难维护的问题，把一类能力封装成标准目录，并通过 defaults 暴露可覆盖参数。

## 易错点

- 把 Playbook、play、task、role 混成同一个概念。
- 只讲 SSH 连接，不讲 Inventory 范围和变量如何影响执行。
- 以为无 Agent 就没有远端依赖，忽略 Python、sudo、网络和认证问题。

## 相关命令 / 配置 / 示例

```bash
ansible all -i inventory.ini -m ping
ansible web -i inventory.ini -m setup
ansible-playbook site.yml --check --diff --limit web_canary
ansible-galaxy init roles/nginx
```
