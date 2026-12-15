# 什么是 slash command，它和 skill 有什么区别？

# 题目：什么是 slash command，它和 skill 有什么区别？

## 面试官考察点

- 是否理解 slash command 是用户显式触发的 prompt 片段。
- 是否理解 skill 是可被模型语义触发的长期能力封装。
- 是否能按复杂度、维护性和触发方式选择扩展机制。

## 回答思路

1. 先定义 slash command 和 skill。
2. 再比较调用方式、结构、生命周期和维护方式。
3. 最后给出选择建议：新能力优先 skill，简单显式触发可保留 command。

## 标准答案

Slash command 是 Claude Code 早期常见的扩展方式，通常把一段 Markdown prompt 放在 `.claude/commands/` 下，由用户输入 `/command-name` 显式触发。它适合简单、固定、由人主动调用的动作，本质上是 prompt 片段复用。

Skill 是更结构化的能力封装，一般由 `SKILL.md` 加上可选脚本、模板、参考资料组成。它既可以由用户显式调用，也可以由模型根据任务语义自动启用。和 command 相比，skill 更适合沉淀长期流程、检查清单、团队规范和带工具脚本的复杂能力。

实际选择上，新项目应优先使用 skill，因为它可维护、可复用，也更容易和脚本、模板、参考文件一起演进。Slash command 可以保留给遗留流程，或少数必须由用户主动显式触发的一行 prompt 包装。

## 简短回答

Slash command 是用户输入 `/xxx` 后触发的一段 prompt；skill 是可由模型按语义启用的结构化能力包。简单显式动作可以用 command，长期流程、团队规范和复杂能力应优先做成 skill。

## 实战场景

团队想统一“提交前必须跑测试和生成变更摘要”时，应做成 skill，让模型在相关场景自动启用；如果只是临时生成日报模板，可以用 slash command。

## 常见追问

### 追问 1：为什么新项目不建议重度依赖 command？

因为 command 主要靠用户记得主动触发，结构也更弱。复杂流程放在 command 里会越来越难维护，模型也不容易在合适时机自动使用。

### 追问 2：skill 只能写文字说明吗？

不是。skill 可以附带脚本、模板、参考文件和示例，让模型按需读取和执行，比单纯 prompt 更适合工程化。

### 追问 3：什么时候 command 仍然有价值？

团队已有遗留 command、动作非常简单、必须由用户显式触发且不需要复杂上下文时，command 仍然可用。

## 易错点

- 把 command 和 skill 都理解成普通 prompt，忽略触发方式和工程化能力差异。
- 新流程仍大量堆 command，导致长期维护困难。
- 以为 skill 一定需要复杂脚本，其实纯流程规范也可以是 skill。

## 相关命令 / 配置 / 示例

```text
.claude/commands/review.md
.claude/skills/code-review/SKILL.md
```
