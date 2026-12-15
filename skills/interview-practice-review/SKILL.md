---
name: interview-practice-review
description: 批改本地 JD 刷题的提交，评估理解、误区、掌握变化和下一步练习。支持按岗位或日期增量批改。实时面试和单题表达辅导分别用 mock-interview 和 interview-answer-coach。
---

# 批改刷题

先读 shared/training.md。执行 `.venv/bin/python web/core.py pending`。限定用户指定的时间、岗位、题目，默认批改全部未评提交。空队列时直接说明，不重复评分。大批量按分类分批，逐项落盘；报告已评数、跳过和剩余数。

读取对应 attempts 文件、题目 Markdown、申请 JD。先独立检查回答，结合考察点、标准答案、追问和岗位要求验证。允许替代解，版本与环境不明确时标注条件。引用回答中的真实短句，说明为什么对或错、缺什么，区分知识、实操、边界和表达。笔记单独点评；不以笔记补答，不把自评或旧回答当成本次证据。参考后作答照常评价，单列统计。

每次生成 data/work/<提交ID>.yaml，以下为结构示例，数值为各项实得整数分，上限依次 35、20、20、15、10。原则题的实践项看例证与推理，场景题看排查与验证。缺证不得满分。

```yaml
question: '002-002-046'
attempt: '<提交ID>'
scores: {accuracy: 25, coverage: 12, application: 13, boundaries: 6, expression: 8}
evidence: '引用原话并解释各项扣分'
strengths: '正确理解的部分，证据不足则注明'
gaps: '关键遗漏、误解和影响'
next: '一个可以验证理解的追问及通过标准'
```

逐份执行 `.venv/bin/python web/core.py evaluate data/work/<提交ID>.yaml`，脚本校验来源、分值并合计，禁止覆盖已有批改。重读 pending 确认。执行 `.venv/bin/python web/core.py profile`。

按每个受影响岗位全部已评记录更新 A/practice/report.md。给出计划覆盖率、未答/待评、每分类最近一次独立回答均分、80 分达标题数与分母、参考后表现、笔记中的理解偏差、自评与评分差距、历史进退和 P0 复习题。缺样本写未评估。标明题号和提交 ID，避免将答题表现等同生产经验。
