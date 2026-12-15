# Ansible 模块体系如何理解，常用模块和文档查询怎么用？

# 题目：Ansible 模块体系如何理解，常用模块和文档查询怎么用？

## 面试官考察点

- 是否理解模块是 Ansible 执行动作的核心单元。
- 是否熟悉常用模块分类和 `ansible-doc` 查询方式。
- 是否知道优先使用专用模块，减少不可控 shell。

## 回答思路

1. 先说明 task 调用 module，module 返回结构化结果。
2. 再按包、文件、服务、模板、用户、命令、云资源等分类举例。
3. 最后讲如何用 `ansible-doc` 查参数、返回值和示例。

## 标准答案

Ansible 的 task 本质上通常是调用一个模块。模块负责在远端或控制端执行具体动作，并返回结构化结果，例如 changed、failed、msg、rc、stdout 等。相比手写 shell，专用模块通常具备幂等性、参数校验、跨平台封装和更准确的 changed 判断。

常用模块包括：`package`/`yum`/`apt` 管软件包，`service`/`systemd` 管服务，`copy` 复制文件，`template` 渲染配置，`file` 管路径、权限和软链，`lineinfile`/`blockinfile` 修改文本，`user`/`group` 管账号，`cron` 管计划任务，`uri` 做 HTTP 检查，`debug`/`assert` 做调试和校验，`command`/`shell` 做兜底命令。云、网络、数据库等能力通常在对应 collection 中。

查询模块应使用 `ansible-doc`，例如 `ansible-doc ansible.builtin.template` 查看参数、示例、返回值和 check mode 支持。生产里选模块时要关注是否支持 check mode、diff mode、幂等性、跨发行版行为和失败返回，而不是只看能否执行成功。

## 简短回答

模块是 Ansible task 执行动作的功能单元。常用模块有 package、service、template、copy、file、user、lineinfile、uri、assert 等，查询用 `ansible-doc`。生产中优先用专用模块，减少 shell。

## 实战场景

安装 Nginx 应用 `package`，渲染配置用 `template`，校验配置用 `validate`，服务 reload 用 `service` handler，健康检查用 `uri`。只有专用模块无法表达时才用 `command` 或 `shell`。

## 常见追问

### 追问 1：command 和 shell 有什么区别？

`command` 不经过 shell 解释，不支持管道、重定向和变量展开，更安全；`shell` 经过 shell，功能更强但风险更高。

### 追问 2：为什么不建议大量使用 shell？

shell 难以判断幂等和 changed，输出解析脆弱，跨发行版差异大，失败条件也需要手工维护。

### 追问 3：如何查看模块是否支持 check mode？

用 `ansible-doc <module>` 查看 Attributes 或文档说明，也可以在测试环境运行 `--check --diff` 验证。

## 易错点

- 能用 `package`、`service`、`template` 时仍写 shell。
- 不查模块文档，参数名和状态值靠猜。
- 忽略模块是否支持 check mode 和 diff mode。

## 相关命令 / 配置 / 示例

```bash
ansible-doc -l | grep template
ansible-doc ansible.builtin.package
ansible-doc ansible.builtin.template
ansible all -m ansible.builtin.ping
```
