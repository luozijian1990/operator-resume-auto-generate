# BOSS 岗位采集助手

Chrome 116+ 的本地侧栏扩展。只记录浏览时页面收到的岗位详情，不主动翻页、补发请求、调用 AI 或投递。

## 采集与下载

1. 打开 `chrome://extensions/`，启用开发者模式，加载已解压的 `boss-assistant` 目录。已安装的用户点击「重新加载」，再刷新已打开的 BOSS 直聘页面。升级前请先在旧版导出需要的记录。
2. 点击扩展图标打开侧栏。默认批次可直接使用，也可以新建「广州 SRE 20-35K」等批次。
3. 点击「开始记录」，逐个打开几个岗位，检查计数和展开后的 JD 正文。只有 www.zhipin.com 页面通过 fetch 或 XHR 获取同源 detail.json 并返回 jobInfo 时才会记录。页面缓存、预加载会影响统计，次数表示收到的详情响应数。
4. 采集完成后点击「暂停记录」。检查缺正文数量，必要时重新打开对应岗位。
5. 点击「导出全部」下载当前批次，或搜索后全选当前结果，再点「导出选中」。跨搜索保留勾选。超过 1000 条时按提示逐份下载，所有分片使用同一快照。
6. 文件保存在浏览器下载位置。原始岗位和个人材料请保留在私有目录，不提交到 Git。

所有 BOSS 标签页共享当前批次。关闭侧栏、标签页或浏览器不会清空数据，记录开关也会保留。新建和切换批次会暂停记录。批次保存在扩展自己的 IndexedDB，卸载前请先导出。旧版按标签页保存的记录、密钥及画像不读取、不迁移，也不会主动清除。

## JSON 格式

顶层为对象，含 schema_version、source、batch_id、batch_name、started_at（批次创建时间）、exported_at、part（从 1 开始）、parts、count（本文件条数）及 jobs 数组。每条保留原有 JD 字段、job_hash、captured_at（首次记录）、last_viewed_at 和 view_count。相同批次按 job_hash 合并，缺正文的响应不会覆盖已有正文。数据不含请求 URL、Cookie、求职画像或匹配评分。

## 验证

在可解析 playwright 且已安装对应 Chromium 的环境运行 `node tests/collector.cjs`。可通过 CHROMIUM_PATH 指定 Chrome for Testing 可执行文件。测试使用临时浏览器配置和本地模拟响应。大批量下载测试直接填充 IndexedDB，不访问真实招聘网站。

四个分析 Skill 已移至仓库 skills 目录。导出后按[本地分析流程](../shared/recruiting/workflow.md)处理，插件不加载评分逻辑。
