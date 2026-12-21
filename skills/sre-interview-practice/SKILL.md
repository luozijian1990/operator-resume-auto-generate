---
name: sre-interview-practice
description: 根据岗位 JD、备考时间和重点，从仓库精选运维题库选题，生成分类 plan.yaml 与可双击的离线刷题 HTML。用于刷题、专项复习和重建练习页。需要实时追问评分时使用 sre-mock-interview。
---

涉及诊断、复盘或个人判断时遵循[报告与证据口径](../../shared/reporting.md)，保留本技能的交付格式和确认步骤。

# JD 面试刷题

需要逐题实时追问和评分时，转 `sre-mock-interview`，不建刷题计划。先核对申请材料或用户提供的简历和目标 JD。缺材料时说明无法定向模拟，请补齐或明确同意只做通用演练。范围确认前不出首题、不写面试记录。逐题评分沿用模拟面试的 1–5 分制。

在含 interview-markdown/index.md 的仓库根目录工作。若单独安装了 Skill，脚本仍需配套题库，优先调用仓库内的副本。只用用户提供的岗位材料，缺少 JD 时先索取。公司未知写“未提供”，岗位可据 JD 概括。原文、笔记和计划仅保存在本地。

先读 shared/training.md。若提供本地申请 ID，直接从对应 application.yaml、jd.md 读取，沿用 ID、公司、职位与 JD，不再询问。仅首次执行 ./run.sh --setup。

已有 ID 时先运行 `.venv/bin/python web/core.py brief <ID>`。已有计划默认复用，先核对题库路径与待评状态；不要重复 build 或挂载不同计划。render 仅重建离线版，不更新已挂载的 Web 计划。需要新一轮独立计划时才使用新的申请 ID。

若有本次简历的自查评估，在选题前按项目、视角和题序核对相关原答。每题可设置独立的 reason，简短标明来源与待验证能力，未设置时继承分类依据。无论有无自查，开练前可见的复习重点（analysis）、分类及单题 reason 和交付说明只写选题依据、能力目标与时间安排。生成后逐项检查，移除解题步骤、命令、关键判断答案、分数和个人原话。解题提示仅放在答后展开的参考区。仅参考后有高分的题先安排独立复测。没有自查则按 JD 正常选题。不能通过题库验证的管理、业绩等问题交给模拟面试。

1. 提取硬性要求、工作职责、级别、用户特别关注的方向和时间预算。先读索引前 28 行，按需用 `rg '^\| (002|016|023)-' interview-markdown/index.md` 选读相关分类，另检索技术别名和跨分类场景。只对拿不准的题打开原文确认。
2. 按实际备考时间分配题量，用户指定数量、范围与输出目录优先。无要求时建议每天约 10–15 题，未给天数先选约 30 道。核心职责 P0，关联能力 P1，拓展 P2。先排核心题。覆盖原理、操作判断、故障场景，资深岗增加方案权衡与恢复验证。跨分类检查近似题。没有合适题时在 analysis 记录缺口，不编造题号或企业真题。
3. 执行 `.venv/bin/python web/core.py recommend Kubernetes,Prometheus 30`，按实际目标替换分类和题数。结合 data/profile/能力档案.md、各轮待验证项、低分独立回答与未评估方向，对照原 JD 二次筛选。优先缺口，已掌握保留少量抽查，关键职责不可因高分完全跳过。使用 shared/competencies.yaml 关联的多个能力交叉筛选。检查最近面试低分项、未解决的 risks.yaml 和档案指定的复测日期，将同题独立复测、变体题、长期未练的已掌握抽查分别说明，避免复测集中在同一天。统计候选只作辅助，不照搬不相关题；在 analysis 中说明分配与证据，勿泄露其他公司的私人内容。Web 按同一题号自动折叠展示历史。
4. 在本地忽略目录 interview-practice/<唯一英文计划ID>/draft.yaml 写下列结构，保留完整 JD，分析中区分明确要求与推断。分类名照抄索引，题号加引号。相同岗位的不同计划也要用不同 ID。
5. 执行 build，校验并补齐相对题库根目录的路径。默认输出 interview-practice/<id>/，可加 --out 指定目录。对生成的 plan.yaml 执行 check，核对原文、各类数量与重点。通过后执行 `.venv/bin/python web/core.py attach <实际plan.yaml路径>`，读取返回 ID，提供 http://127.0.0.1:8765/#app/<ID> 和启动方式 ./run.sh。只要求离线时跳过挂载。返回 HTML、YAML 的本地链接、题量及缺口。不要把产物写进 Skill。已有计划修改后用 render 原地重建，保留 id 和题号以续刷，提醒先导出进度。

```yaml
version: 1
id: demo-sre-01
company: 示例公司
position: SRE
jd: |
  维护 Kubernetes 集群，负责应用发布及异常恢复。
analysis: 发布恢复是明确职责，优先练习滚动更新故障。
categories:
  - name: Kubernetes
    reason: 对应发布异常定位和恢复。
    questions:
      - {id: '002-002-046', priority: P0, reason: '岗位发布职责 · 验证异常恢复判断'}
```

首次使用在独立环境安装依赖。以下命令从仓库根目录执行，按实际计划替换路径。

```sh
./run.sh --setup
source .venv/bin/activate
tool=skills/sre-interview-practice/scripts/practice.py
python "$tool" build interview-practice/demo-sre-01/draft.yaml
python "$tool" check interview-practice/demo-sre-01/plan.yaml
python "$tool" render interview-practice/demo-sre-01/plan.yaml
```

仅在题库变动时运行 `python "$tool" index`。三级编号决定题号，避免重排或复用。页面内嵌文本，外部图片仅显示提示，外部链接需联网。进度按浏览器、本地文件和计划 ID 区分，移动文件或切换浏览器前先导出。
