# 运维 / SRE 求职工作台

**先看市场在招什么人，再决定自己的哪些经历值得写。**

[新版流程与使用说明](shared/career.md) · [求职画像模板](skills/sre-career-profile/references/profile.md) · [项目盘点模板](skills/sre-project-inventory/references/projects.md) · [能力模型索引](Project-Skills/README.md)

运行工作台后从「求职概览」开始。导入岗位、确认意向、盘点经历，按岗位选择有依据的项目和技能。已拿到面试邀请时也可以直接进入岗位管理。

把一份招聘要求（JD）带进来，选择有证据的项目、练习薄弱题、完成技术面、经理面和 HR 面。下一次换岗位时，你能带走上一次的原答、面试官的疑虑，以及哪些问题已经通过复测的记录。

[快速开始](#快速开始) · [四阶段完整案例](Example/interview-workspace/data/applications/tide-sre/workflow.md) · [示例目录](Example/README.md) · [跨岗位复盘](Example/interview-workspace/data/reports/2026-12-15-summary.md) · [能力档案](Example/interview-workspace/data/profile/能力档案.md)

[![面试工作台概览，继续练习、待办和近期岗位](Example/interview-workspace/screenshots/home.png)](Example/interview-workspace/screenshots/home.png)

## 为什么要保留每一次回答

林舟在简历上写了负责监控采集，自评也选了“已掌握”。但[第一次回答](Example/interview-workspace/data/questions/016-004-008/attempts/20261215210911538464-6dc4fb7a.yaml)只检查了目标主机，没确认采集端能否看到指标。练习得了 58 分，技术一面又在同一个判断上失分。

两天后换了一份 JD，[第二次回答](Example/interview-workspace/data/questions/016-004-008/attempts/20261215211045935636-7b73c820.yaml)补上目标清单、抓取错误和恢复验证，得了 92 分。接下来有两个问题值得追问。一周后还能独立回答吗？换成多个租户共用一套采集任务，能否只处理异常租户？

这个虚构案例展示了历史记录怎样改变下一次准备。它也说明一道高分题能证明的范围很有限。

## 整体设计思路

| 想弄清的问题 | 工作台如何提供依据 |
|---|---|
| 这个岗位适合我吗？ | 把 JD 拆成具体要求，回到原始项目材料核对个人动作、规模和职责边界。缺少的经验保留为待验证项。 |
| 面试前最值得练什么？ | 将项目自查、历史低分、只有参考后回答的题和未解决的面试疑虑对照新 JD，优先选择相关问题。 |
| 哪个判断影响了面试结果？ | 逐轮保存原答和反馈，追踪后续追问是否澄清了疑虑。技术、经理和 HR 分开评价。 |
| 练习以后有进步吗？ | 对比同题独立作答、间隔复测和换场景表现。档案快照标出覆盖范围、样本量和新证据。 |

**Web 负责练习和阅读。** 浏览器按需加载列表、原答与报告。日常答题、记笔记和回看历史无需调用模型。

**Python 负责保存和计算。** Markdown 与 YAML 留在本地。题号将同一道题的多次提交串起来，申请 ID 将同一岗位的简历、题单与面试关联起来。原答和评分分开保存，报告可以重新生成。

**Skill 负责理解和判断。** 你主动调用时，AI 根据授权材料分析技术水平、项目经历、知识盲区、表达习惯和不同岗位的面试表现。系统通过读取记录延续上下文，不依赖模型永久记忆。使用外部 AI 时，所选材料可能由对应工具处理。

## 看一次完整训练

示例有 5 份申请、42 次专项提交和 8 轮模拟面试。主线另含 60 道书面自查。运行 `./Example/interview-workspace/preview.sh`（Windows 使用 `.\Example\interview-workspace\preview.bat`）后打开[流程图](http://127.0.0.1:8766/#report/tide-sre)，在临时副本中体验。点击下图可看原图。

| 四阶段求职流程 | 节点摘要与详情 |
|---|---|
| [![四阶段求职流程](Example/interview-workspace/screenshots/flow.png)](Example/interview-workspace/screenshots/flow.png) | [![节点摘要与详情](Example/interview-workspace/screenshots/drawer.png)](Example/interview-workspace/screenshots/drawer.png) |

| 独立作答与辅助面板 | 同题两次回答对比 |
|---|---|
| [![独立作答与辅助面板](Example/interview-workspace/screenshots/practice.png)](Example/interview-workspace/screenshots/practice.png) | [![同题两次回答对比](Example/interview-workspace/screenshots/review.png)](Example/interview-workspace/screenshots/review.png) |

| 模拟面试时间与结果 | 跨轮疑虑追踪 |
|---|---|
| [![模拟面试时间与结果](Example/interview-workspace/screenshots/interviews.png)](Example/interview-workspace/screenshots/interviews.png) | [![跨轮疑虑追踪](Example/interview-workspace/screenshots/interview.png)](Example/interview-workspace/screenshots/interview.png) |

| 跨岗位复盘 | 档案快照与复测 |
|---|---|
| [![跨岗位复盘](Example/interview-workspace/screenshots/reader.png)](Example/interview-workspace/screenshots/reader.png) | [![档案快照与复测](Example/interview-workspace/screenshots/profile.png)](Example/interview-workspace/screenshots/profile.png) |

## 工作流

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/job-search-workflow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/job-search-workflow-light.svg">
  <img alt="从市场研究到面试验证" src="docs/job-search-workflow-light.svg">
</picture>

[市场与画像](docs/career-market.svg) · [项目与简历](docs/career-resume.svg) · [投递与验证](docs/career-interview.svg)

总图展示常见路径。简历分析可以独立完成，学习与投递可以同时推进。项目自查和单题辅导均可跳过，复盘只聚合原始问答。

流程图维护：[Archify 源文件](docs/job-search-workflow.workflow.json) · [自适应主题 SVG](docs/job-search-workflow.svg) · [更新说明](docs/workflow-diagram.md)。README 使用浅色、深色两份 SVG，更新时需一起导出。

十八个 Skill 统一使用 `sre-` 前缀，可以独立使用，也可以串成完整流程：

| Skill | 什么时候用 | 主要产出 |
| --- | --- | --- |
| [`sre-career-profile`](skills/sre-career-profile/SKILL.md) | 初次求职、修改或续期 | 有效期、偏好和硬性条件 |
| [`sre-project-inventory`](skills/sre-project-inventory/SKILL.md) | 盘点零散素材，深挖重点项目 | 项目库、证据边界和候选顺序 |
| [`sre-job-market-analysis`](skills/sre-job-market-analysis/SKILL.md) | 分析浏览样本 | 岗位清洗、技能统计与雷达图 |
| [`sre-application-ranker`](skills/sre-application-ranker/SKILL.md) | 比较候选岗位 | 投递优先级、门槛与待确认问题 |
| [`sre-job-deep-dive`](skills/sre-job-deep-dive/SKILL.md) | 针对一份 JD 准备 | 简历证据、相似岗位面试与复测 |
| [`sre-learning-roadmap`](skills/sre-learning-roadmap/SKILL.md) | 规划学习顺序 | 差距矩阵、阶段任务与验收 |
| [`sre-resume-analyzer`](skills/sre-resume-analyzer/SKILL.md) | 已有简历，只分析优点与不足，或拆解参考简历写法 | 有原文依据的独立报告、优先补充事实；无需 JD、不改写 |
| [`sre-resume-project-selector`](skills/sre-resume-project-selector/SKILL.md) | 有完整 JD，需要从真实项目素材中选择组合 | 项目组合、顺序与表达重点建议 |
| [`sre-resume-generator`](skills/sre-resume-generator/SKILL.md) | 没有简历，需要从经历开始整理 | 技术演进、业务痛点两种视角的项目描述 |
| [`sre-resume-optimizer`](skills/sre-resume-optimizer/SKILL.md) | 已有简历，明确需要优化改写或 JD 匹配诊断 | 诊断报告、用户确认后的优化版简历 |
| [`sre-resume-humanizer`](skills/sre-resume-humanizer/SKILL.md) | 简历太模板化、太像 AI | 风险诊断、用户确认后的去 AI 版简历 |
| [`sre-resume-project-questions`](skills/sre-resume-project-questions/SKILL.md) | 简历完成后自查项目，或已填好自查回答 | 四级 Markdown 双视角题单、逐题评分与准备度建议；不涉及 JD |
| [`sre-interview-practice`](skills/sre-interview-practice/SKILL.md) | 根据 JD 选题，分专题备考 | 带原始 JD 的离线刷题页和 YAML 计划 |
| [`sre-interview-practice-review`](skills/sre-interview-practice-review/SKILL.md) | 批改待评回答 | 分项评分、理解偏差与岗位练习报告 |
| [`sre-competency-profile`](skills/sre-competency-profile/SKILL.md) | 查看长期变化 | 可追溯的能力档案和复测建议 |
| [`sre-mock-interview`](skills/sre-mock-interview/SKILL.md) | 技术面、部门经理面、HR 面 | 单场演练或按申请连续面试、模拟晋级结论 |
| [`sre-interview-answer-coach`](skills/sre-interview-answer-coach/SKILL.md) | 某道回答讲不清、项目自查后需要训练，或复盘已有面试题 | 已覆盖/合理展开/真正缺失、30/90 秒表达版本、面试口语去模板化 |
| [`sre-interview-summary`](skills/sre-interview-summary/SKILL.md) | 按岗位回顾各轮，或聚合多次面试 | 单轮、单岗位和跨岗位复盘 |

## 从浏览样本到招聘分析

用 [BOSS 采集插件](boss-assistant/) 下载 JSON，在仓库中调用 `$sre-job-market-analysis` 并提供文件路径和目标方向。按需继续投递比较、单岗深析和学习规划。统计脚本需要 Node.js 和工作台 Python 环境。[数据契约与命令](shared/recruiting/workflow.md)说明如何保存和校验分析。启动工作台后打开「求职 → 招聘分析」。标签和职位描述只表示样本中提到的内容，不代表市场总体。

## 快速开始

### 本地面试练习室

在完整仓库根目录运行 `./run.sh`（macOS / Linux）或 `.\run.bat`（Windows CMD / PowerShell）。首次自动选择 Python 3.10+，在项目内创建 `.venv` 并安装依赖，之后复用。可用 `PYTHON=python3.12 ./run.sh` 指定解释器；Windows 可在 CMD 中先执行 `set "PYTHON=C:\Python312\python.exe"`，或在 PowerShell 中执行 `$env:PYTHON='C:\Python312\python.exe'`。默认自动打开 [本地页面](http://127.0.0.1:8765)，可用 `./run.sh --no-browser --port 8766` 换端口。Ctrl+C 停止服务。仅安装依赖用 `./run.sh --setup`。Windows 使用相同参数，例如 `.\run.bat --no-browser --port 8766` 或 `.\run.bat --setup`。

1. 点“新增岗位”，粘贴完整 JD。真实流程按技术、经理、HR 顺序晋级，专项训练允许跳轮。已有离线计划可从首页导入；只导入计划，不读取浏览器中的旧自评或笔记。
2. 复制页面提供的岗位 ID，在 AI 助手中说“使用 $sre-interview-practice 为已有岗位 <ID> 选 30 道题并挂载计划”。也可直接给 Skill 一份新 JD，自动生成申请。刷新页面开始练习。
3. 在中间作答，右侧切换参考答案、历史回答、笔记和 AI 评价。窄屏下入口固定在题目上方。只看折叠目录不影响独立作答。查看参考正文、历史原答、已有笔记或评分内容会标记为参考后作答。等待“已保存到本地”后可切题，提交后原答冻结，笔记保留。
4. 在助手中说“使用 $sre-interview-practice-review 批改岗位 <ID> 的待评回答”，随后刷新查看分数。用“$sre-mock-interview 对岗位 <ID> 开始一面，使用我指定的简历”，下次可继续二面或 HR 面。只使用模拟判断。
5. 用“$sre-interview-summary 复盘岗位 <ID>”或“$sre-interview-summary 对比历史各轮表现”，再用“$sre-competency-profile 更新我的能力档案”。刷新后在能力档案与面试复盘页查看。

网页不自动调用模型。运行 Skill 时由所用 AI 工具读取必要材料。浏览器版数据写入 `data/`，本机明文保存，无登录，适用于可信单人环境。备份时同时保留题库、data、原有 interviews 和离线计划。数据布局见[训练契约](shared/training.md)。验证命令为 `.venv/bin/python -m unittest discover -s web -v`。

### 时间和历史范围

列表默认查询最近 30 个自然日，支持 7 天、90 天、半年、全部和自定义日期。岗位与计划按最近活动筛选，默认保留未结束的申请。回答按提交时间，面试按结束时间。翻页后进入详情再返回会恢复原来的条件和位置。错题、收藏、未批改待办、全局搜索和同题历史可以跨越默认窗口。

首页的统计区分近期活动和长期待办。能力覆盖使用全量证据，复测趋势可单独筛选。旧材料没有可靠的生成时间会显示“时间未记录”，可在全部时间查看。面试起止跨度含停顿。报告按统计截止时间提示之后新增的回答、评分与面试，点击按钮即可复制更新指令。

### 独立使用 Skill

简历及旧版单场面试流程无需启动服务。使用支持 Skill 的 AI 编程助手打开仓库，然后直接描述你的任务。PDF 输入需要可用的文本提取或 OCR 工具；题单结构校验脚本使用 Python 3。

### 按 JD 离线刷题

在完整仓库中使用 [sre-interview-practice](skills/sre-interview-practice/SKILL.md)，例如“根据下面的 JD，从题库选 30 道题，重点练 Kubernetes 调度和告警降噪”，随后贴上 JD。Skill 从[题库索引](interview-markdown/index.md)选题并生成 `interview-practice/<计划 ID>/plan.yaml` 和 `index.html`。首次生成需要 Python 3、PyYAML 和 Mistune。

双击 HTML 即可练习。用左右键切题，A 展开或收起标准答案，1、2、3 分别标记不会、模糊、已掌握，再按一次取消。进度与笔记保存在当前浏览器，移动文件前先导出 JSON。JD 原文内嵌在页面中，请妥善保管。

### 1. 选择起点

只想分析已有简历时：

```text
使用 sre-resume-analyzer 分析 resumes/my-resume.md。
指出值得保留的优点、优先处理的不足，并引用原文说明原因和补充方向。
不结合 JD，不改写简历。
```

报告默认在对话中交付；要求保存时写入 `resumes/analysis/`，不覆盖原简历。参考简历只用于提炼写法，不移植经历或成果。

没有简历时：

```text
我有 5 年运维经验，准备投递 SRE 岗位。
请先收集我的技术栈和真实项目经历，再帮我生成简历项目描述。
```

已有简历和完整 JD 时：

```text
请使用 resumes/my-resume.md 和下面这份 JD 做匹配度诊断。
先告诉我问题和建议改动范围，不要直接修改文件。
```

想先检查自己能否讲清简历项目时：

```text
使用 sre-resume-project-questions，基于 resumes/my-resume.md 的项目明细出题，不结合 JD。
每个项目业务、技术视角各 15 题，输出四级 Markdown，留出回答位置。
```

填写后继续：

```text
使用 sre-resume-project-questions，评估我填写的 resumes/project-prep/项目问题.md。
原简历是 resumes/my-resume.md。请逐题评分，生成独立报告，建议我是否可以进入 JD 模拟面试。
```

某题需要帮助时：

```text
使用 sre-interview-answer-coach，辅导 resumes/project-prep/项目问题.md 中
“项目原名 / 技术视角 / 第 3 题”，原简历是 resumes/my-resume.md。
读取题目和我的完整回答，判断是没讲清、需要补课还是事实待澄清，再给训练建议。
```

训练后用自己的话重新回答，保留旧回答，并将新版题单交给 `sre-resume-project-questions` 重新评估。coach 的推荐版本不会直接计入评分。

想直接练面试时：

```text
请基于我的简历和目标 JD 做一场 SRE 模拟面试。
按真实面试节奏逐题提问，并把回答和卡壳点记录下来。
```

### 2. 按检查点确认

几个 Skill 都有明确的人工确认点：

- 生成简历前，先确认经历、技术栈与所选项目
- 优化或去 AI 化前，先看诊断并确认改写范围
- 简历与 JD 匹配度偏低时，由你决定是否继续面试
- 跨场总结前，由你选择需要纳入的面试记录

这些检查点用于避免模型擅自改动事实或拿错文件。

### 3. 继续下一环

```text
已有简历 → sre-resume-analyzer → 优点与不足报告（可独立结束）
                                  ↓ 用户选择优化
sre-resume-generator / sre-resume-optimizer
                 ↓
       [sre-resume-humanizer]
                 ↓
   [sre-resume-project-questions]
      出题 → 填写 → 回答评估
                 ↔ [sre-interview-answer-coach]
                    选题诊断与训练；用户重答后回到自查评估
                 ↓
          sre-mock-interview × N
                 ↓
       ┌─────────┴─────────┐
       ↓                   ↓
[sre-interview-answer-coach]  sre-interview-summary
       ↓                   ↓
   表达训练              能力补课
       └─────────┬─────────┘
                 ↓
        补课后再次模拟面试
```

`sre-resume-project-questions` 是可选的项目自查环节，不要求 JD；准备度建议不构成模拟面试的强制门槛，也不替代 JD 匹配度评分。题单、用户回答及独立评估报告保存在 `resumes/project-prep/`，不会写入模拟面试记录。

`sre-interview-answer-coach` 是可选的单题纵向复盘，也可以接在项目自查评估之后，按核心问题和具体缺口选题。它从原题单读取完整回答，评估报告只辅助定位；表达压缩可展开，知识或实操缺口需补课练习，事实矛盾先核实。内置的面试口语检查减少客套开场、空泛总结和机械三段式，保留技术细节、职责边界和事实证据。它不是 `sre-interview-summary` 的前置条件；两者都可以直接读取 `interviews/`。`sre-interview-summary` 可以单独复盘一个岗位，旧版跨场聚合需要至少两场已完成的面试。

## 产出示例

以下示例使用虚构候选人，可按训练目标查看对应产出。

| 产出 | 示例 |
| --- | --- |
| 本地练习室完整流程 | [五份 JD、42 次作答、8 轮模拟与能力档案](Example/interview-workspace/README.md) |
| 独立简历分析（含虚构输入） | [示例-简历分析_陈同学.md](Example/示例-简历分析_陈同学.md) |
| 技术演进视角简历 | [示例-简历_张三-技术视角.md](Example/示例-简历_张三-技术视角.md) |
| 业务痛点视角简历 | [示例-简历_张三-业务痛点视角.md](Example/示例-简历_张三-业务痛点视角.md) |
| 字节 SRE 模拟面试记录 | [示例-面试记录_字节-sre-p6.md](Example/示例-面试记录_字节-sre-p6.md) |
| 阿里 SRE 模拟面试记录 | [示例-面试记录_阿里-sre-p7.md](Example/示例-面试记录_阿里-sre-p7.md) |
| 两场面试聚合复盘 | [示例-面试总结_张三.md](Example/示例-面试总结_张三.md) |

项目还提供 [10 个运维项目模板](Example.md)，覆盖监控告警、自动化运维、CI/CD、事件管理、变更管理、容量优化、高可用、度量体系、配置管理和日志分析。模板中的数字仅用于展示可采集的指标口径，不能复制到真实简历中。

<details>
<summary><strong>查看项目方向与推荐模板</strong></summary>

| 方向 | 推荐项目 |
| --- | --- |
| 监控运维 | 监控告警智能化平台、日志分析与故障定位平台 |
| 发布运维 | CI/CD 流水线与发布策略、变更管理规范化 |
| 平台运维 | 自动化运维平台、CMDB 与配置管理中心 |
| SRE | 事件管理体系、高可用与灾备、运维度量体系 |
| 成本运维 | 容量管理与成本优化 |

</details>

## 核心设计

### 先了解简历写得怎样

`sre-resume-analyzer` 同时分析优点与不足，每项引用原文说明依据。STAR 用于检查背景、目标、行动与结果的联系，不要求每条四段式或所有成果都带数字。报告区分明确问题、证据不足与待核实事项；“简历未体现”不等于“候选人不会”。报告本身即完整产出，不自动进入改写、项目自查或面试。

### 先检查能否讲清自己的项目

`sre-resume-project-questions` 不引入 JD，依据项目背景、职责、实施和成果生成业务、技术双视角问题。仅列在技术栈中、项目明细没有展开的工具不单独出题；默认每视角 15 题，材料不足时补充信息或减少题数。

题单使用“清单 → 项目 → 视角 → 问题”四级 Markdown，每题下方留出回答位置。填写后生成独立评估报告，区分已评分、未回答、待澄清和题目不适用，并结合核心问题给出准备度建议。该建议不等于 JD 匹配度，也不会自动启动或阻止模拟面试。
如果回答主要是表达压缩或模板化，可以把指定题目交给 `sre-interview-answer-coach`；它只重排和展开已有内容，不补造经历。

### 用多场数据识别真正的短板

每场模拟面试都会形成一份结构化记录。只有某个卡壳点在不同面试中反复出现，它才更可能是稳定问题，而不是一次状态波动。因此，单场记录负责保存事实，跨场总结负责形成结论。

### 用 L1 / L2 / L3 判断能力深度

`sre-mock-interview` 按三层逐步追问：

| 层级 | 关注点 | 判断内容 |
| --- | --- | --- |
| L1 · 基础认知 | 整体理解 | 是否建立了完整的技术认知地图 |
| L2 · 深入细节 | 实践经验 | 是否真的落地过，能否说明工具、参数与踩坑 |
| L3 · 边界场景 | 技术边界 | 能否处理异常场景、性能极限和方案权衡 |

聚合复盘会计算各层的穿透率，比单一总分更容易看出“知道概念”和“能够处理生产问题”之间的差距。

### 保留事后无法还原的原始信息

面试记录会保留用户的卡壳原话，不把它改写成笼统的“不熟悉 Kubernetes”。这是定位知识缺口、表达问题和简历承接风险的重要证据。已经标记为 `completed` 的记录会被冻结，聚合分析只生成新文件，不回写历史记录。

### 统一匹配度与数据契约

`sre-resume-optimizer` 和 `sre-mock-interview` 共用 [简历-JD 匹配度评分契约](shared/match-scoring.md)，避免不同 Skill 使用不同口径。面试记录与跨场总结则统一遵循 [面试数据契约](interviews/SCHEMA.md)，确保历史数据可以持续聚合。

## 真实性与隐私边界

- 所有项目、工具、规模、指标和结果都应来自用户提供的事实
- `参与`、`协助`、`负责`、`主导` 等职责等级不会被擅自升级
- 没有量化数据时先追问统计口径，不使用模板里的示例数字
- 去 AI 化的目标是恢复自然、可信、可追问的表达，不是规避检测
- 已命中且有事实支撑的 JD / ATS 关键词会受到保护
- 真实简历默认写入 `resumes/`，项目自查题单、回答及评估报告写入 `resumes/project-prep/`；面试记录写入 `interviews/`，单题辅导结果写入 `coaching/`
- 上述三个数据目录中的个人产出已通过 `.gitignore` 排除，默认不入库；`interviews/SCHEMA.md` 和 `coaching/SCHEMA.md` 等公共契约仍纳入版本管理

> [!WARNING]
> 简历和面试记录可能包含姓名、公司经历、联系方式及卡壳原话。分享文件或修改 `.gitignore` 前，请先检查并脱敏。

## 项目结构

```text
operation-resume-auto-generate/
├── skills/                    # 十八个 Skill 的唯一维护目录
│   ├── sre-resume-analyzer/
│   ├── sre-resume-project-selector/
│   ├── sre-resume-generator/
│   ├── sre-resume-optimizer/
│   ├── sre-resume-humanizer/
│   ├── sre-resume-project-questions/
│   ├── sre-career-profile/
│   ├── sre-project-inventory/
│   ├── sre-job-market-analysis/
│   ├── sre-application-ranker/
│   ├── sre-job-deep-dive/
│   ├── sre-learning-roadmap/
│   ├── sre-competency-profile/
│   ├── sre-interview-practice-review/
│   ├── sre-interview-practice/
│   ├── sre-mock-interview/
│   ├── sre-interview-answer-coach/
│   └── sre-interview-summary/
├── web/                       # 本地服务、页面、训练数据工具和测试
├── data/                      # 本地私有训练记录，Git 忽略
├── run.sh                     # 创建项目虚拟环境并启动
├── run.bat                    # Windows 环境安装与启动
├── interview-markdown/        # 题库与 index.md
├── interview-practice/        # 本地计划与离线页面，Git 忽略
├── Project-Skills/            # 44 份原有模型与 16 张现代工程能力卡
├── Example/                   # 虚构候选人的端到端产出示例
├── Example.md                 # 10 个运维项目模板
├── shared/
│   └── match-scoring.md       # 简历-JD 统一评分口径
├── coaching/                  # 单题 coaching 产出
├── interviews/
│   └── SCHEMA.md              # 面试记录与聚合总结的数据契约
├── resumes/                   # 真实简历与改写产出，默认不入库
│   ├── analysis/              # 独立简历分析报告
│   └── project-prep/          # 项目题单、用户回答与独立评估报告
├── docs/                     # 流程图 Archify 源文件、SVG 与更新说明
├── .codex-plugin/plugin.json # Codex 插件入口，自动发现 skills/
├── .agent/skills/             # Gemini / Antigravity 入口
├── .claude/skills/            # Claude 入口
└── .workbuddy/skills/         # WorkBuddy 项目级入口
```

`skills/` 是唯一维护位置。Codex 插件从该目录发现 Skill；保留的 `.agent/skills/`、`.claude/skills/` 与 `.workbuddy/skills/` 通过符号链接提供兼容入口。

## AI 工具适配

| AI 工具 | Skill 入口 |
| --- | --- |
| Claude Code / Claude.ai | `.claude/skills/` |
| Codex | `.codex-plugin/plugin.json` → `skills/` |
| Gemini / Antigravity | `.agent/skills/` |
| WorkBuddy | `.workbuddy/skills/`（项目级，工作区内自动加载） |
| 不支持 Skill 协议的工具 | 直接将 `skills/*/SKILL.md` 作为提示词使用 |

仓库根目录中的 `resume-prompt.md` 和 `interview-prompt.md` 是早期单文件提示词，主要用于兼容不支持 Skill 协议的工具。新流程以 `skills/` 中的版本为准。

## 详细文档

- [求职闭环流程](求职闭环流程.md)：从 JD 研究、简历改写到模拟面试和补课的完整思路
- [项目模板](Example.md)：10 类运维项目及其指标口径
- [能力模型](Project-Skills/)：组织成熟度与个人工程证据分开核对
- [匹配度评分契约](shared/match-scoring.md)：简历与 JD 的 6 维评分规则
- [面试数据契约](interviews/SCHEMA.md)：记录文件、聚合文件及写入约束
- [Skill 源码](skills/)：各流程的完整触发条件、检查点和输出规范

## 作为 Codex / Claude 插件安装

本仓库现在以标准插件形式提供，不再需要 `.agents/skills` 符号链接。发布 npm 包后，可直接运行：

```bash
npx skills add luozijian1990/operator-resume-auto-generate
```

也可以从本地仓库安装：

```bash
npx skills add .
```

插件清单位于 `.codex-plugin/plugin.json`，其中通过 `skills/` 发现全部十八个 Skill；同一份 Skill 定义可供 Codex 与 Claude 使用。
