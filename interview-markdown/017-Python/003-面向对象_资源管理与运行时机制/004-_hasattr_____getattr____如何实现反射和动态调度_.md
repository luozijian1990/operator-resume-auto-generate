# `hasattr()`、`getattr()` 如何实现反射和动态调度？

# 题目：`hasattr()`、`getattr()` 如何实现反射和动态调度？

## 面试官考察点

- 是否理解运行时动态访问属性和方法。
- 是否能用于插件、任务类型和命令白名单分发。
- 是否知道反射必须控制安全边界和默认值。

## 回答思路

1. 先解释 `hasattr`、`getattr` 的作用。
2. 再给出按任务类型动态调用处理器的例子。
3. 最后强调白名单、默认值、异常和审计日志。

## 标准答案

`hasattr(obj, name)` 判断对象是否有某个属性，`getattr(obj, name, default)` 动态获取属性或方法。反射让脚本可以按配置、任务类型或插件名称选择处理逻辑，不需要写大量条件分支。

生产使用反射要有边界。不能直接把用户输入拼成方法名执行，否则可能调用到内部方法或危险操作。应维护允许调用的白名单，检查返回值是否 callable，记录任务 ID、操作者、目标对象和方法名，异常时保留错误栈用于审计和回滚。

## 简短回答

`getattr` 可按名称动态取属性或方法，适合插件式分发；生产里要加白名单、callable 检查和审计日志。

## 实战场景

运维平台按 `action=restart_service` 找到执行器方法，只有白名单中的动作才能被调用。

## 常见追问

### 追问 1：`getattr` 第三个参数有什么用？

提供默认值，避免属性不存在时直接抛 `AttributeError`。

### 追问 2：为什么不能直接执行用户传入的方法名？

会暴露内部能力，甚至调用危险方法，必须做白名单限制。

### 追问 3：反射和字典分发怎么选？

简单场景字典分发更直观；需要插件对象或类层次时反射更方便。

## 易错点

- 把外部输入直接传给 `getattr` 执行。
- 不判断属性是否 callable。
- 反射失败时只返回失败，不记录方法名和上下文。

## 相关命令 / 配置 / 示例

```python
ALLOWED = {"restart", "status"}

                    def dispatch(runner, action, host):
                        if action not in ALLOWED:
                            raise ValueError(f"forbidden action: {action}")
                        handler = getattr(runner, action, None)
                        if not callable(handler):
                            raise AttributeError(action)
                        return handler(host)
```
