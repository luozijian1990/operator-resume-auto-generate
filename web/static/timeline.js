"use strict";
const listPages = {
  jobs: ["岗位管理", 15],
  plans: ["刷题计划", 10],
  history: ["回答记录", 20],
  errors: ["错题与收藏", 20],
  interviews: ["面试记录", 20],
  reports: ["面试复盘", 10],
};
const pages = new Map(),
  positions = new Map();
const dayPart = (s) => s?.slice(0, 10);
function date(s, full = false) {
  if (!s) return "时间未记录";
  const today = data.today,
    day = dayPart(s),
    clock = s.slice(11, 16);
  const distance = (Date.parse(today) - Date.parse(day)) / 86400000;
  const label =
    full || day.slice(0, 4) !== today.slice(0, 4)
      ? day
      : distance === 0
        ? "今天"
        : distance === 1
          ? "昨天"
          : day.slice(5).replace("-", "/");
  if (!full && !data.demo && clock) {
    const minutes = Math.floor((Date.now() - Date.parse(s)) / 60000);
    if (minutes >= 0 && minutes < 60)
      return minutes ? minutes + " 分钟前" : "刚刚";
  }
  return label + (clock ? " " + clock : "");
}
function when(s, full = false) {
  return s
    ? '<time datetime="' +
        e(s) +
        '" title="' +
        e(s.replace("T", " ")) +
        '">' +
        e(date(s, full)) +
        "</time>"
    : note("时间未记录");
}
function elapsed(r) {
  if (!r.started || !r.ended) return "—";
  const mins = (Date.parse(r.ended) - Date.parse(r.started)) / 60000;
  return mins >= 0
    ? mins < 1
      ? "不足 1 分钟"
      : Math.round(mins) + " 分钟"
    : "—";
}
const timeLine = (name, s) => "<span>" + e(name) + " " + when(s) + "</span>";
const optionList = (key, label, values, selected) =>
  '<select aria-label="' +
  label +
  '" data-key="' +
  key +
  '">' +
  values
    .map(
      ([v, n]) =>
        '<option value="' +
        e(v) +
        '" ' +
        (String(selected) === String(v) ? "selected" : "") +
        ">" +
        e(n) +
        "</option>",
    )
    .join("") +
  "</select>";
const docLink = (d) =>
  '<div class="line material">' +
  link(docHref(d.key), d.title + " ↗") +
  when(d.generated) +
  "</div>";
