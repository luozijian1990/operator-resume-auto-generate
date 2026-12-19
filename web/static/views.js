"use strict";
const links = [
  ["career", "求职概览", "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z"],
  ["market", "招聘分析", "M12 2 22 9 18 21H6L2 9z M12 2v10l6 9 M12 12 2 9 M12 12l10-3 M12 12l-6 9", "求职"],
  ["trends","批次与投递","M3 20h18 M5 17v-6 M12 17V4 M19 17V8"],
  ["preferences","求职画像","M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M4 21a8 7 0 0 1 16 0","个人资料"],
  ["projects","项目素材库","M3 6h7l2 2h9v12H3z M3 11h18"],
  ["resumes","简历管理","M5 3h14v18H5z M8 8h8 M8 12h8 M8 16h5"],
  ["growth","能力差距","M3 18l6-9 5 4 7-10 M4 21h17"],
  ["home","练习概览","M3 12 12 4l9 8 M5 11v10h14V11","面试"],
  ["jobs", "岗位管理", "M3 7h18v13H3z M8 7V4h8v3 M3 12h18 M12 11v3"],
  ["interviews", "面试记录", "M3 4h18v13H9l-5 4v-4H3z M7 9h10 M7 13h6"],
  ["plans", "刷题计划", "M5 4h14v17H5z M9 2h6v4H9z M9 11h6 M9 15h6", "训练"],
  ["history", "回答记录", "M4 12a8 8 0 1 0 2-5 M3 3v5h5 M12 8v5l3 2"],
  ["errors", "错题与收藏", "M5 4h14v17l-7-5-7 5z"],
  [
    "reports",
    "面试复盘",
    "M5 3h10l4 4v14H5z M14 3v6h5 M9 13h6 M9 17h4",
    "分析",
  ],
  ["profile", "能力档案", "M3 18l6-8 5 4 7-10 M3 21h18"],
];
const icon = (path) =>
  '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="' +
  path +
  '"/></svg>';
const link = (href, name, cl = "") =>
  '<a class="' + cl + '" href="#' + e(href) + '">' + e(name) + "</a>";
document.querySelector("nav").innerHTML = links
  .map(
    ([key, name, path, group]) =>
      (group ? "<small>" + group + "</small>" : "") +
      '<a href="#' +
      key +
      '">' +
      icon(path) +
      name +
      "</a>",
  )
  .join("");
$("menu").onclick = () => document.body.classList.toggle("collapse");
$("help").onclick = () => $("keys").showModal();
$("dismiss").onclick = () => $("lookup").close();
const table = (title, cols, rows) =>
  '<div class="scroll" tabindex="0" role="region" aria-label="' +
  e(title) +
  '"><table><thead><tr>' +
  cols.map((x) => '<th scope="col">' + e(x) + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (row) =>
        "<tr>" +
        row
          .map((v, i) =>
            i
              ? '<td data-label="' + e(cols[i]) + '">' + v + "</td>"
              : '<th scope="row">' + v + "</th>",
          )
          .join("") +
        "</tr>",
    )
    .join("") +
  "</tbody></table></div>";
const note = (s) => "<small>" + e(s) + "</small>";
const heading = (s, action = "") =>
  '<div class="line section"><h2>' + e(s) + "</h2>" + action + "</div>";
const title = (s, hint = "") => "<h1>" + e(s) + "</h1>" + note(hint);
const options = (id, label, items) =>
  '<select id="' +
  id +
  '" aria-label="' +
  label +
  '">' +
  items.map((v) => "<option>" + e(v) + "</option>").join("") +
  "</select>";
const findApp = (id) => data.apps.find((a) => a.id === id);
const qname = (id) => data.catalog[id]?.[0] || id;
const solo = (t) => !t.assisted && t.evaluation.score != null;
const latest = () =>
  Array.from(
    new Map(
      data.attempts
        .filter(solo)
        .reverse()
        .map((t) => [t.question, t]),
    ).values(),
  );
const badge = (s, cls = "") =>
  '<span class="badge ' + cls + '">' + e(s) + "</span>";
