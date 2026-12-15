# Ansible 是声明式还是过程式？它和可变基础设施、幂等收敛有什么关系？

# 题目：Ansible 是声明式还是过程式？它和可变基础设施、幂等收敛有什么关系？

## 面试官考察点

- 是否能区分声明期望状态、顺序任务编排和可变基础设施。
- 是否理解幂等模块如何做配置收敛。
- 是否能说明 Ansible 与不可变镜像、Terraform 等工具的边界。

## 回答思路

1. 先给判断：Ansible 常用于可变基础设施，Playbook 既有声明式也有过程式特征。
2. 再解释模块幂等和配置收敛如何减少重复执行风险。
3. 最后说明何时应改用镜像重建或 Terraform 生命周期管理。

## 标准答案

Ansible 通常属于可变基础设施实践，因为它会直接登录现有主机并修改包、文件、用户、服务和配置。它不是只替换整台机器或镜像的不可变基础设施模式。比如用 `template` 改 Nginx 配置、用 `package` 安装软件、用 `service` 重启服务，都是在原主机上收敛状态。

但 Ansible 并不等于纯过程式脚本。很多模块是声明式和幂等的，例如 `package: state=present` 表达“包应存在”，`service: state=started enabled=true` 表达“服务应启动并开机自启”。模块会检查当前状态，只有不符合期望时才变更。Playbook 本身又有明确顺序、条件、循环、handler 和错误处理，因此它同时具备状态声明和流程编排特征。

生产回答要把边界讲清楚：主机生命周期、VPC、ECS、RDS 这类云资源更适合 Terraform 管理；镜像内容固定、发布频繁的应用可以通过镜像和编排平台实现不可变交付；Ansible 更适合主机配置、初始化、批量修复、配置渲染和跨系统编排。

## 简短回答

Ansible 常用于可变基础设施，因为它直接修改现有主机。它的模块多是幂等和声明式的，但 Playbook 也有顺序任务编排，所以不能简单说成纯声明式或纯过程式。

## 实战场景

维护一批 VM 的系统参数、NTP、用户和日志采集时，用 Ansible 持续收敛很合适。若要创建或销毁 VM、VPC、安全组，应优先用 Terraform，再把生成的主机交给 Ansible 初始化。

## 常见追问

### 追问 1：Ansible 为什么不是不可变基础设施工具？

因为它通常在已有机器上修改状态，而不是每次变更都构建新镜像并替换整台实例。

### 追问 2：幂等性和声明式有什么关系？

声明式写期望状态，幂等模块负责比较实际状态和期望状态，多次执行结果一致，并减少不必要 changed。

### 追问 3：什么时候 Ansible 任务会不幂等？

过度使用 `shell`、没有 `creates/removes`、每次写入随机内容、无条件重启服务或命令总返回 changed 时，任务容易不幂等。

## 易错点

- 认为 Ansible 全部是声明式，忽略 Playbook 的执行顺序。
- 认为可变基础设施一定不可控，忽略幂等收敛和审计。
- 把 Terraform、镜像构建、Ansible 的职责混在一起。

## 相关命令 / 配置 / 示例

```yaml
- name: Ensure nginx is installed
  ansible.builtin.package:
    name: nginx
    state: present

- name: Ensure nginx is running
  ansible.builtin.service:
    name: nginx
    state: started
    enabled: true
```