function listBody(kind, x) {
  const rows = x.items;
  if (!rows.length)
    return '<p class="empty">这个范围内没有记录。可调整筛选或选择全部时间。</p>';
  if (kind === "jobs") return listJobs(rows);
  if (kind === "plans")
    return rows
      .map(
        (a) =>
          '<div class="planRow">' +
          heading(
            a.company + " · " + a.position,
            link("report/" + a.id + "/plan", "题目清单 →"),
          ) +
          '<div class="dates">' +
          timeLine("创建", a.planned) +
          timeLine("首次提交", a.first) +
          timeLine("最近提交", a.last) +
          timeLine("最近批改", a.reviewed) +
          (a.completed ? timeLine("完成", a.completed) : "") +
          '</div><div class="line"><span>' +
          pct(a.answered, a.total) +
          "</span>" +
          btn("进入练习", "app/" + a.id) +
          "</div></div>",
      )
      .join("");
  if (kind === "interviews")
    return table(
      "面试记录",
      ["岗位 / 面试结束", "轮次", "起止跨度", "模拟结论", "得分", "待核实"],
      rows.map((r) => [
        link(
          "report/" + r.application,
          r.company + " · " + r.position,
          "bold",
        ) +
          "<br>" +
          when(r.ended),
        link(roundHref(r.application, r.round), r.role),
        elapsed(r),
        badge(decision[r.decision], r.decision),
        r.score ?? "—",
        e(r.focus),
      ]),
    );
  if (kind === "reports")
    return table(
      "岗位复盘",
      ["岗位 / 最近活动", "技术一面", "经理二面", "HR 终面", ""],
      rows.map((a) => [
        link("report/" + a.id, a.company, "bold") + "<br>" + when(a.activity),
        ...[1, 2, 3].map((n) => {
          const r = a.rounds.find((r) => r.round === n);
          return r
            ? link(
                roundHref(a.id, n),
                decision[r.decision],
                "badge " + r.decision,
              )
            : "—";
        }),
        link("report/" + a.id + "/review", "读复盘 →"),
      ]),
    );
  if (kind === "documents") return rows.map(docLink).join("");
  return table(
    "回答",
    ["题目", "岗位", "提交 / 收藏更新", "批改时间", "得分", ""],
    rows.map((t) => [
      link(
        t.id
          ? "compare/" + t.question + "/" + t.id
          : "app/" + t.application + "/" + t.question,
        qname(t.question),
        "bold",
      ),
      e(findApp(t.application)?.company),
      when(t.submitted) +
        (t.id ? "<br>" + note(t.assisted ? "参考后" : "独立") : ""),
      t.evaluation?.score != null ? when(t.evaluation.reviewed) : "—",
      t.evaluation?.score ?? "—",
      link("app/" + t.application + "/" + t.question, "复练"),
    ]),
  );
}
function pager(x) {
  return (
    '<div class="line pager" role="group" aria-label="翻页">' +
    note("共 " + x.total + " 条") +
    '<div class="row">' +
    optionList(
      "size",
      "每页条数",
      [5, 10, 15, 20, 50].map((n) => [n, "每页 " + n]),
      x.size,
    ) +
    '<button data-page="' +
    (x.page - 1) +
    '" ' +
    (x.page <= 1 ? "disabled" : "") +
    '>上一页</button><span aria-live="polite">' +
    x.page +
    " / " +
    x.pages +
    '</span><button data-page="' +
    (x.page + 1) +
    '" ' +
    (x.page >= x.pages ? "disabled" : "") +
    ">下一页</button></div></div>"
  );
}
function controls(kind, q, stages) {
  const values = {
    jobs: [["", "全部阶段"], ...stages.map((n) => [n, n])],
    history: [
      ["", "全部回答"],
      ["pending", "待批改"],
      ["solo", "独立"],
      ["assisted", "参考后"],
      ["repeat", "多次练习"],
    ],
    errors: [
      ["", "独立低于 80 分"],
      ["star", "收藏"],
      ["high", "自评偏高"],
      ["low", "自评偏低"],
    ],
    interviews: [["", "全部结果"], ...Object.entries(decision)],
  };
  return (
    '<div class="row filters"><input type="search" data-key="term" aria-label="搜索当前列表" placeholder="' +
    (kind === "history" || kind === "errors"
      ? "搜索题目、回答、岗位"
      : "搜索公司或岗位") +
    '" value="' +
    e(q.term) +
    '">' +
    optionList(
      "days",
      "时间范围",
      [
        [7, "最近 7 天"],
        [30, "最近 30 天"],
        [90, "最近 90 天"],
        [180, "最近半年"],
        [0, "全部时间"],
        [-1, "自定义日期"],
      ],
      q.days,
    ) +
    (q.days === -1
      ? '<input type="date" aria-label="开始日期" data-key="start" value="' +
        e(q.start) +
        '"><input type="date" aria-label="结束日期" data-key="end" value="' +
        e(q.end) +
        '">'
      : "") +
    (values[kind]
      ? optionList("scope", "筛选状态", values[kind], q.scope)
      : "") +
    (kind === "interviews"
      ? optionList(
          "role",
          "筛选轮次",
          [["", "全部轮次"], ...[1, 2, 3].map((n) => [cRole(n), cRole(n)])],
          q.role,
        )
      : "") +
    (kind === "jobs"
      ? optionList(
          "order",
          "排序",
          [
            ["", "最近活动"],
            ["match", "匹配度"],
            ["created", "创建时间"],
          ],
          q.order,
        )
      : "") +
    "</div>"
  );
}
const queryString = (q) =>
  new URLSearchParams(
    Object.entries(q).filter(([, v]) => v !== "" && v != null),
  ).toString();
