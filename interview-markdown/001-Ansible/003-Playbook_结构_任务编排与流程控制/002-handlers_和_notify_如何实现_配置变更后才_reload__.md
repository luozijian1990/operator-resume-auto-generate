# handlers 和 notify 如何实现“配置变更后才 reload”？

# 题目：handlers 和 notify 如何实现“配置变更后才 reload”？

## 面试官考察点

- 是否理解 changed 状态、notify 和 handler 的触发关系。
- 是否知道 handler 去重、执行时机和 `meta: flush_handlers`。
- 是否能避免无条件重启服务造成抖动。

## 回答思路

1. 先说明任务 changed 时才会 notify handler。
2. 再讲多个 notify 会合并，handler 默认在 play 末尾执行。
3. 最后说明立即执行、失败中断和生产 reload 策略。

## 标准答案

handlers 用于处理“某个任务发生变更后才需要执行”的动作，例如配置文件改变后 reload Nginx。普通任务通过 `notify: Reload nginx` 通知 handler；只有该任务返回 changed 时，handler 才会进入待执行队列。如果任务是 ok，没有变更，就不会 reload。

handler 默认在当前 play 的所有普通任务执行完后运行。同一个 handler 即使被多个任务 notify 多次，也只执行一次，避免多个模板文件连续变更导致重复 reload。若某些后续任务依赖 reload 后的状态，可以使用 `meta: flush_handlers` 提前执行已通知的 handler。

生产里 handler 应尽量做 reload 而非 restart，并配合配置校验。模板任务使用 `validate` 确认配置正确，再 notify reload。不要用无条件 service restart 替代 handler，否则每次执行 Playbook 都可能造成服务抖动，也破坏幂等性。

## 简短回答

任务 changed 时通过 notify 触发 handler，handler 默认在 play 末尾执行且同名只执行一次。它适合配置变更后 reload 服务，避免每次 Playbook 执行都无条件重启。

## 实战场景

Nginx 的主配置和站点配置都用 template 管理，两个任务都 notify `Reload nginx`。一次发布中即使两个文件都变更，也只 reload 一次，降低对连接的影响。

## 常见追问

### 追问 1：handler 什么时候不会执行？

通知它的任务没有 changed，或者 play 在 handler 执行前因失败中止且未做特殊处理时，handler 可能不会执行。

### 追问 2：需要马上 reload 怎么办？

在关键点使用 `meta: flush_handlers`，让已通知的 handler 立即执行。

### 追问 3：notify 名称和 handler 名称必须一致吗？

通常按 handler 的 name 匹配，也可以使用 listen 让多个 handler 监听同一个通知主题。

## 易错点

- 无条件重启服务，导致每次执行都有影响。
- 模板没有 validate，错误配置触发 reload 后服务异常。
- 忘记 handler 默认在 play 末尾执行，后续任务读到旧状态。

## 相关命令 / 配置 / 示例

```yaml
- name: Render nginx config
  ansible.builtin.template:
    src: nginx.conf.j2
    dest: /etc/nginx/nginx.conf
    validate: "nginx -t -c %s"
  notify: Reload nginx

handlers:
  - name: Reload nginx
    ansible.builtin.service:
      name: nginx
      state: reloaded
```
