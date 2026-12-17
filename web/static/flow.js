"use strict";
function showFlow(a) {
  const base = "applications/" + a.id + "/",
    details = [],
    seen = new Set();
  const node = (label, state, time, summary, href, extra = "") => {
    const i = details.push({ label, state, time, summary, href, extra }) - 1;
    const cls =
      state === "已完成" || state === "通过"
        ? "pass"
        : state === "未通过"
          ? "reject"
          : state === "待定" || state === "进行中"
            ? "hold"
            : "";
    return (
      '<button class="node" data-node="' +
      i +
      '" aria-haspopup="dialog"><span class="line"><strong>' +
      e(label) +
      "</strong>" +
      badge(state, cls) +
      '</span><span class="excerpt">' +
      e(summary) +
      '</span><span class="line">' +
      (time ? when(time) : note(href ? "时间未记录" : "—")) +
      '<span aria-hidden="true">→</span></span></button>'
    );
  };
  const doc = (path, label, fallback) => {
    const key = base + path,
      d = data.docs[key];
    if (path === "preparation/05-optimized.md" && !d && a.has_resume)
      return node(
        label,
        "已有快照",
        null,
        "已保存私有简历，工作台不展示正文。",
        null,
      );
    if (path === "jd.md" && d && !d.generated) d.generated = a.created;
    seen.add(key);
    return node(
      label,
      d ? "已完成" : a.skipped?.includes(path) ? "已跳过" : "暂无材料",
      d?.generated,
      d?.summary || d?.preview || fallback,
      d ? docHref(key) : null,
      d?.preview,
    );
  };
  const step = (n, label, contents) =>
    '<section class="phase"><div class="phaseTitle"><span>' +
    n +
    "</span><h2>" +
    label +
    '</h2></div><div class="nodes">' +
    contents.join("") +
    "</div></section>";
  const prep = [
    doc("jd.md", "目标岗位", a.position),
    doc("preparation/03-selection.md", "项目筛选", "选择与岗位要求相关的项目"),
    doc("preparation/04-diagnosis.md", "诊断与改写", "核对项目事实和贡献范围"),
    doc(
      "preparation/05-optimized.md",
      "投递版本",
      a.has_resume ? "已有私有快照，正文未公开" : "尚未保存可展示的版本",
    ),
    doc("match.md", "简历匹配", "根据 JD 验证已有证据"),
  ];
  const training = [
    doc("preparation/08-assessment.md", "项目自查", "评估业务与技术视角的原答"),
    node(
      "专项计划",
      a.total ? "已完成" : "待选题",
      a.planned,
      a.total
        ? "共 " + a.total + " 题，已提交 " + a.answered + " 题"
        : "从 JD 和自查结果选题",
      "report/" + a.id + "/plan",
    ),
    node(
      "刷题与笔记",
      a.completed ? "已完成" : a.first ? "进行中" : "未开始",
      a.last,
      a.answered + " / " + a.total + " 题 · " + a.submitted + " 次提交",
      "app/" + a.id,
      "首次提交 " + date(a.first, true) + "，完成 " + date(a.completed, true),
    ),
    node(
      "回答批改",
      a.pending ? "待处理" : a.submitted ? "已完成" : "未开始",
      a.reviewed,
      a.submitted - a.pending + " 次已评，" + a.pending + " 次待评"+(a.mean==null?"":" · 独立均分 "+a.mean),
      a.pending
        ? "history/pending"
        : data.docs[base + "practice/report.md"]
          ? docHref(base + "practice/report.md")
          : null,
    ),
    doc("practice/report.md", "练习评估", "查看薄弱点与下次复测目标"),
  ];
  const rounds = [1, 2, 3].map((n) => {
    const r = a.rounds.find((x) => x.round === n),
      started = a.started_rounds[n];
    const prior = a.rounds.find((x) => x.round === n - 1);
    const allowed =
      a.mode === "training" || n === 1 || prior?.decision === "pass";
    return node(
      cRole(n),
      r
        ? decision[r.decision]
        : started
          ? "进行中"
          : allowed
            ? "待进行"
            : "未进行",
      r?.ended || started,
      r
        ? (r.count ?? r.qa.length) +
            " 题 · " +
            (r.score ?? "—") +
            "/5　" +
            r.concerns
        : allowed
          ? "可在 AI 助手中继续模拟"
          : "上一轮尚未通过",
      r ? roundHref(a.id, n) : null,
      r
        ? "开始 " +
            date(r.started, true) +
            "　起止跨度 " +
            elapsed(r) +
            "\n\n" +
            r.strengths +
            "\n\n" +
            r.focus
        : allowed?"使用 $sre-mock-interview 继续 " + a.id + " 第 " + n + " 轮":"可以继续查看岗位复盘，未参加的轮次不计入得分。",
    );
  });
  const reportNodes = [doc("summary.md", "岗位复盘", "根据已完成轮次复盘")];
  for (const [key, label, href] of [
    ["reports/", "跨岗位复盘", "reports"],
    ["profile/", "个人能力档案", "profile"],
  ]) {
    const last = Object.values(data.docs)
      .filter((d) => d.key.startsWith(key))
      .sort((a, b) => (b.generated || "").localeCompare(a.generated || ""))[0];
    reportNodes.push(
      node(
        label,
        last ? "已有报告" : "暂无材料",
        last?.generated,
        last ? "全局 · " + last.title : "跨申请汇总",
        last ? docHref(last.key) : href,
        last?.preview,
      ),
    );
  }
  const other = Object.values(data.docs).filter(
    (d) => d.key.startsWith(base) && !seen.has(d.key),
  );
  main.insertAdjacentHTML(
    "beforeend",
    '<div class="journey">' +
      step("01", "简历准备", prep) +
      step("02", "面试备考", training) +
      step("03", "模拟面试", [
        doc("research.md", "公司与行业调研", "核实业务背景"),
        ...rounds,
      ]) +
      step("04", "复盘与复测", reportNodes) +
      "</div>" +
      heading("补充材料") +
      other
        .filter((d) => !seen.has(d.key))
        .map(docLink)
        .join(""),
  );
  const drawer = $("drawer");
  for (const button of main.querySelectorAll("[data-node]")) {
    button.onclick = () => {
      const d = details[button.dataset.node];
      drawer.innerHTML =
        '<form method="dialog" class="line"><h2 id="drawerTitle">' +
        e(d.label) +
        '</h2><button autofocus>关闭</button></form><p class="sub">' +
        e(d.state) +
        "　" +
        when(d.time, true) +
        "</p>" +
        text(d.summary) +
        (d.extra && d.extra !== d.summary ? text(d.extra) : "") +
        (d.href ? btn("打开详情 →", d.href) : "");
      drawer
        .querySelector("a")
        ?.addEventListener("click", () => drawer.close());
      drawer.showModal();
    };
  }
}