async function renderList(kind, filter) {
  const turn = version,
    key = location.hash,
    [name, size] = listPages[kind];
  const q = pages.get(key) || {
    page: 1,
    size,
    days: kind === "errors" || filter === "pending" ? 0 : 30,
    term: "",
    scope: filter || "",
    role: "",
    order: "",
  };
  pages.set(key, q);
  let request = 0;
  async function draw(rebuild = false) {
    const ticket = ++request;
    const params = { ...q, days: Math.max(q.days, 0) };
    if (q.days !== -1) {
      delete params.start;
      delete params.end;
    }
    if (params.start && params.end && params.end < params.start) {
      $("status").textContent = "结束日期早于开始日期";
      return;
    }
    const x = await api("list/" + kind + "?" + queryString(params));
    if (ticket !== request || turn !== version) return;
    data = x;
    q.page = x.page;
    $("status").textContent = "";
    if (rebuild) {
      if (kind === "jobs") newJob();
      main.innerHTML =
        title(
          name,
          ["plans", "jobs"].includes(kind)
            ? "按最近活动筛选，默认保留仍在准备的岗位。"
            : kind === "reports"
              ? "岗位按最近活动筛选，轮次按面试结束时间统计。"
              : "",
        ) +
        controls(kind, q, x.stages || []) +
        '<div id="pageRows"></div><div id="moreRows"></div>';
    }
    const stats =
      kind === "reports"
        ? heading("轮次结果") +
          table(
            "轮次统计",
            [
              "模式与轮次",
              "通过 / 有结论",
              "未通过",
              "待定",
              "中止",
              "范围内无该轮",
            ],
            x.stats.map((s) => [
              mode(s) + " · " + s.role,
              s.pass + " / " + (s.pass + s.reject),
              s.reject,
              s.hold,
              s.aborted,
              s.absent,
            ]),
          ) +
          heading("岗位复盘")
        : "";
    $("pageRows").innerHTML =
      stats + listBody(kind, x) + pager({ ...x, size: q.size });
    if (kind === "reports" || kind === "interviews") {
      const scope = kind === "reports" ? "reports" : "legacy";
      const docs = await api(
        "list/documents?" +
          queryString({
            ...params,
            scope,
            term: "",
            page: q.docPage || 1,
            size: 10,
          }),
      );
      if (ticket !== request || turn !== version) return;
      $("moreRows").innerHTML =
        heading(kind === "reports" ? "跨岗位复盘" : "旧版面试记录") +
        listBody("documents", docs) +
        (docs.pages > 1 ? pager({ ...docs, size: 10 }) : "");
      $("moreRows").querySelector("select")?.remove();
    }
  }
  await draw(true);
  if (turn !== version) return;
  const delay = {};
  for (const type of ["input", "click"])
    main.addEventListener(type, handler, { signal: pageListeners.signal });
  function handler(ev) {
    const el = ev.target;
    if (ev.type === "click" && el.dataset.page) {
      const docs = el.closest("#moreRows");
      q[docs ? "docPage" : "page"] = Number(el.dataset.page);
      draw().then(() => {
        if (turn === version) (docs || $("pageRows")).scrollIntoView();
      });
    }
    if (ev.type !== "input" || !el.dataset.key) return;
    const k = el.dataset.key;
    q[k] = ["days", "size"].includes(k) ? Number(el.value) : el.value;
    if (k === "days" && q.days === -1 && !q.start && !q.end) {
      q.end = data.today;
      q.start = new Date(Date.parse(q.end) - 29 * 86400000)
        .toISOString()
        .slice(0, 10);
    }
    q.page = 1;
    q.docPage = 1;
    if (k === "scope" && q.scope === "pending") {
      q.days = 0;
      main.querySelector("[data-key=days]").value = "0";
    }
    clearTimeout(delay.timer);
    delay.timer = setTimeout(
      () => {
        if (turn === version)
          draw(k === "days" || (k === "scope" && q.scope === "pending"));
      },
      k === "term" ? 220 : 0,
    );
  }
}
let pageListeners = new AbortController();
