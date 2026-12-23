# 求职工作流图维护

五张图使用 Archify workflow v2（1 张总览 + 4 张子流程，每张子图均标注对应 `sre-*` Skill）。主路径用节点先后表达动作，虚线表示可选路径、材料输入或证据回流。相邻动作已说明的关系不重复加文字。

| 源文件 | SVG 输出 | PNG 预览 | 说明 |
| --- | --- | --- | --- |
| [总览](job-search-workflow.workflow.json) | [查看](job-search-workflow.svg) | [预览](previews/job-search-workflow.png) | 市场、画像、项目、简历、投递与验证，含能力档案回流闭环 |
| [子流程 1：市场与画像](career-market.workflow.json) | [查看](career-market.svg) | [预览](previews/career-market.png) | 样本采集清洗、市场雷达、求职画像与长期学习路线 |
| [子流程 2：盘点与简历](career-resume.workflow.json) | [查看](career-resume.svg) | [预览](previews/career-resume.png) | 从零盘点生成与已有简历分析/优化双入口，含去 AI 化与项目自查 |
| [子流程 3：投递与备考](career-targeting.workflow.json) | [查看](career-targeting.svg) | [预览](previews/career-targeting.png) | 多岗排序、单岗深析、岗位定制简历与按 JD 专项刷题批改 |
| [子流程 4：面试与再决策](career-interview.workflow.json) | [查看](career-interview.svg) | [预览](previews/career-interview.png) | 模拟面试、单题辅导、聚合复盘、能力档案更新与复盘后最终投递建议 |

已有简历可以直接分析，已有 JD 可以直接准备面试。项目自查、表达辅导和复测按需启用，辅导示范不作独立回答。各 Skill 输入范围以其 SKILL.md 为准。

## 生成方法

从仓库根目录设置 ARCHIFY 为安装目录。将下例的 name 换成各图文件名前缀。

```sh
name=job-search-workflow
node "$ARCHIFY/bin/archify.mjs" validate workflow "docs/$name.workflow.json" --quality showcase --json
node "$ARCHIFY/bin/archify.mjs" deliver workflow "docs/$name.workflow.json" "/tmp/$name.html" --quality showcase --json
node "$ARCHIFY/bin/archify.mjs" visual-check "/tmp/$name.html" --json
```

每一步通过后再继续。使用交互页面「导出 → SVG」保存同名 SVG。将其复制为 -light.svg、-dark.svg，仅给根元素增加对应的 data-theme 属性。勿直接编辑图形位置和箭头。检查 standalone SVG、浏览器大小与明暗主题。README 使用相对路径，未推送时也能在本地核对。
