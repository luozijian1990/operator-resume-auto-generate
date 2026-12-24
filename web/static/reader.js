"use strict";
function splitLayers(raw) {
  const s = String(raw || "").trim();
  for (const [re, fmt] of [
    [/(?:^|\n)\s*\[(L\d+)\]\s*/g, (m) => m[1]],
    [/(?:^|\n)\s*(\d+)\.\s+/g, (m) => "L" + m[1]],
  ]) {
    const parts = [];
    let m;
    while ((m = re.exec(s))) {
      parts.push({ level: fmt(m), start: m.index + m[0].length, head: m.index });
    }
    if (parts.length >= 2 || (parts.length === 1 && parts[0].head === 0 && re.source.includes("\\["))) {
      return parts.map((p, idx) => ({
        level: p.level,
        text: s
          .slice(p.start, idx + 1 < parts.length ? parts[idx + 1].head : s.length)
          .trim(),
      }));
    }
  }
  return null;
}
function renderQA(q) {
  const qs = splitLayers(q.question);
  const as = splitLayers(q.answer);
  if (qs && as) {
    const mapQ = new Map(qs.map((x) => [x.level, x.text]));
    const mapA = new Map(as.map((x) => [x.level, x.text]));
    const levels = [
      ...new Set([...qs.map((x) => x.level), ...as.map((x) => x.level)]),
    ];
    return levels
      .map((lvl) => {
        const qt = mapQ.get(lvl);
        const at = mapA.get(lvl);
        return (
          '<div class="qa-turn">' +
          (qt
            ? '<div class="qa-q"><span class="qa-lvl">' +
              e(lvl) +
              "</span><span>" +
              inline(qt) +
              "</span></div>"
            : "") +
          (at ? '<blockquote class="qa-a">' + inline(at) + "</blockquote>" : "") +
          "</div>"
        );
      })
      .join("");
  }
  return (
    text(q.question) +
    '<blockquote class="qa-a">' +
    inline(q.answer) +
    "</blockquote>"
  );
}
const paths = () => data.docs;
const docTitle = (key, doc) => doc?.title || key;
const docHref = (k) => "read/" + encodeURIComponent(k);
const roundHref = (id, n, i = 1) => "report/" + id + "/round-" + n + "-" + i;
function report(tab = "flow") {
  const id = app.id,
    root = "report/" + id + "/",
    folder = "applications/" + id + "/";
  const selectedTab = tab.startsWith("round-") ? "rounds" : tab;
  main.innerHTML =
    title(
      app.company + " · " + app.position,
      mode(app) +
        "　/　" +
        id +
        "　·　创建 " +
        date(app.created, true) +
        "　·　" +
        app.stage,
    ) +
    '<div class="tabs">' +
    Object.entries({
      flow: "求职流程",
      jd: "原始 JD",
      match: "简历匹配",
      plan: "刷题计划",
      rounds: "模拟面试",
      review: "面试复盘",
    })
      .map(([k, v]) => link(root + k, v, selectedTab === k ? "active" : ""))
      .join("") +
    "</div>";
  $("tools").innerHTML = btn(app.total ? "去练习" : "选题", "app/" + id);
  if (tab === "flow" || tab === "overview") return showFlow(app);
  const rounds = [1, 2, 3]
    .map((n) => {
      const r = app.rounds.find((x) => x.round === n);
      return (
        '<section class="round">' +
        heading(
          cRole(n),
          r ? badge(decision[r.decision], r.decision) : note("未进行"),
        ) +
        (r
          ? timeLine("开始", r.started) +
            "<br>" +
            timeLine("结束", r.ended) +
            "<br>" +
            note("起止跨度 " + elapsed(r)) +
            "<br><b>" +
            (r.score ?? "—") +
            " / 5</b>" +
            text(r.strengths) +
            "<strong>疑虑</strong>" +
            text(r.concerns) +
            "<strong>下一步</strong>" +
            text(r.focus) +
            r.qa
              .map(
                (q, i) =>
                  '<details id="round-' +
                  n +
                  "-" +
                  (i + 1) +
                  '"><summary>Q' +
                  (i + 1) +
                  "　" +
                  e(q.dimension) +
                  "</summary>" +
                  renderQA(q) +
                  '<div class="qa-score">' +
                  e(q.score + "/5 · " + q.reason) +
                  "</div>" +
                  "</details>",
              )
              .join("")
          : "") +
        "</section>"
      );
    })
    .join("");
  if (selectedTab === "overview" || selectedTab === "rounds") {
    main.innerHTML +=
      '<div class="rounds">' +
      rounds +
      "</div>" +
      heading("跨轮疑虑追踪") +
      (app.risks.length
        ? table(
            "疑虑追踪",
            ["问题", "首次提出", "后续验证", "当前判断"],
            app.risks.map((r) => [
              e(r.name),
              evidenceLink(id, r.first),
              r.next ? evidenceLink(id, r.next) : "未复核",
              e(r.state),
            ]),
          )
        : note("尚无结构化追踪记录")) +
      link(root + "flow", "查看流程与岗位材料 →", "doclink");
    if ($(tab) && tab.startsWith("round-")) {
      $(tab).open = true;
      $(tab).scrollIntoView({ block: "center" });
    }
  } else if (tab === "plan")
    main.innerHTML +=
      timeLine("计划创建", app.planned) +
      (app.plan
        .map((k) => "<p>" + link("app/" + id + "/" + k, qname(k)) + "</p>")
        .join("") || note("尚未生成计划"));
  else if (tab === "jd")
    main.innerHTML += timeLine("创建", app.created) + text(app.jd);
  else if (tab === "match" || tab === "review") {
    const k = folder + (tab === "match" ? "match" : "summary") + ".md";
    if (paths()[k]) return reader(k, true);
    main.innerHTML += note("尚未生成，请在助手中使用对应 Skill。");
  }
}
const cRole = (n) => ["技术一面", "经理二面", "HR 终面"][n - 1];
const evidenceLink = (id, p) =>
  link(roundHref(id, ...p), cRole(p[0]) + " Q" + p[1]);
