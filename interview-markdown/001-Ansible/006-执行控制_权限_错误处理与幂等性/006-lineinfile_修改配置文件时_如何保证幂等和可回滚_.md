# lineinfile 修改配置文件时，如何保证幂等和可回滚？

# 题目：lineinfile 修改配置文件时，如何保证幂等和可回滚？

## 面试官考察点

- 是否理解 `lineinfile`、`regexp`、`insertafter`、`backup` 的用法。
- 是否能说明什么时候应改用 template 或 blockinfile。
- 是否关注配置校验、diff、handler 和重复插入风险。

## 回答思路

1. 先说明 lineinfile 适合管理单行配置。
2. 再讲用 regexp 锚定唯一行，设置 backup 和 validate。
3. 最后说明复杂配置应使用 template，避免正则补丁失控。

## 标准答案

`lineinfile` 适合对已有文件做单行级别的幂等修改，例如确保某个 sysctl 参数、sshd 配置项或简单 key=value 存在。关键是用 `regexp` 锚定要替换的配置项，而不是只追加 `line`，否则重复执行或原文件有注释时可能产生多行冲突。

生产修改配置应开启 `backup`，配合 `--diff` 查看变更，必要时使用 `validate` 校验新文件。修改后通过 notify 触发 handler reload，而不是无条件重启。对于一段配置用 `blockinfile`，对于完整配置文件应使用 `template`，否则大量 `lineinfile` 会让最终文件难以推断。

回滚方式可以是备份文件、版本控制模板或反向任务。更推荐把目标配置收敛到模板或明确变量中，让回滚变成切回旧变量/模板版本，而不是手工编辑远端文件。

## 简短回答

`lineinfile` 适合单行配置，必须用 `regexp` 锚定唯一项，配合 `backup`、`--diff`、`validate` 和 handler。多行或完整配置更适合 `blockinfile` 或 `template`。

## 实战场景

需要确保 `/etc/ssh/sshd_config` 中 `PermitRootLogin no`，用 `regexp: '^#?PermitRootLogin\\s+'` 替换，validate 通过后 notify reload sshd，并保留备份。

## 常见追问

### 追问 1：lineinfile 为什么容易重复插入？

没有 regexp 或 regexp 不匹配已有行时，模块会认为目标行不存在，从而追加新行。

### 追问 2：什么时候不用 lineinfile？

当配置由 Ansible 完整管理、包含多段逻辑或需要大量变量渲染时，应使用 template。

### 追问 3：如何降低修改 sshd_config 的风险？

使用 validate 校验配置，保留 backup，先 check/diff，小批量执行，并保持现有会话避免锁死。

## 易错点

- 不写 regexp，重复执行追加多行。
- 用 lineinfile 管理复杂配置文件，后期不可维护。
- 修改配置后无校验直接 restart。

## 相关命令 / 配置 / 示例

```yaml
- name: Disable root login
  ansible.builtin.lineinfile:
    path: /etc/ssh/sshd_config
    regexp: '^#?PermitRootLogin\s+'
    line: 'PermitRootLogin no'
    backup: true
    validate: 'sshd -t -f %s'
  notify: Reload sshd
```
