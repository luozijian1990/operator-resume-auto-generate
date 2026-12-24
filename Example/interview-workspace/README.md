# 林舟的求职与面试工作台

**93 条脱敏市场样本（36 条有效） · 5 项项目素材 · 4 份定制简历 · 5 份岗位 · 42 次提交 · 8 轮模拟 · 2026 年 11 月 3 日至 12 月 19 日**

**从这里开始读：[林舟 18-Skill 全流程案例](data/applications/tide-sre/workflow.md)。** 启动后也可在工作台浏览[求职概览](http://127.0.0.1:8766/#career)、[招聘分析](http://127.0.0.1:8766/#market/shanghai-ops/overview)与[四阶段案例](http://127.0.0.1:8766/#read/applications%2Ftide-sre%2Fworkflow.md)。

| 阶段 | 按顺序打开 |
|---|---|
| 0　市场与选岗 | [市场研究（93 条样本）](data/recruiting/shanghai-ops/market.md) → [多岗排序与硬冲突](data/recruiting/shanghai-ops/ranking.md) → [#58 深挖](data/recruiting/shanghai-ops/dive-58.md) / [#1 深挖](data/recruiting/shanghai-ops/dive-1.md) / [#59 深挖](data/recruiting/shanghai-ops/dive-59.md) → [学习路线](data/recruiting/shanghai-ops/roadmap.md) |
| 1　简历准备 | [原稿](data/applications/tide-sre/preparation/01-original.md) → [项目素材](data/applications/tide-sre/preparation/02-materials.md) → [选项目](data/applications/tide-sre/preparation/03-selection.md) → [30 秒快读 + STAR + 去 AI 腔](data/applications/tide-sre/preparation/04-diagnosis.md) → [投递版](data/applications/tide-sre/preparation/05-optimized.md) |
| 2　面试备考 | [自查题单](data/applications/tide-sre/preparation/06-questions.md) → [60 条原答](data/applications/tide-sre/preparation/07-answers.md) → [逐题评分](data/applications/tide-sre/preparation/08-assessment.md) → [专项选题](data/applications/tide-sre/preparation/09-training.md) → [刷题与批改](data/applications/tide-sre/practice/report.md) |
| 3　模拟面试 | [技术一面](data/applications/tide-sre/interviews/1.yaml)（[反馈](data/applications/tide-sre/round-1.md)） → [经理二面](data/applications/tide-sre/interviews/2.yaml)（[反馈](data/applications/tide-sre/round-2.md)） → [HR 终面](data/applications/tide-sre/interviews/3.yaml)（[反馈](data/applications/tide-sre/round-3.md)） |
| 4　面试复盘 | [单题回答教练](data/applications/tide-sre/preparation/11-answer-coach.md) → [本岗位判断](data/applications/tide-sre/summary.md) → [五份申请对照](data/reports/2026-12-15-summary.md) → [下一次复测计划](data/profile/能力档案.md) |

项目自查是独立的书面训练，不计入 42 次专项提交。主线的准备材料根据现有虚构记录回溯整理；其余四份申请用于跨岗位对照。

公司、简历、投递、面试、日期与评分均为虚构教学样例。原来的两份岗位保留了通过浏览器提交的 7 条记录，另外 35 次是构造的历史样本。截图取自 Chrome。练习得分不代表真实工作能力，模拟结果不代表企业录用判断。

## 打开可交互样例

在完整仓库根目录执行以下命令，再打开 [示例首页](http://127.0.0.1:8766/)。

```sh
./Example/interview-workspace/preview.sh
```

Windows CMD / PowerShell 使用：

```bat
.\Example\interview-workspace\preview.bat
```

示例固定以 **2026 年 12 月 16 日** 为观察日。时间为虚构教学安排，保留原提交 ID 用于关联，以记录内的事件时间为准。近 30 天默认展示 27 次提交，切到全部可查 42 次。可对照 [11 月档案](data/profile/能力档案-2026-11-25.md) 查看随后新增的证据。

[打开岗位流程图](http://127.0.0.1:8766/#report/tide-sre) · [回答时间与分页](http://127.0.0.1:8766/#history) · [历史快照](http://127.0.0.1:8766/#profile)

首次启动需要安装项目依赖。示例使用临时副本，可以任意作答，Ctrl+C 退出后重启即可还原。个人数据与旧版面试记录不会被载入。端口冲突可加 `--port 8877`。

![求职工作台全景概览](screenshots/career.png)

| 招聘分析雷达图 | 投递排序与硬冲突 |
|---|---|
| [![招聘分析雷达图](screenshots/market.png)](screenshots/market.png) | [![投递排序与硬冲突](screenshots/market-ranking.png)](screenshots/market-ranking.png) |

| 单岗深挖 | 阶段学习路线 |
|---|---|
| [![单岗深挖](screenshots/market-dive.png)](screenshots/market-dive.png) | [![阶段学习路线](screenshots/market-roadmap.png)](screenshots/market-roadmap.png) |

| 项目素材库 | 多版本简历管理 |
|---|---|
| [![项目素材库](screenshots/projects.png)](screenshots/projects.png) | [![多版本简历管理](screenshots/resumes.png)](screenshots/resumes.png) |

## 核对主线如何跑通

| 四阶段案例 | 项目自查评估 |
|---|---|
| [![四阶段案例](screenshots/workflow.png)](screenshots/workflow.png) | [![项目自查评估](screenshots/assessment.png)](screenshots/assessment.png) |

在仓库根目录执行以下命令可以复验样例。

```sh
./run.sh --setup
.venv/bin/python Example/interview-workspace/verify.py
```

Windows CMD / PowerShell 使用：

```bat
.\run.bat --setup
.\.venv\Scripts\python.exe Example\interview-workspace\verify.py
```

验证脚本对照投递版、自查题单、原答和评分表，在临时目录重放专项提交、按已有分项重新计分并逐轮验证晋级，再检查跨岗位统计与档案。它不调用模型重新回答或重新做主观评分。

## 对照五份申请如何走向不同结果

| 公司与岗位 | 匹配分 | 已答 | 面试进度 | 决定性问题 |
|---|---:|---:|---|---|
| [溪桥账务 · 数据库运维](data/applications/brook-db/summary.md) | 62 | [12/12](data/applications/brook-db/practice/report.md) | 技术面未通过 | 接管前如何证明旧主不能写入？ |
| [飞梭物流 · 稳定性](data/applications/parcel-ops/summary.md) | 77 | [12/12](data/applications/parcel-ops/practice/report.md) | 经理面未通过 | 怎样从分拨截止时间推算所需吞吐？ |
| [织云协作 · 平台运维](data/applications/loom-platform/summary.md) | 77 | [11/12](data/applications/loom-platform/practice/report.md) | 待经理面 | 临时放行如何到期？另一可用区容量够吗？ |
| [潮汐集市 · 高级 SRE](data/applications/tide-sre/summary.md) | 88 | [5/15](data/applications/tide-sre/practice/report.md) | 三轮通过 | 回滚由谁决定，采集盲区与容量估算是否可验证？ |
| [栈灯云 · 可观测性](data/applications/beacon-observability/summary.md) | 68 | [2/2](data/applications/beacon-observability/practice/report.md) | 技术面待定 | 怎样限制一个租户且不影响其他租户？ |

| 节点概览 | 右侧详情 |
|---|---|
| [![节点概览](screenshots/flow.png)](screenshots/flow.png) | [![右侧详情](screenshots/drawer.png)](screenshots/drawer.png) |

| 岗位筛选 | 计划起止时间 |
|---|---|
| [![岗位筛选](screenshots/jobs.png)](screenshots/jobs.png) | [![计划起止时间](screenshots/plans.png)](screenshots/plans.png) |

| 分页回答列表 | 模拟面试记录 |
|---|---|
| [![分页回答列表](screenshots/history.png)](screenshots/history.png) | [![模拟面试记录](screenshots/interviews.png)](screenshots/interviews.png) |

## 跟着一份岗位练习

从潮汐集市的[原始 JD](data/applications/tide-sre/jd.md)、[简历](data/applications/tide-sre/resume.md)和[场景依据](data/applications/tide-sre/research.md)出发，对照[简历匹配](data/applications/tide-sre/match.md)和[计划 YAML](data/applications/tide-sre/practice/plan.yaml)。在[练习页](http://127.0.0.1:8766/#app/tide-sre/002-002-046)可以边写边用右侧工具。展开参考内容、已有笔记、历史原答或 AI 反馈后，本次作答会单独标记。手机上四个入口位于题目上方。

![在回答旁对照参考答案](screenshots/practice.png)

<details>
<summary>查看并排笔记和手机上的 AI 评价</summary>

![答题与笔记并排](screenshots/practice-notes.png)

<img src="screenshots/practice-mobile.png" width="390" alt="窄屏上方的 AI 评价面板">

</details>

### 同题两次回答，分数为何不同

打开[采集排障对比页](http://127.0.0.1:8766/#compare/016-004-008)。[第一次回答](data/questions/016-004-008/attempts/20261215210911538464-6dc4fb7a.yaml)只在 Exporter 主机检查进程和端口。换岗后，[第二次回答](data/questions/016-004-008/attempts/20261215211045935636-7b73c820.yaml)先区分抓取失败与目标消失。两次独立评分从 58 到 92，仅相隔两天，仍需延迟复测。

![左右对照五项得分、原始作答、笔记和批改](screenshots/review.png)

### 同一个疑虑怎样跨轮跟进

技术面 [Q1](data/applications/tide-sre/interviews/1.yaml) 留下回滚权限问题，经理面 [Q1](data/applications/tide-sre/interviews/2.yaml) 追问负责人失联时的安排，HR 面 [Q1](data/applications/tide-sre/interviews/3.yaml) 核实职业动机。页面下方的[疑虑记录](data/applications/tide-sre/risks.yaml)区分了已澄清、部分澄清和未解决。

![多轮判断与跨轮疑虑追踪](screenshots/interview.png)

## 从单场复盘到长期档案

[11 月复盘](data/reports/2026-11-25-summary.md)记录前两次失败。[12 月跨岗位复盘](data/reports/2026-12-15-summary.md)补上三份新申请和相反证据。技术面 3/4、经理面 1/2、HR 面 1/1，只统计结论明确的轮次，待定与未参加单列。

| 按轮次复盘 | 跨岗位报告 |
|---|---|
| [![按轮次复盘](screenshots/reports.png)](screenshots/reports.png) | [![跨岗位报告](screenshots/reader.png)](screenshots/reader.png) |

[11 月能力档案](data/profile/能力档案-2026-11-25.md)与[12 月能力档案](data/profile/能力档案.md)可以对读。38 次独立作答覆盖 27 道不同题，最近一次独立成绩达到 80 分的有 16 道。4 次参考后提交不计入独立均分。[结构化档案](data/profile/competencies.yaml)包含 21 个能力维度，一个题目可关联多个维度。

| 能力档案 | 历史快照和复测 |
|---|---|
| [![能力档案](screenshots/ability.png)](screenshots/ability.png) | [![历史快照和复测](screenshots/profile.png)](screenshots/profile.png) |

## 深色主题和手机布局

![经理面复盘深色模式](screenshots/dark.png)

<img src="screenshots/flow-mobile.png" width="390" alt="手机上的岗位流程">

<img src="screenshots/mobile.png" width="390" alt="手机宽度下分行排列的复测记录">

## 从求职概览开始

预览器调用 [career_demo.py](career_demo.py)，读取林舟的五段虚构素材所对应的录入示范。发布记录和大促预演合并，集群规模作为背景。另保留采集检查项目和标签清理草稿。演示中的上海与岗位方向偏好为教学设定，不是用户意愿。打开 [求职概览](http://127.0.0.1:8766/#career) 查看基础版与可观测性方向版。预览的资料和状态在退出时丢弃。

如有本地私有的 shanghai-ops 分析，可按 [分析说明](../../shared/recruiting/workflow.md) 显式加载。此时额外生成两个目标岗位版本。公开示例不包含私有招聘数据。
