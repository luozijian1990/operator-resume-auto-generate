# 如何测试 Ansible 项目，Molecule 和幂等性测试失败代表什么？

# 题目：如何测试 Ansible 项目，Molecule 和幂等性测试失败代表什么？

## 面试官考察点

- 是否知道 Ansible 测试层次：语法、lint、check、单 Role 集成测试、幂等性。
- 是否理解 Molecule 的 create/converge/idempotence/verify/destroy 流程。
- 是否能修复幂等性失败，而不是忽略 changed。

## 回答思路

1. 先按测试层次说明从静态检查到真实执行。
2. 再讲 Molecule 如何创建临时环境并运行 Role。
3. 最后解释幂等性失败含义和常见修复方法。

## 标准答案

Ansible 项目测试应分层：`ansible-playbook --syntax-check` 检查语法，ansible-lint 检查规范，YAML lint 检查格式，`--check --diff` 预览变更，测试环境或灰度环境执行真实 Playbook，关键 Role 用 Molecule 做自动化测试。

Molecule 是 Ansible Role/Collection 测试工具。典型流程是 create 创建测试实例或容器，converge 执行 Role，idempotence 再执行一次确认没有额外 changed，verify 用 testinfra、assert 或命令验证系统状态，destroy 清理环境。它能在 CI 中提前发现包名、模板、handler、幂等性和跨发行版问题。

幂等性测试失败表示第二次执行仍然发生 changed，说明某些任务没有正确判断当前状态。常见原因包括 shell/command 每次都 changed、模板包含时间戳或随机值、lineinfile regexp 不稳定、服务无条件重启、文件权限每次被改回。修复时应使用专用模块、设置 `changed_when`、稳定模板内容、正确 regexp，并把真正需要每次执行的任务标记清楚。

## 简短回答

测试包括 syntax-check、ansible-lint、check/diff、测试环境执行和 Molecule。Molecule 会创建环境、执行 Role、验证幂等和状态。幂等性失败表示第二次执行仍 changed，需要修复任务状态判断。

## 实战场景

Nginx Role 的 Molecule idempotence 失败，排查发现模板中写入了生成时间，导致每次渲染内容不同并触发 reload。修复为只写版本号和配置变量，不写当前时间。

## 常见追问

### 追问 1：check mode 通过能代表生产一定成功吗？

不能。部分模块不完全支持 check mode，真实远端状态、权限、网络和外部依赖仍需测试环境或灰度验证。

### 追问 2：Molecule 适合测什么？

适合测 Role 的安装、配置、服务状态、幂等性和多发行版兼容，不适合完整替代生产发布验证。

### 追问 3：shell 任务如何通过幂等性测试？

优先换专用模块；否则设置 `creates/removes`、准确的 `changed_when` 和 `failed_when`。

## 易错点

- 幂等性失败时直接跳过测试。
- 只跑语法检查，不做真实 converge 和 verify。
- 在模板中加入时间戳、随机值，导致每次 changed。

## 相关命令 / 配置 / 示例

```bash
ansible-playbook site.yml --syntax-check
ansible-lint
molecule test
molecule converge
molecule idempotence
```
