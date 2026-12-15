# 多人协作仓库中，如何让 agentic 工作流团队化？

# 题目：多人协作仓库中，如何让 agentic 工作流团队化？

## 面试官考察点

- 是否知道团队化靠仓库资产，而不是个人聊天习惯。
- 是否能列出共享规则、skills、agents、hooks、settings 和 PR 模板。
- 是否能区分团队共享层和个人本地层。

## 回答思路

1. 先说明团队化的目标：把经验沉淀为仓库资产。
2. 列出共享层。
3. 列出个人层。
4. 说明 plugin 化的进一步方向。

## 标准答案

Agentic 工作流团队化的关键是把个人经验沉淀为仓库资产，而不是靠每个人自己记 prompt。共享层可以包括根目录 AGENTS.md 或 CLAUDE.md、`.claude/skills/`、`.claude/agents/`、`.claude/settings.json`、hooks 和 PR 模板。

AGENTS.md 负责团队硬规则，skills 负责复用流程，agents 负责独立任务角色，settings 负责权限和工具白名单，hooks 负责确定性动作。PR 模板可以要求说明 AI 参与的关键决策、验证命令和风险。

个人层则包括本地偏好文件和本机权限覆盖，通常不提交。更进一步，稳定的团队能力可以打包成 plugin，实现统一安装、统一升级和统一维护。

## 简短回答

团队化不是共享聊天记录，而是把规则、skills、agents、hooks、settings 和 PR 模板沉淀到仓库。个人偏好留在本地，稳定能力再打包成 plugin。

## 实战场景

团队规定所有后端改动必须跑测试、生成风险说明、禁止改密钥文件，可以写进 AGENTS.md，并配合 hook 和 PR 模板强制落地。

## 常见追问

### 追问 1：为什么 PR 模板也重要？

PR 模板把 AI 参与决策和验证过程显式化，便于 reviewer 审计。

### 追问 2：个人偏好为什么不提交？

个人偏好可能和团队规则冲突，也可能包含本机路径或权限设置。

### 追问 3：什么时候做 plugin？

当一套工作流已经稳定、多人复用并需要版本升级时，可以打包成 plugin。

## 易错点

- 只靠口头约定，不写仓库规则。
- 把个人偏好提交到团队仓库。
- 没有验证命令和 PR 审计记录。

## 相关命令 / 配置 / 示例

```text
AGENTS.md
.claude/skills/
.claude/agents/
.claude/settings.json
.github/pull_request_template.md
```