const statusOf = (a) =>
  badge(
    a.stage,
    a.stage.endsWith("未通过")
      ? "reject"
      : a.stage.includes("待定")
        ? "hold"
        : a.stage === "模拟通过"
          ? "pass"
          : "",
  );
const pct = (x, n) =>
  '<progress value="' +
  x +
  '" max="' +
  (n || 1) +
  '" aria-label="完成 ' +
  x +
  ' 题"></progress> ' +
  x +
  " / " +
  n;
const listJobs = (apps) =>
  apps.length
    ? table(
        "岗位列表",
        ["公司与岗位", "匹配度", "已答题目", "模拟进展", "最近活动", ""],
        apps.map((a) => [
          link("report/" + a.id, a.company, "bold") + "<br>" + note(a.position),
          a.match ?? "—",
          pct(count(a), a.total),
          statusOf(a),
          when(a.activity),
          link("app/" + a.id, a.total ? "练习 →" : "选题 →"),
        ]),
      )
    : "<p>暂无匹配岗位</p>";
const imports = () =>
  data.available
    .map((n) => '<button data-import="' + e(n) + '">导入 ' + e(n) + "</button>")
    .join("");
function newJob() {
  $("tools").innerHTML =
    imports() + '<button class="primary" id="new">＋ 新增岗位</button>';
  $("new").onclick = () => $("create").showModal();
  for (const b of $("tools").querySelectorAll("[data-import]"))
    b.onclick = async () => {
      location.hash = "app/" + (await api("import/" + b.dataset.import, {}));
    };
}
function activity() {
  const points = data.points;
  const days = Object.keys(points).sort();
  if (days.length < 3) return "<p>累计三个练习日后显示趋势。</p>";
  const end = Date.parse(data.today),
    range = Array.from({ length: 30 }, (_, i) =>
      new Date(end - (29 - i) * 86400000).toISOString().slice(0, 10),
    );
  const max = Math.max(...Object.values(points));
  return (
    '<div class="chart">' +
    range
      .map(
        (k) =>
          '<div><svg viewBox="0 0 10 100" preserveAspectRatio="none" role="img" aria-label="' +
          k +
          " " +
          (points[k] || 0) +
          ' 次"><title>' +
          k +
          " · " +
          (points[k] || 0) +
          ' 次</title><rect x="1" y="' +
          (99 - ((points[k] || 0) * 96) / max) +
          '" width="8" height="' +
          (1 + ((points[k] || 0) * 96) / max) +
          '" rx="1"/></svg></div>',
      )
      .join("") +
    '</div><div class="line">' +
    note(date(range[0])) +
    note("截至 " + date(range.at(-1)) + " 的 30 天") +
    "</div>"
  );
}
function home() {
  newJob();
  const a = data.currentJob,
    next = data.upcoming,
    q = a?.current;
  const todo = (s, n, href) =>
    '<a class="line task" href="#' +
    href +
    '"><span>' +
    s +
    "</span><b>" +
    n +
    "　›</b></a>";
  main.innerHTML =
    title("练习概览") +
    data.guides
      .map((job) =>
        link(
          docHref("applications/" + job.id + "/workflow.md"),
          job.company + " · 从简历准备到面试复盘，查看完整流程 →",
          "doclink",
        ),
      )
      .join("") +
    (a
      ? `<div class="duo"><section class="continue"><div class="row">${icon(links.find(x=>x[0]==="plans")[2])} 继续练习 <small> /　${e(a.company)} · ${e(a.position)}</small></div><h2>${e(qname(q))}</h2><div class="line"><span>${pct(count(a), a.total)}</span>${btn("继续练习 →", "app/" + a.id + "/" + q)}</div></section><section><h2>待处理</h2>${todo("等待批改", data.pending, "history/pending")}${todo("独立作答低于 80 分", data.weakTotal, "errors")}${todo("可继续面试", next.length, next.length === 1 ? "report/" + next[0] : "interviews")}</section></div>`
      : '<section class="continue"><h2>添加第一份岗位描述</h2><p>保存 JD 后，用岗位 ID 生成专属题单。也可以从已有计划导入。</p></section>') +
    heading("近期岗位", link("jobs", "全部岗位 →")) +
    listJobs(data.apps.slice(0, 5)) +
    (Object.values(data.points).reduce((a, b) => a + b, 0)
      ? '<div class="duo"><section>' +
        heading(
          "练习次数",
          note(
            "近 30 天 " +
              Object.values(data.points).reduce((a, b) => a + b, 0) +
              " 次",
          ),
        ) +
        activity() +
        "</section><section>" +
        heading("优先复测", link("errors", "查看全部")) +
        data.weak
          .slice(0, 3)
          .map((t) =>
            todo(
              e(qname(t.question)),
              t.evaluation.score,
              "compare/" + t.question,
            ),
          )
          .join("") +
        "</section></div>"
      : "");
}
function compare(q, id) {
  const ts = data.attempts.filter((t) => t.question === q);
  if (!ts.length) {
    main.innerHTML = title("没有该题的回答记录");
    return;
  }
  const select = (key, i) =>
    '<select aria-label="对比记录" id="' +
    key +
    '">' +
    ts
      .map(
        (t, j) =>
          '<option value="' +
          j +
          '" ' +
          (j === i ? "selected" : "") +
          ">" +
          date(t.submitted) +
          " · " +
          e(findApp(t.application).company) +
          " · " +
          (t.assisted ? "参考后" : "独立") +
          " · " +
          (t.evaluation.score ?? "待批") +
          "</option>",
      )
      .join("") +
    "</select>";
  const active = Math.max(
    0,
    ts.findIndex((t) => t.id === id),
  );
  $("tools").innerHTML = btn(
    "再练一次",
    "app/" + ts[active].application + "/" + q,
  );
  main.innerHTML =
    title(qname(q), ts.length + " 次提交") +
    '<div class="row section">' +
    (ts.length > 1
      ? select("before", active === ts.length - 1 ? 0 : ts.length - 1) + " → "
      : "") +
    select("after", active) +
    '</div><div id="comparison"></div>';
  function draw() {
    const a = ts[$("before")?.value],
      b = ts[$("after").value];
    const fields = [
      "accuracy",
      "coverage",
      "application",
      "boundaries",
      "expression",
      "total",
    ];
    const points = (t, k) =>
      k === "total" ? t?.evaluation.score : t?.evaluation.scores?.[k];
    const dual = a && solo(a) && solo(b) && a.id !== b.id;
    $("tools").innerHTML = btn("再练一次", "app/" + b.application + "/" + q);
    $("comparison").innerHTML =
      (a && !dual ? "<p>参考后、未评分或同次记录不计算独立分差。</p>" : "") +
      table(
        "分项评分",
        a ? ["维度", "左侧", "右侧", "右 − 左"] : ["维度", "得分"],
        fields.map((k, i) => {
          const v = points(b, k),
            u = points(a, k),
            diff = v - u;
          return [
            [
              "技术正确性 / 35",
              "知识完整性 / 20",
              "实际应用 / 20",
              "风险与边界 / 15",
              "表达 / 10",
              "总分 / 100",
            ][i],
            ...(a
              ? [
                  u ?? "—",
                  v ?? "—",
                  dual
                    ? badge(
                        (diff > 0 ? "+" : "") + diff,
                        diff > 0 ? "pass" : diff < 0 ? "reject" : "",
                      )
                    : "—",
                ]
              : [v ?? "—"]),
          ];
        }),
      ) +
      '<div class="duo">' +
      [a, b]
        .filter(Boolean)
        .map(
          (t) =>
            "<section>" +
            heading(findApp(t.application).company, note(labels[t.grade])) +
            timeLine("提交", t.submitted) +
            text(t.answer) +
            fold("当时的笔记", text(t.note || "无")) +
            heading(
              "评分依据",
              t.evaluation.reviewed ? when(t.evaluation.reviewed) : "",
            ) +
            text(t.evaluation.evidence || "待批改") +
            text(t.evaluation.strengths) +
            heading("尚待验证") +
            text(t.evaluation.gaps) +
            text(t.evaluation.next) +
            "</section>",
        )
        .join("") +
      "</div>";
  }
  main.querySelectorAll("select").forEach((s) => (s.oninput = draw));
  draw();
}