function spark(v) {
  const points = v.map((t, i) => [
    4 + (i * 72) / (v.length - 1),
    24 - t.evaluation.score / 5,
  ]);
  return (
    '<svg class="spark" viewBox="0 0 80 28" aria-hidden="true"><polyline points="' +
    points.map((p) => p.join(",")).join(" ") +
    '" stroke="currentColor" fill="none" stroke-width="1.6"/>' +
    points
      .map(
        ([x, y]) =>
          '<circle cx="' + x + '" cy="' + y + '" r="2.5" fill="currentColor"/>',
      )
      .join("") +
    "</svg>"
  );
}
function profileView(name) {
  const dims = data.profile.dimensions;
  if (name && dims[name]) {
    const d = dims[name],
      ts = data.attempts.filter((t) => d.ids.includes(t.id));
    main.innerHTML =
      title(name, d.group + " · " + d.coverage) +
      heading("练习证据", note("间隔至少 7 天复测 " + d.delayed + " 题")) +
      table(
        "作答明细",
        ["题目", "方式", "得分", "仍需验证"],
        ts.map((t) => [
          link("compare/" + t.question + "/" + t.id, qname(t.question)),
          when(t.submitted) + "<br>" + (t.assisted ? "参考后" : "独立"),
          t.evaluation.score ?? "待评",
          e(t.evaluation.gaps),
        ]),
      ) +
      heading("面试证据") +
      (d.rounds
        .map(
          (r) =>
            "<p>" +
            link(
              roundHref(r.app, r.n, r.index),
              findApp(r.app).company +
                " · " +
                cRole(r.n) +
                " Q" +
                r.index +
                " · " +
                r.dimension +
                "　" +
                r.score +
                "/5",
            ) +
            "</p>",
        )
        .join("") || note("尚未考察"));
    return;
  }
  const hi = latest().filter((t) => t.grade === 3 && t.evaluation.score < 70),
    lo = latest().filter(
      (t) => [1, 2].includes(t.grade) && t.evaluation.score >= 85,
    );
  main.innerHTML =
    title(
      "能力档案",
      "按最近一次独立评分统计，每题可关联多项能力。点击维度可查看原始证据。",
    ) +
    heading("档案快照", note("按报告覆盖时间回算，未知时间不估算")) +
    (Object.keys(data.docs).length
      ? table(
          "历史快照",
          ["报告", "生成时间", "独立题数", "达标题数", "模拟轮次", "此后新增"],
          Object.values(data.docs)
            .sort((a, b) =>
              (b.generated || "").localeCompare(a.generated || ""),
            )
            .map((d) => [
              link(docHref(d.key), d.title),
              when(d.generated),
              d.snapshot?.independent ?? "—",
              d.snapshot?.mastered ?? "—",
              d.snapshot?.rounds ?? "—",
              d.changes
                ? d.changes.submitted +
                  " 次作答 · " +
                  d.changes.reviewed +
                  " 次批改 · " +
                  d.changes.rounds +
                  " 轮"
                : "未知",
            ]),
        )
      : note("暂无档案")) +
    '<div class="row section">' +
    link("errors/high", "自评偏高　" + hi.length, "badge hold") +
    link("errors/low", "可能低估　" + lo.length, "badge pass") +
    note("已掌握但低于 70 分，或不会、模糊却达到 85 分") +
    "</div>" +
    heading(
      "同题复测 · 按提交日期",
      options("days", "观察窗口", ["全部", "近 7 天", "近 30 天", "近 90 天"]),
    ) +
    '<div id="trends"></div>' +
    heading(
      "能力覆盖",
      options("domain", "能力领域", [
        "全部领域",
        ...new Set(Object.values(dims).map((d) => d.group)),
      ]),
    ) +
    '<div id="dimensions"></div>';
  $("days").oninput = () => {
    const cutoff =
      Date.parse(data.today) -
      [Infinity, 6, 29, 89][$("days").selectedIndex] * 86400000;
    const series = new Map();
    for (const t of data.attempts
      .filter((t) => solo(t) && Date.parse(dayPart(t.submitted)) >= cutoff)
      .reverse()) {
      if (!series.has(t.question)) series.set(t.question, []);
      series.get(t.question).push(t);
    }
    const rows = [...series]
      .filter(([, v]) => v.length > 1)
      .reverse()
      .map(([k, v]) =>
        [
          link("compare/" + k, qname(k)),
          date(v[0].submitted) + " – " + date(v.at(-1).submitted),
          spark(v) + " " + v.map((t) => t.evaluation.score).join(" → "),
          badge(
            "+" + (v.at(-1).evaluation.score - v[0].evaluation.score),
            "pass",
          ),
        ].map((x, i) =>
          i === 3 && v.at(-1).evaluation.score <= v[0].evaluation.score
            ? badge(v.at(-1).evaluation.score - v[0].evaluation.score, "hold")
            : x,
        ),
      );
    $("trends").innerHTML = rows.length
      ? table("多次独立作答", ["题目", "区间", "独立分数", "变化"], rows)
      : note("当前时段没有同题独立复测。");
  };
  $("domain").oninput = () => {
    $("dimensions").innerHTML = table(
      "能力覆盖",
      [
        "领域 / 能力",
        "独立题数",
        "均分",
        "参考后",
        "间隔复测",
        "面试题",
        "证据",
      ],
      Object.entries(dims)
        .filter(
          ([, d]) =>
            !$("domain").selectedIndex || d.group === $("domain").value,
        )
        .map(([n, d]) => [
          note(d.group) + "　" + link("profile/" + encodeURIComponent(n), n),
          d.questions.length,
          d.average ?? "—",
          d.assisted,
          d.delayed,
          d.rounds.length,
          d.coverage,
        ]),
    );
  };
  $("days").selectedIndex = 2;
  $("domain").oninput();
  $("days").oninput();
}
async function reader(key, inline = false) {
  const turn = version;
  const doc = await api("document?" + queryString({ key }));
  if (turn !== version) return;
  const source = doc.body;
  const html = await api("markdown", { source });
  if (turn !== version) return;
  if (!inline) main.innerHTML = "";
  $("tools").innerHTML =
    '<button id="export">导出 Markdown</button><button id="print">打印 / PDF</button>';
  main.insertAdjacentHTML(
    "beforeend",
    '<div class="reader"><aside id="toc"></aside><article id="article" class="markdown">' +
      html +
      "</article></div>",
  );
  if (inline) $("crumb").textContent = app.company + " / 岗位材料";
  $("export").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([source], { type: "text/markdown" }));
    a.download = key.split("/").at(-1);
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
  $("print").onclick = () => window.print();
  const headings = [...$("article").querySelectorAll("h2,h3")];
  $("toc").innerHTML =
    "<strong>章节</strong>" +
    headings
      .map(
        (h, i) =>
          '<button class="' + h.tagName + '">' + e(h.textContent) + "</button>",
      )
      .join("");
  const counts = doc.changes;
  const changed = Object.values(counts).some(Boolean);
  $("article").insertAdjacentHTML(
    "afterbegin",
    '<div class="dates">' +
      timeLine("生成", doc.generated) +
      (doc.through ? timeLine("统计截至", doc.through) : "") +
      "</div>" +
      (changed
        ? '<div class="stale">此后新增 ' +
          counts.submitted +
          " 次作答、" +
          counts.reviewed +
          " 次批改、" +
          counts.rounds +
          ' 轮模拟。<button id="copyUpdate">复制更新指令</button></div>'
        : ""),
  );
  const [, applicationId] = key.split("/");
  if (changed)
    $("copyUpdate").onclick = async (ev) => {
      const prompt = key.startsWith("profile/")
        ? "使用 $sre-competency-profile 更新能力档案"
        : key.startsWith("reports/")
          ? "使用 $sre-interview-summary 更新跨岗位复盘"
          : key.includes("/practice/")
            ? "使用 $sre-interview-practice-review 更新岗位 " +
              applicationId +
              " 练习报告"
            : "使用 $sre-interview-summary 更新岗位 " + applicationId + " 复盘";
      await navigator.clipboard.writeText(prompt);
      ev.target.textContent = "已复制";
    };
  const workflow = "applications/" + applicationId + "/workflow.md";
  if (
    key.startsWith("applications/") &&
    key !== workflow &&
    paths()[workflow]
  ) {
    $("toc").insertAdjacentHTML(
      "afterbegin",
      link(docHref(workflow), "← 返回完整流程", "doclink"),
    );
  }
  const buttons = [...$("toc").querySelectorAll("button")];
  buttons.forEach(
    (b, i) =>
      (b.onclick = () => headings[i].scrollIntoView({ block: "start" })),
  );
  window.onscroll = () =>
    buttons.forEach((b, i) =>
      b.classList.toggle(
        "active",
        i ===
          Math.max(
            0,
            headings.findLastIndex((h) => h.getBoundingClientRect().top <= 100),
          ),
      ),
    );
  window.onscroll();
  for (const anchor of $("article").querySelectorAll("a")) {
    const raw = anchor.getAttribute("href");
    if (/^https?:/i.test(raw)) {
      anchor.rel = "noreferrer";
      continue;
    }
    const dest = decodeURIComponent(
      new URL(raw, "https://example.invalid/" + key).pathname.slice(1),
    );
    const [kind, id, part, file] = dest.split("/");
    let route =
      dest.endsWith(".md") && !dest.endsWith("/resume.md") ? docHref(dest) : "";
    if (kind === "questions" && file)
      route = "compare/" + id + "/" + file.replace(".yaml", "");
    if (kind === "applications" && part === "interviews" && file)
      route = roundHref(id, Number(file[0]), Number(raw.split("#Q")[1] || 1));
    if (kind === "applications" && part === "practice" && file === "plan.yaml")
      route = "report/" + id + "/plan";
    if (dest === "profile/competencies.yaml") route = "profile";
    if (route) anchor.href = "#" + route;
    else anchor.replaceWith(anchor.textContent);
  }
  const previous = Object.keys(paths()).filter(
    (k) =>
      k !== key &&
      k.split("/").slice(0, -1).join("/") ===
        key.split("/").slice(0, -1).join("/"),
  );

  const related = previous.filter(
    (k) =>
      k
        .split("/")
        .at(-1)
        .replace(/[0-9-]/g, "") ===
      key
        .split("/")
        .at(-1)
        .replace(/[0-9-]/g, ""),
  );
  if (related.length) {
    $("article").insertAdjacentHTML(
      "beforeend",
      heading("对照历史报告") +
        related
          .map((k) => link(docHref(k), docTitle(k, paths()[k]), "doclink"))
          .join(""),
    );
  }
}
let searchTimer,
  searchTicket = 0;
