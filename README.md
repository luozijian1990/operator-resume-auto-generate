# 运维 / SRE 求职工作台

**先看市场在招什么人，再决定自己的哪些经历值得写。**

一套**本地优先（Local-First）**的运维 / SRE 求职与面试训练工作台：从招聘市场样本清洗与画像过滤起步，盘点真实项目经历、按岗定制简历、离线/本地刷题、分轮模拟面试，并将每一次原答、疑虑和复测结果沉淀为长期能力档案，反哺下一次投递决策。

[快速开始](#快速开始) · [完整工作流](#工作流) · [四阶段案例](Example/interview-workspace/data/applications/tide-sre/workflow.md) · [60 项能力模型图谱](Project-Skills/atlas/index.html) · [本地资料契约](shared/career.md)

[![求职工作台全景概览：市场有效岗位、项目素材、定制简历与下一步行动](Example/interview-workspace/screenshots/career.png)](Example/interview-workspace/screenshots/career.png)

## 为什么要保留每一次回答

林舟在简历上写了负责监控采集，自评也选了“已掌握”。但[第一次回答](Example/interview-workspace/data/questions/016-004-008/attempts/20261215210911538464-6dc4fb7a.yaml)只检查了目标主机，没确认采集端能否看到指标。练习得了 58 分，技术一面又在同一个判断上失分。

两天后换了一份 JD，[第二次回答](Example/interview-workspace/data/questions/016-004-008/attempts/20261215211045935636-7b73c820.yaml)补上目标清单、抓取错误和恢复验证，得了 92 分。接下来有两个问题值得追问。一周后还能独立回答吗？换成多个租户共用一套采集任务，能否只处理异常租户？

这个虚构案例展示了历史记录怎样改变下一次准备。它也说明一道高分题能证明的范围很有限。

## 整体设计思路

| 想弄清的问题             | 工作台如何提供依据                                                                           |
| ------------------------ | -------------------------------------------------------------------------------------------- |
| 这个岗位适合我吗？       | 把 JD 拆成具体要求，回到原始项目材料核对个人动作、规模和职责边界。缺少的经验保留为待验证项。 |
| 面试前最值得练什么？     | 将项目自查、历史低分、只有参考后回答的题和未解决的面试疑虑对照新 JD，优先选择相关问题。      |
| 哪个判断影响了面试结果？ | 逐轮保存原答和反馈，追踪后续追问是否澄清了疑虑。技术、经理和 HR 分开评价。                   |
| 练习以后有进步吗？       | 对比同题独立作答、间隔复测和换场景表现。档案快照标出覆盖范围、样本量和新证据。               |

**Web 负责练习和阅读。** 浏览器按需加载列表、原答与报告。日常答题、记笔记和回看历史无需调用模型。

**Python 负责保存和计算。** Markdown 与 YAML 留在本地。题号将同一道题的多次提交串起来，申请 ID 将同一岗位的简历、题单与面试关联起来。原答和评分分开保存，报告可以重新生成。

**Skill 负责理解和判断。** 你主动调用时，AI 根据授权材料分析技术水平、项目经历、知识盲区、表达习惯和不同岗位的面试表现。系统通过读取记录延续上下文，不依赖模型永久记忆。使用外部 AI 时，所选材料可能由对应工具处理。

## 看一次完整训练

运行 `./Example/interview-workspace/preview.sh`（Windows：`.\Example\interview-workspace\preview.bat`）可在临时副本中交互体验**覆盖全部 18 个 Skill、5 大分组 15 个页面**的完整示例工作台（已内置 93 条脱敏上海运维/SRE 岗位样本、林舟 5 项带边界的项目素材、4 份定制简历、3 份单岗深挖、5 份申请与 8 轮模拟面试）。打开[求职概览](http://127.0.0.1:8766/#career)或[四阶段流程图](http://127.0.0.1:8766/#report/tide-sre)即可体验，点击下方截图可查看原图：

| 招聘分析与技能雷达（93 条清洗出 36 条有效岗） | 多岗投递排序与硬冲突单列 |
| --- | --- |
| [![招聘分析与技能雷达](Example/interview-workspace/screenshots/market.png)](Example/interview-workspace/screenshots/market.png) | [![多岗投递排序与硬冲突单列](Example/interview-workspace/screenshots/market-ranking.png)](Example/interview-workspace/screenshots/market-ranking.png) |

| 单岗深度拆解（证据映射与面试追问） | 阶段学习路线与复测验收 |
| --- | --- |
| [![单岗深度拆解](Example/interview-workspace/screenshots/market-dive.png)](Example/interview-workspace/screenshots/market-dive.png) | [![阶段学习路线与复测验收](Example/interview-workspace/screenshots/market-roadmap.png)](Example/interview-workspace/screenshots/market-roadmap.png) |

| 项目素材库（来源与职责边界） | 多版本简历管理（基础 / 方向 / 岗位定制） |
| --- | --- |
| [![项目素材库](Example/interview-workspace/screenshots/projects.png)](Example/interview-workspace/screenshots/projects.png) | [![多版本简历管理](Example/interview-workspace/screenshots/resumes.png)](Example/interview-workspace/screenshots/resumes.png) |

| 四阶段求职流程 | 同题两次回答对比（58 → 92 分） |
| --- | --- |
| [![四阶段求职流程](Example/interview-workspace/screenshots/flow.png)](Example/interview-workspace/screenshots/flow.png) | [![同题两次回答对比](Example/interview-workspace/screenshots/review.png)](Example/interview-workspace/screenshots/review.png) |

| 模拟面试时间与结果 | 长期能力档案与复测趋势 |
| --- | --- |
| [![模拟面试时间与结果](Example/interview-workspace/screenshots/interviews.png)](Example/interview-workspace/screenshots/interviews.png) | [![长期能力档案与复测趋势](Example/interview-workspace/screenshots/profile.png)](Example/interview-workspace/screenshots/profile.png) |

<details>
<summary><strong>展开查看更多页面截图（求职画像 / 能力差距 / 练习概览 / 辅助答题 / 技术一面详情 / 跨岗位复盘）</strong></summary>

| 求职画像与硬红线 | 能力差距与缺证核查 |
| --- | --- |
| [![求职画像](Example/interview-workspace/screenshots/preferences.png)](Example/interview-workspace/screenshots/preferences.png) | [![能力差距](Example/interview-workspace/screenshots/growth.png)](Example/interview-workspace/screenshots/growth.png) |

| 练习概览 | 独立作答与辅助面板 |
| --- | --- |
| [![练习概览](Example/interview-workspace/screenshots/home.png)](Example/interview-workspace/screenshots/home.png) | [![独立作答与辅助面板](Example/interview-workspace/screenshots/practice.png)](Example/interview-workspace/screenshots/practice.png) |

| 技术一面原答与评分 | 跨岗位复盘阅读 |
| --- | --- |
| [![技术一面原答与评分](Example/interview-workspace/screenshots/interview.png)](Example/interview-workspace/screenshots/interview.png) | [![跨岗位复盘阅读](Example/interview-workspace/screenshots/reader.png)](Example/interview-workspace/screenshots/reader.png) |

</details>

## 工作流

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/job-search-workflow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/job-search-workflow-light.svg">
  <img alt="从市场研究到面试验证" src="docs/job-search-workflow-light.svg">
</picture>

[子流程 1：市场与画像](docs/career-market.svg) · [子流程 2：盘点与简历](docs/career-resume.svg) · [子流程 3：投递与备考](docs/career-targeting.svg) · [子流程 4：面试与再决策](docs/career-interview.svg)

总图展示常见路径与证据回流闭环。简历分析可以独立完成，学习与投递可以同时推进，复盘更新能力档案后可再次触发投递决策。

[面试官如何读简历、追问和复盘](shared/interviewer.md)贯穿这四个流程。例如简历写“主导发布治理”，分析时会指出读者可能期待的决策权限，面试时会追问谁决定回滚，复盘时会区分独立决策、按指令执行和仍待核实的部分。可查看[虚构案例与检查要点](docs/interviewer-cases.md)。

<details>
<summary><strong>页内展开查看 4 张子流程图（均已标注对应 Skill）</strong></summary>

#### 子流程 1：市场调研与求职画像
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/career-market-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/career-market-light.svg">
  <img alt="子流程 1：市场调研与求职画像" src="docs/career-market-light.svg">
</picture>

#### 子流程 2：经历盘点与简历打磨
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/career-resume-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/career-resume-light.svg">
  <img alt="子流程 2：经历盘点与简历打磨" src="docs/career-resume-light.svg">
</picture>

#### 子流程 3：投递决策与单岗备考
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/career-targeting-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/career-targeting-light.svg">
  <img alt="子流程 3：投递决策与单岗备考" src="docs/career-targeting-light.svg">
</picture>

#### 子流程 4：模拟面试、复盘与投递再决策
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/career-interview-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/career-interview-light.svg">
  <img alt="子流程 4：模拟面试、复盘与投递再决策" src="docs/career-interview-light.svg">
</picture>

</details>

流程图维护：[Archify 源文件](docs/job-search-workflow.workflow.json) · [PNG 预览目录](docs/previews/) · [更新说明](docs/workflow-diagram.md)。README 使用浅色、深色两份 SVG，更新时需一起导出。

十八个 Skill 统一使用 `sre-` 前缀，按 4 个子流程归类，既可独立使用，也可串成完整闭环：

| 所属子流程 | Skill | 什么时候用 | 主要产出 |
| :--- | :--- | :--- | :--- |
| 子流程 1 · 市场与画像 | [`sre-job-market-analysis`](skills/sre-job-market-analysis/SKILL.md) | 清洗与分析招聘浏览样本 | 岗位清洗、技能统计与雷达图 |
| 子流程 1 · 市场与画像 | [`sre-career-profile`](skills/sre-career-profile/SKILL.md) | 初次求职、修改方向或续期 | 有效期、偏好和硬性限制 |
| 子流程 1 / 4 · 补强规划 | [`sre-learning-roadmap`](skills/sre-learning-roadmap/SKILL.md) | 基于 ≥5 份同向 JD 或复盘短板规划学习 | 差距矩阵、阶段任务与复测验收 |
| 子流程 2 · 盘点与简历 | [`sre-project-inventory`](skills/sre-project-inventory/SKILL.md) | 盘点零散素材，深挖重点项目 | 项目库、证据边界和候选顺序 |
| 子流程 2 / 3 · 盘点与定制 | [`sre-resume-project-selector`](skills/sre-resume-project-selector/SKILL.md) | 按同向市场或目标 JD 挑选项目组合 | 项目组合、顺序与表达重点建议 |
| 子流程 2 / 3 · 盘点与定制 | [`sre-resume-generator`](skills/sre-resume-generator/SKILL.md) | 从经历生成基础版、方向版或定制简历 | 技术演进、业务痛点或混合视角简历 |
| 子流程 2 · 已有简历入口 | [`sre-resume-analyzer`](skills/sre-resume-analyzer/SKILL.md) | 已有简历，只诊断优缺点或拆解参考写法 | 有原文依据的独立报告；无需 JD、不改写 |
| 子流程 2 / 3 · 已有简历入口 | [`sre-resume-optimizer`](skills/sre-resume-optimizer/SKILL.md) | 已有简历，明确需要 STAR 改写或 JD 匹配诊断 | 诊断报告、用户确认后的优化版简历 |
| 子流程 2 · 终稿把关 | [`sre-resume-humanizer`](skills/sre-resume-humanizer/SKILL.md) | 简历太模板化、太像 AI | 风险诊断、保留真实与 ATS 关键词的去 AI 版 |
| 子流程 2 · 投前自查 | [`sre-resume-project-questions`](skills/sre-resume-project-questions/SKILL.md) | 不结合 JD 自查能否讲清简历项目 | 四级 Markdown 双视角题单、逐题评分与准备度 |
| 子流程 3 / 4 · 投递决策 | [`sre-application-ranker`](skills/sre-application-ranker/SKILL.md) | 面试前初筛排序，或复盘后重排下一批岗位 | 投递优先级、硬冲突单列与首问话术 |
| 子流程 3 / 4 · 投递决策 | [`sre-job-deep-dive`](skills/sre-job-deep-dive/SKILL.md) | 备考前拆解单岗风险，或复盘后复判投递时机 | 胜任度、证据映射与「现在投/补强/放弃」结论 |
| 子流程 3 · 单岗刷题 | [`sre-interview-practice`](skills/sre-interview-practice/SKILL.md) | 根据 JD 从题库选题，分专题备考 | 挂载本地工作台或可双击的离线刷题页与计划 |
| 子流程 3 · 单岗刷题 | [`sre-interview-practice-review`](skills/sre-interview-practice-review/SKILL.md) | 批改本地待评刷题提交 | 分项评分、理解偏差与岗位练习报告 |
| 子流程 4 · 面试与复盘 | [`sre-mock-interview`](skills/sre-mock-interview/SKILL.md) | 技术面、部门经理面、HR 面实战演练 | 冻结原答记录、L1–L3 追问与模拟晋级结论 |
| 子流程 4 / 2 · 单题表达 | [`sre-interview-answer-coach`](skills/sre-interview-answer-coach/SKILL.md) | 回答讲不清、项目自查或面试后单题深挖 | 缺口拆解、30/90 秒表达版本与口语去模板化 |
| 子流程 4 · 面试与复盘 | [`sre-interview-summary`](skills/sre-interview-summary/SKILL.md) | 按岗位回顾各轮，或聚合多场历史面试 | L1–L3 穿透率、Top Gaps 与 P0/P1/P2 补课单 |
| 子流程 4 · 长期沉淀 | [`sre-competency-profile`](skills/sre-competency-profile/SKILL.md) | 汇总刷题、自查与面试，追踪长期变化 | 可追溯的能力档案快照与下轮复测建议 |

## 快速开始

### 0. 启动本地工作台（1 分钟）

在仓库根目录运行启动脚本（自动检测 Python 3.10+、创建 `.venv` 并打开本地页面 `http://127.0.0.1:8765`）：

```bash
# macOS / Linux
./run.sh

# Windows (CMD / PowerShell)
.\run.bat
```

随后用任意支持 Skill 的 AI 编程助手（Claude Code / Codex / Antigravity / WorkBuddy）打开本仓库，按下方你所处的阶段直接复制对应指令即可。

- **本地优先**：原始简历、JD、作答、面试记录与能力档案全部以 YAML / Markdown 明文保存在本地 `data/`（默认 Git 忽略），日常答题与回看不消耗模型额度。
- **人工把关**：所有简历改写、项目取舍与投递动作均设有确认检查点，**不会**自动替你投递或编造经历。
- **按需启用 Web**：只想单独诊断/优化简历或做单场模拟面试时，无需启动本地服务，直接在 AI 助手中调用对应 Skill 即可（只想安装 Skill 不克隆整库见文末[作为插件安装](#作为-codex--claude-插件安装)）。

<details>
<summary><strong>常用启动参数与离线环境选项</strong></summary>

- 仅安装依赖：`./run.sh --setup`（Windows：`.\run.bat --setup`）
- 更换端口且不自动打开浏览器：`./run.sh --no-browser --port 8766`
- 指定 Python 解释器：`PYTHON=python3.12 ./run.sh`（Windows PowerShell：`$env:PYTHON='C:\Python312\python.exe'`）
- 招聘统计脚本依赖 Node.js 与工作台 Python 环境，数据契约见 [招聘工作流契约](shared/recruiting/workflow.md) 与 [训练契约](shared/training.md)。
- 本地单测验证：`.venv/bin/python -m unittest discover -s web -v`

</details>

### 1. 按当前阶段选择入口

无需每次从头走完，按你现在的状态直接跳到对应路径：

| 你现在的状态 | 推荐入口 | 核心 Skill |
| :--- | :--- | :--- |
| 准备系统换工作，想先看市场再写简历 | [路径 A：从零系统求职](#路径-a从零系统求职完整闭环对应子流程-1--4) | `job-market-analysis` → `career-profile` → `project-inventory` |
| 已有简历，只想诊断、改写、去 AI 腔或自查 | [路径 B：已有简历打磨](#路径-b已有简历只想诊断改写或自查无需启动-web) | `resume-analyzer` / `optimizer` / `humanizer` / `project-questions` |
| 已有目标 JD 或面试邀请，马上突击备考 | [路径 C：单岗快速备考](#路径-c已有目标-jd-或面试邀请快速备考) | `job-deep-dive` → `interview-practice` → `mock-interview` |
| 刚面完一场或多场，想复盘并决定下轮投递 | [路径 D：复盘与再决策](#路径-d面完之后做复盘补强与下一轮投递决策) | `answer-coach` / `interview-summary` → `competency-profile` → `job-deep-dive` |

#### 路径 A：从零系统求职（完整闭环，对应子流程 1 → 4）

1. **采集市场样本并生成雷达**：用 [BOSS 采集插件](boss-assistant/) 或外部 JSON 导出岗位，在工作台「招聘分析 → 导入 JD」保存批次后，对 AI 说：
   ```text
   使用 $sre-job-market-analysis 分析已导入批次 <RUN>，先按实际职责清洗，生成市场报告。
   ```
2. **明确求职画像与盘点真实项目**：
   ```text
   使用 $sre-career-profile 建立我的求职画像（明确目标方向、薪资与硬性限制）。
   ```
   ```text
   使用 $sre-project-inventory 盘点我的历史项目素材，逐题深挖个人贡献与证据边界。
   ```
3. **选材生成简历并自查**：
   ```text
   使用 $sre-resume-project-selector 按目标方向挑选项目组合，再用 $sre-resume-generator 生成基础版/方向版简历。
   ```
   *(可选：发简历前用 `$sre-resume-humanizer` 去 AI 腔，用 `$sre-resume-project-questions` 做不结合 JD 的项目双视角自查。)*
4. **多岗排序与单岗深度分析**：
   ```text
   使用 $sre-application-ranker 对比候选岗位，排查硬冲突并给出今天先联系谁的排序。
   ```
   ```text
   使用 $sre-job-deep-dive 深度分析目标岗位 <ID>，结合我的简历与历史证据给出胜任度、风险和备考清单。
   ```
5. **刷题、模拟面试与复盘再决策**：进入下方「路径 C」与「路径 D」，在复盘更新能力档案后，**再次调用 `$sre-job-deep-dive` 或 `$sre-application-ranker`**，基于最新实战证据给出「现在投 / 先问 / 补强后投 / 放弃」的最终投递建议。

#### 路径 B：已有简历，只想诊断、改写或自查（无需启动 Web）

```text
# 1. 只诊断不改写（无需 JD）
使用 $sre-resume-analyzer 分析 resumes/my-resume.md，指出优点、不足与待补充事实，不改写原文件。

# 2. 结合目标 JD 做匹配度诊断与 STAR 改写（先看范围，确认后再落盘）
使用 $sre-resume-optimizer 对比 resumes/my-resume.md 和下面这份 JD，先给诊断报告和建议改动范围。

# 3. 去模板化 / AI 腔（保留真实事实与 ATS 关键词）
使用 $sre-resume-humanizer 检查并润色 resumes/my-resume-opt.md。

# 4. 投前项目自查（不结合 JD，业务/技术双视角出题与评估）
使用 $sre-resume-project-questions 基于 resumes/my-resume-opt.md 的项目明细出题，填完后逐题评分。
```

#### 路径 C：已有目标 JD 或面试邀请，快速备考

1. 在本地工作台点「新增岗位」粘贴完整 JD，复制生成的 `<ID>`（也可直接把 JD 贴给 Skill 自动建档）。
2. **拆风险 & 定制简历**：
   ```text
   使用 $sre-job-deep-dive 分析岗位 <ID>，列出核心追问风险与最小补强计划。
   ```
3. **按 JD 选题刷题并批改**：
   ```text
   使用 $sre-interview-practice 为岗位 <ID> 选 30 道题并挂载计划，重点练 Kubernetes 调度和告警降噪。
   ```
   在浏览器独立作答提交后（查看参考答案或笔记会自动标记为“参考后作答”），执行批改：
   ```text
   使用 $sre-interview-practice-review 批改岗位 <ID> 的待评回答。
   ```
4. **实战模拟面试**（支持单场，或按技术一面 → 部门经理二面 → HR 终面连续演练）：
   ```text
   使用 $sre-mock-interview 对岗位 <ID> 开始技术一面，使用我指定的简历。
   ```

#### 路径 D：面完之后做复盘、补强与下一轮投递决策

```text
# 1. 某道题觉得“懂但没讲清”，做单题纵向诊断与 30/90 秒口语训练
使用 $sre-interview-answer-coach 复盘我在 interviews/ 中关于 <主题> 的回答，区分知识缺口与表达问题。

# 2. 单岗多轮或跨岗位聚合复盘（L1/L2/L3 穿透率、Top Gaps、P0/P1/P2 补课清单）
使用 $sre-interview-summary 复盘岗位 <ID> 的各轮表现（或对比多场历史面试）。

# 3. 更新长期能力档案与间隔复测建议
使用 $sre-competency-profile 汇总刷题、自查与面试记录，更新我的能力档案。

# 4. 带新证据回到投递决策（确认本岗“现在投/继续补强”或重排下一批岗位）
使用 $sre-job-deep-dive 结合最新能力档案与复测记录，重新评估岗位 <ID> 是否可以现在投递。
```

<details>
<summary><strong>查看工作台细节：人工确认检查点、时间窗口筛选与离线刷题快捷键</strong></summary>

- **人工确认检查点**：生成简历前先确认经历与所选项目；优化或去 AI 化前先看诊断并确认改动范围；简历与 JD 匹配度偏低时由你决定是否继续面试；跨场总结前由你选择纳入的面试记录。
- **时间与历史范围**：工作台列表默认显示最近 30 天（支持 7 天 / 90 天 / 半年 / 全部 / 自定义），错题、收藏、未批改待办、全局搜索与同题历史默认跨窗口查询；能力覆盖统计使用全量证据。
- **离线刷题 HTML 快捷键**：`sre-interview-practice` 生成的离线页可双击打开；左右键切题，`A` 展开/收起标准答案，`1 / 2 / 3` 标记不会 / 模糊 / 已掌握（再按取消），进度存于当前浏览器，迁移前请导出 JSON。

</details>

## 产出示例

### 完整端到端样板（推荐先看）

以虚构候选人 **林舟** 为主线，完整串联 **18 个 Skill**：从 93 条上海运维/SRE 招聘样本（脱敏）清洗与求职画像出发，沉淀 5 项带职责边界的项目素材与 4 份定制简历，完成多岗排序、3 份单岗深挖、阶段学习路线图、60 题项目自查、42 次专项刷题、8 轮模拟面试（含面试官介入边界与反问单列）及长期能力档案。运行 `./Example/interview-workspace/preview.sh`（Windows：`.\Example\interview-workspace\preview.bat`）即可在临时副本中交互体验，或直接阅读各阶段文件：

| 阶段 | 核心产出文件 |
| :--- | :--- |
| 0. 市场与画像 | [市场研究报告（93 条样本）](Example/interview-workspace/data/recruiting/shanghai-ops/market.md) · [多岗投递排序与硬冲突](Example/interview-workspace/data/recruiting/shanghai-ops/ranking.md) · [#58 主攻岗深挖](Example/interview-workspace/data/recruiting/shanghai-ops/dive-58.md) · [#1 冲刺岗深挖](Example/interview-workspace/data/recruiting/shanghai-ops/dive-1.md) · [阶段学习路线图](Example/interview-workspace/data/recruiting/shanghai-ops/roadmap.md) |
| 1. 盘点与简历 | [完整申请总览](Example/interview-workspace/data/applications/tide-sre/workflow.md) · [18-Skill 交接单](Example/interview-workspace/data/applications/tide-sre/preparation/10-handoff.md) · [项目筛选](Example/interview-workspace/data/applications/tide-sre/preparation/03-selection.md) · [30 秒快读 + STAR 改写 + 去 AI 腔](Example/interview-workspace/data/applications/tide-sre/preparation/04-diagnosis.md) · [投递版简历](Example/interview-workspace/data/applications/tide-sre/preparation/05-optimized.md) |
| 2. 面试备考 | [自查题单](Example/interview-workspace/data/applications/tide-sre/preparation/06-questions.md) · [逐题评估](Example/interview-workspace/data/applications/tide-sre/preparation/08-assessment.md) · [专项刷题计划](Example/interview-workspace/data/applications/tide-sre/practice/plan.yaml) · [批改报告](Example/interview-workspace/data/applications/tide-sre/practice/report.md) |
| 3. 三轮模拟面试 | [技术一面](Example/interview-workspace/data/applications/tide-sre/interviews/1.yaml)（[反馈与反问](Example/interview-workspace/data/applications/tide-sre/round-1.md)） · [部门经理二面](Example/interview-workspace/data/applications/tide-sre/interviews/2.yaml)（[反馈与反问](Example/interview-workspace/data/applications/tide-sre/round-2.md)） · [HR 终面](Example/interview-workspace/data/applications/tide-sre/interviews/3.yaml) · [跨轮疑虑追踪](Example/interview-workspace/data/applications/tide-sre/risks.yaml) |
| 4. 复盘与能力沉淀 | [单题回答教练复盘](Example/interview-workspace/data/applications/tide-sre/preparation/11-answer-coach.md) · [单岗位复盘](Example/interview-workspace/data/applications/tide-sre/summary.md) · [跨岗位五份申请对比](Example/interview-workspace/data/reports/2026-12-15-summary.md) · [能力档案与复测计划](Example/interview-workspace/data/profile/能力档案.md) |

配套参考资料：[60 项 SRE 能力模型交互图谱](Project-Skills/atlas/index.html) · [能力模型索引](Project-Skills/README.md) · [10 个运维项目模板（含可采集指标口径）](Example.md)

<details>
<summary><strong>查看独立单点产出样例（简历诊断 / 双视角简历 / 单场面试 / 表达复盘）</strong></summary>

以下文件来自不同虚构角色，用于单独展示某一项 Skill 的输出格式，不进入林舟的工作台主线：

| 类别 | 产出样例 |
| :--- | :--- |
| 简历分析与双视角写法 | [独立简历分析（陈同学）](Example/示例-简历分析_陈同学.md) · [技术演进视角简历（张三）](Example/示例-简历_张三-技术视角.md) · [业务痛点视角简历（张三）](Example/示例-简历_张三-业务痛点视角.md) |
| 模拟面试与复盘 | [字节 SRE P6 模拟面试记录](Example/示例-面试记录_字节-sre-p6.md) · [阿里 SRE P7 模拟面试记录](Example/示例-面试记录_阿里-sre-p7.md) · [两场面试聚合复盘（张三）](Example/示例-面试总结_张三.md) · [单题回答复盘（C1K 到 C10K）](Example/示例-回答复盘_C1K到C10K.md) |

</details>

<details>
<summary><strong>查看 10 类运维项目方向与推荐模板</strong></summary>

| 方向     | 推荐项目                                   |
| -------- | ------------------------------------------ |
| 监控运维 | 监控告警智能化平台、日志分析与故障定位平台 |
| 发布运维 | CI/CD 流水线与发布策略、变更管理规范化     |
| 平台运维 | 自动化运维平台、CMDB 与配置管理中心        |
| SRE      | 事件管理体系、高可用与灾备、运维度量体系   |
| 成本运维 | 容量管理与成本优化                         |

</details>

## 核心设计

### 先用市场样本校准，再用实战证据二次决策投递

盲目写简历和海投容易错配方向。工作台先用招聘样本统计真实技能与职责分布，再用求职画像筛出目标市场，决定盘点与突出哪些真实经历。`sre-application-ranker` 与 `sre-job-deep-dive` 则被设计为可重复调用的**投递决策闸门**：模拟面试前用于纸面初筛与备考定向；完成模拟面试、复盘并更新能力档案后，带着已验证的风险与复测记录再次调用，给出「现在投 / 先问 / 补强后投 / 放弃」的最终投递建议。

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

| 层级           | 关注点   | 判断内容                                 |
| -------------- | -------- | ---------------------------------------- |
| L1 · 基础认知 | 整体理解 | 是否建立了完整的技术认知地图             |
| L2 · 深入细节 | 实践经验 | 是否真的落地过，能否说明工具、参数与踩坑 |
| L3 · 边界场景 | 技术边界 | 能否处理异常场景、性能极限和方案权衡     |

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
- 新版工作台数据默认写入 `data/`，离线刷题计划写入 `interview-practice/`；独立简历与分析写入 `resumes/`（含 `resumes/project-prep/`），单场面试记录写入 `interviews/`，单题辅导写入 `coaching/`
- 上述个人产出目录均已通过 `.gitignore` 排除，默认不入库；`interviews/SCHEMA.md`、`coaching/SCHEMA.md` 等公共契约仍纳入版本管理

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
├── boss-assistant/            # BOSS 招聘样本浏览器采集插件
├── data/                      # 本地私有训练记录，Git 忽略
├── run.sh                     # 创建项目虚拟环境并启动
├── run.bat                    # Windows 环境安装与启动
├── interview-markdown/        # 题库与 index.md
├── interview-practice/        # 本地计划与离线页面，Git 忽略
├── Project-Skills/            # 44 份原有模型、16 张现代能力卡与交互图谱（atlas/index.html）
├── Example/                   # 虚构候选人的端到端产出示例
├── Example.md                 # 10 个运维项目模板
├── shared/
│   ├── career.md              # 新版求职资料、工作台流程与数据契约
│   └── match-scoring.md       # 简历-JD 统一评分口径
├── coaching/                  # 单题 coaching 产出
├── interviews/
│   └── SCHEMA.md              # 面试记录与聚合总结的数据契约
├── resumes/                   # 真实简历与改写产出，默认不入库
│   ├── analysis/              # 独立简历分析报告
│   └── project-prep/          # 项目题单、用户回答与独立评估报告
├── docs/                      # 流程图 Archify 源文件、SVG、PNG 预览与更新说明
├── .codex-plugin/plugin.json # Codex 插件入口，自动发现 skills/
├── .agent/skills/             # Gemini / Antigravity 入口
├── .claude/skills/            # Claude 入口
└── .workbuddy/skills/         # WorkBuddy 项目级入口
```

`skills/` 是唯一维护位置。Codex 插件从该目录发现 Skill；保留的 `.agent/skills/`、`.claude/skills/` 与 `.workbuddy/skills/` 通过符号链接提供兼容入口。

## AI 工具适配

| AI 工具                 | Skill 入口                                         |
| ----------------------- | -------------------------------------------------- |
| Claude Code / Claude.ai | `.claude/skills/`                                |
| Codex                   | `.codex-plugin/plugin.json` → `skills/`       |
| Gemini / Antigravity    | `.agent/skills/`                                 |
| WorkBuddy               | `.workbuddy/skills/`（项目级，工作区内自动加载） |
| 不支持 Skill 协议的工具 | 直接将 `skills/*/SKILL.md` 作为提示词使用        |

仓库根目录中的 `resume-prompt.md` 和 `interview-prompt.md` 是早期单文件提示词，主要用于兼容不支持 Skill 协议的工具。新流程以 `skills/` 中的版本为准。

## 详细文档

- [新版求职资料与工作台流程](shared/career.md)：从样本采集、画像、项目盘点到投递复盘的数据与版本约定
- [招聘工作流契约](shared/recruiting/workflow.md)：市场分析、排序与单岗深析的命令及结构化规范
- [项目模板](Example.md)：10 类运维项目及其指标口径
- [能力模型](Project-Skills/)：组织成熟度与个人工程证据分开核对（含 [交互图谱](Project-Skills/atlas/index.html)）
- [匹配度评分契约](shared/match-scoring.md)：简历与 JD 的 6 维评分规则
- [面试数据契约](interviews/SCHEMA.md)：记录文件、聚合文件及写入约束
- [Skill 源码](skills/)：各流程的完整触发条件、检查点和输出规范

## 作为 Codex / Claude 插件安装

本仓库以标准 Skill 插件结构提供，可直接通过 `npx skills` 从 GitHub 安装全部十八个 Skill：

```bash
npx skills add luozijian1990/operator-resume-auto-generate
```

也可以从本地仓库安装：

```bash
npx skills add .
```

插件清单位于 `.codex-plugin/plugin.json`，其中通过 `skills/` 发现全部十八个 Skill；同一份 Skill 定义可供 Codex 与 Claude 使用。
