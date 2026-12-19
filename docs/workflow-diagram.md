# 求职工作流图维护

四张图使用 Archify workflow v2。主路径用节点先后表达动作，虚线表示可选路径或材料输入。相邻动作已说明的关系不重复加文字。

| 源文件 | 输出 | 说明 |
| --- | --- | --- |
| [总览](job-search-workflow.workflow.json) | [查看](job-search-workflow.svg) | 市场、画像、项目、简历、投递与验证，学习可并行 |
| [市场](career-market.workflow.json) | [查看](career-market.svg) | 市场范围与个人过滤分开，保留批次 |
| [简历](career-resume.workflow.json) | [查看](career-resume.svg) | 能力卡只启发项目访谈，按同一份事实生成不同版本 |
| [面试](career-interview.workflow.json) | [查看](career-interview.svg) | 历史证据辅助分析，独立面试产生新的原答和复测记录 |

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
