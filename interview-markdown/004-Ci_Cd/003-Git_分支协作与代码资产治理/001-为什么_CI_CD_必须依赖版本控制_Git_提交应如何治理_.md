# 为什么 CI/CD 必须依赖版本控制，Git 提交应如何治理？

# 题目：为什么 CI/CD 必须依赖版本控制，Git 提交应如何治理？

## 面试官考察点

- 是否理解版本控制是 CI/CD 的输入事实来源，流水线必须从明确的 commit、branch 或 tag 开始。
- 能否说明提交治理、主分支保护、tag/release 和制品 digest 如何形成可追溯发布链路。
- 能否把 Git 记录与构建号、镜像版本、发布审批、回滚和事故复盘关联起来。

## 回答思路

1. 先说明 CI/CD 不能依赖"本地代码"或口头版本，必须依赖仓库中的 commit、branch、tag 作为唯一输入。
2. 再说明提交治理：小步提交、规范 commit message、关联需求/工单、MR review、主分支保护和 CI 必过。
3. 最后串起追溯链路：commit -> pipeline -> build artifact/image digest -> release tag -> 环境部署记录 -> 回滚依据。

## 标准答案

CI/CD 必须依赖版本控制，因为流水线需要一个可重复、可审计、可回放的输入。一次构建应该能明确回答：从哪个 commit 触发、合入了哪个 MR、经过哪些检查、产出了哪个制品、部署到了哪个环境。如果没有版本控制，构建输入不可确认，发布内容不可复现，回滚和事故追责都会失去依据。

Git 提交治理要保证提交小而清晰，commit message 关联需求、缺陷或变更单；主分支启用保护，禁止直接 push，合并必须经过 MR review、CI 门禁和必要的审批；发布版本用 tag 或 release 标识，并把 tag、构建号、镜像 digest、制品仓库地址和部署记录绑定。这样线上问题可以从环境版本反查到制品、流水线、commit、MR 和审批记录。

## 简短回答

CI/CD 的输入必须是 Git 中明确的 commit、branch 或 tag。提交要小步、可读、关联工单，主分支用 MR、review 和 CI 门禁保护；发布 tag 与制品 digest、部署记录绑定，才能做到可复现、可回滚、可审计。

## 实战场景

一次生产发布出现异常，运维先从发布系统查到当前环境部署的是 `v1.8.3`，再定位到对应镜像 digest、pipeline ID、Git tag 和 commit。开发根据关联 MR 和变更单确认改动范围，决定回滚到上一个 release tag，而不是临时猜测要回退哪些文件。

## 常见追问

### 追问 1：commit 到制品的追溯链在生产中怎么保证不断？

最少要落地三件事：CI 中把 commit SHA 打进镜像 label 或构建元数据；制品仓库保留 digest 与构建号的对应关系；部署系统记录当前运行的版本号、digest 和环境。缺少任意一环，线上问题定位就会断链，回滚只能靠猜。

### 追问 2：为什么主分支要保护？

主分支通常是发布制品和环境部署的来源。保护主分支可以强制 MR review、CI 通过、审批和权限控制，避免未验证代码进入可发布链路。

### 追问 3：commit message 不规范，能不能在流程上强制？

可以，但要分层。本地用 commit-msg hook（如 commitlint）做即时校验，给开发快速反馈；服务端用 pre-receive hook 或 CI 阶段做强制门禁，message 不符合规范（缺少类型前缀、未关联工单号）就拒绝合并。关键是把"关联需求/工单"做成必填校验，否则后续从 commit 反查变更原因时仍会断链。

## 易错点

- 只说"Git 能保存历史"，没有说明 CI/CD 如何从 commit/tag 触发和复现。
- 发布只记录版本号，不记录镜像 digest 或制品地址，导致无法确认实际部署内容。
- 允许本地手工打包上传生产，绕过仓库、流水线和主分支门禁。

## 相关命令 / 配置 / 示例

```bash
git fetch origin
git checkout feature/pay
git rebase origin/main
# 解决冲突并跑测试后
git add .
git rebase --continue
git push --force-with-lease

git tag -a v1.8.3 -m 'release v1.8.3'
git push origin v1.8.3
```