function search() {
  const term = $("query").value.trim(),
    token = ++searchTicket;
  clearTimeout(searchTimer);
  $("hits").textContent = term
    ? "正在搜索…"
    : "搜索全部时间的岗位、文档、题目和回答";
  async function load(page) {
    const hits = await api("search?" + queryString({ term, page }));
    if (token !== searchTicket) return;
    if (page === 1) $("hits").textContent = hits.total ? "" : "暂无结果";
    $("moreHits")?.remove();
    $("hits").insertAdjacentHTML(
      "beforeend",
      hits.items.map((h) => link(h.target, h.label, "doclink")).join(""),
    );
    if (page < hits.pages) {
      $("hits").insertAdjacentHTML(
        "beforeend",
        '<button id="moreHits">更多结果</button>',
      );
      $("moreHits").onclick = () => load(page + 1);
    }
  }
  if (term) searchTimer = setTimeout(() => load(1), 210);
}
$("find").onclick = () => {
  if (!data) return;
  $("lookup").showModal();
  $("query").focus();
  search();
};
$("query").oninput = search;
$("hits").onclick = (ev) => {
  if (ev.target.closest("a")) $("lookup").close();
};
async function route() {
  await flush();
  const turn = ++version;
  current = null;
  window.onscroll = null;
  document.body.classList.remove("focus", "hideList");
  if (innerWidth < 900) document.body.classList.remove("collapse");
  $("tools").replaceChildren();
  main.inert = true;
  pageListeners.abort();
  pageListeners = new AbortController();
  $("drawer").close();
  const [page, id, q] = location.hash
    .slice(1)
    .split("/")
    .map(decodeURIComponent);
  const list = Object.hasOwn(listPages, page);
  try {
    if (!page || ["career","preferences","projects","resumes","growth","trends"].includes(page)){
      const key=page||"career";
      const context=await api("career?"+queryString({run:id||"",n:/^\d+$/.test(q||"")?q:0}));
      if(turn!==version)return;
      $("status").textContent="";
      $("crumb").textContent=links.find(x=>x[0]===key)[1];
      for (const a of document.querySelectorAll("nav a")) a.classList.toggle("active",a.hash==="#"+key);
      careerPage(key,context,q);
      window.scrollTo(0,0);return;
    }
    if (page === "market") {
      const catalog = await api("recruiting");
      const run = id || catalog[0];
      const report = run && await api("recruiting/" + encodeURIComponent(run));
      if (turn !== version) return;
      $("status").textContent = "";
      $("crumb").textContent = "求职 / 招聘分析";
      for (const a of document.querySelectorAll("nav a"))
        a.classList.toggle("active", a.hash === "#market");
      if(report) {
        const target=await api("career/target?run="+encodeURIComponent(run));
        if(turn!==version)return;
        report.personal=target;
      }
      showMarket(catalog, run, report, q);
      window.scrollTo(0, 0);
      return;
    }
    if (list) await renderList(page, id);
    else {
      const endpoint = [
        "read",
        "app",
        "report",
        "profile",
        "compare",
        "question",
      ].includes(page)
        ? "view/" + page + "?" + queryString({ id, tab: q })
        : "dashboard?" + queryString({ resume: localStorage.resumeId });
      const incoming = await api(endpoint);
      if (turn !== version) return;
      data = incoming;
    }
  } finally {
    if (turn === version) main.inert = false;
  }
  if (turn !== version) return;
  app = findApp(id);
  $("crumb").title = data.demo ? "示例观察日 " + data.today : "";

  $("status").textContent = "";
  const key =
    {
      report: "interviews",
      read: "reports",
      app: "plans",
      compare: "history",
      question: "plans",
    }[page] ||
    page ||
    "home";
  $("crumb").textContent = links.find((x) => x[0] === key)?.[1] || "概览";
  for (const a of document.querySelectorAll("nav a"))
    a.classList.toggle("active", a.hash === "#" + key);
  if (data.demo) $("crumb").textContent += " · 示例 " + data.today;
  if (list) {
    window.scrollTo(0, positions.get(location.hash) || 0);
    return;
  }
  window.scrollTo(0, 0);
  if (page === "app" && app) await practice(q);
  else if (page === "report" && app) await report(q);
  else if (page === "read") await reader(id);
  else if (page === "compare") compare(id, q);
  else if (page === "question" && data.catalog[id]) {
    const sections = await api("question/" + id);
    if (turn !== version) return;
    main.innerHTML =
      title(qname(id)) + sections.map(([k, v]) => fold(k, v)).join("");
  } else if (page === "profile") profileView(id);
  else if(page==="question")main.innerHTML=title("题目不存在");
  else home();
  if (page === "report" && (!q || q === "flow"))
    window.scrollTo(0, positions.get(location.hash) || 0);
}
history.scrollRestoration = "manual";
let lastRoute = location.hash;
window.addEventListener("hashchange", () => {
  positions.set(lastRoute, window.scrollY);
  lastRoute = location.hash;
});
document.addEventListener("click", (ev) => {
  if (
    innerWidth < 900 &&
    !ev.target.closest("#menu") &&
    (!ev.target.closest("#rail") || ev.target.closest("nav a"))
  )
    document.body.classList.remove("collapse");
});
window.onhashchange = route;
route();
