"use strict";
const $ = (id) => document.getElementById(id),
  main = document.querySelector("main");
const escapeText = (v) =>
  String(v ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const e = escapeText;
const text = (v) => '<div class="text">' + e(v) + "</div>";
const fold = (title, body) =>
  "<details><summary>" + e(title) + "</summary>" + body + "</details>";
const btn = (title, href) =>
  '<a class="button primary" href="#' + e(href) + '">' + e(title) + "</a>";
const metrics = (rows) =>
  '<div class="metrics">' +
  rows
    .map(
      ([label, value]) =>
        '<div class="panel"><small>' +
        e(label) +
        "</small><strong>" +
        e(value) +
        "</strong></div>",
    )
    .join("") +
  "</div>";
const mode = (a) => (a.mode === "training" ? "专项训练" : "真实流程");
const decision = {
  pass: "通过",
  hold: "待定",
  reject: "未通过",
  aborted: "中止",
};
const labels = ["未自评", "不会", "模糊", "已掌握"];
const mountain =
  '<svg viewBox="0 0 380 165" aria-hidden="true"><circle cx="261" cy="63" r="38" fill="#f7ac70"/><path fill="#abcfc0" d="M0 165 135 80l39 22 73-40 60 29 73-60v134"/><path fill="#6aa291" d="m44 165 99-48 51 3 70-36 20 8 96-32v105"/><path fill="#397669" d="m130 165 72-35 33 4 82-37 63-6v74"/><path fill="#174e45" d="M212 165q63-21 94-19l74-31v50"/><path fill="none" stroke="#fff9dd" stroke-width="2" d="M245 165q61-24 23-27t11-17q30-7 8-8t13-11"/></svg>';
let data,
  app,
  plan,
  current,
  selected = [],
  dirty = false,
  saving,
  timer;
async function api(path, body) {
  const response = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Local-Training": "1",
          },
          body: JSON.stringify(body),
        },
  );
  if (!response.ok)
    throw Error((await response.json().catch(() => ({}))).detail || "服务异常");
  return response.json();
}
function fail(error) {
  $("status").textContent = "操作未完成 · " + error.message;
}
window.onunhandledrejection = (event) => fail(event.reason);
function theme(dark) {
  document.documentElement.classList.toggle("dark", dark);
  $("theme").textContent = dark ? "浅色" : "深色";
}
theme(localStorage.theme === "dark");
$("theme").onclick = () => {
  localStorage.theme = localStorage.theme === "dark" ? "light" : "dark";
  theme(localStorage.theme === "dark");
};
const own = (a) => data.attempts.filter((t) => t.application === a.id);
const count = (a) => new Set(own(a).map((t) => t.question)).size;
const docs = (reports) =>
  Object.entries(reports)
    .map(([name, v]) => fold(name, text(v)))
    .join("");
function home() {
  const pending = data.attempts.filter(
    (t) => t.evaluation.score == null,
  ).length;
  main.innerHTML =
    `<section class="hero">${mountain}<div class="eyebrow">INTERVIEW / WORKSPACE</div>
    <h1>今天，准备哪个岗位？</h1><p>围绕一份 JD 练习、模拟面试，回看每一次回答。</p>
    <button id="new" class="primary">＋ 新增岗位</button></section>` +
    metrics([
      ["目标岗位", data.apps.length],
      ["累计作答", data.attempts.length],
      ["等待批改", pending],
      ["模拟轮次", data.apps.reduce((s, a) => s + a.rounds.length, 0)],
    ]) +
    '<div class="line"><h2>我的岗位</h2><div class="row">' +
    data.available
      .map(
        (n) => '<button data-import="' + e(n) + '">导入 ' + e(n) + "</button>",
      )
      .join("") +
    "</div></div>" +
    '<div class="grid">' +
    (data.apps
      .map(
        (
          a,
        ) => `<section class="panel"><div class="line"><span class="tag">${e(a.company)}</span><small>${mode(a)}</small></div>
    <h2>${e(a.position)}</h2><small>已作答 ${count(a)} / ${a.total} 题　·　模拟 ${a.rounds.length} / 3 轮</small>
    <progress value="${count(a)}" max="${a.total || 1}" aria-label="作答进度"></progress>
    <div class="line">${btn(a.total ? "继续练习" : "设置刷题计划", "app/" + a.id)}<a href="#report/${a.id}">面试与复盘 →</a></div></section>`,
      )
      .join("") ||
      '<section class="panel">从新增岗位开始，或导入已有的本地计划。示例岗位的记录也会参与本地统计。</section>') +
    "</div>" +
    (pending
      ? '<p class="callout">在 AI 助手中运行 $interview-practice-review 批改待评回答，完成后刷新页面。</p>'
      : "");
  $("new").onclick = () => $("create").showModal();
  for (const b of main.querySelectorAll("[data-import]"))
    b.onclick = async () => {
      location.hash = "app/" + (await api("import/" + b.dataset.import, {}));
    };
}
$("cancel").onclick = () => $("create").close();
$("application").onsubmit = async (event) => {
  event.preventDefault();
  const f = event.target;
  try {
    const id = await api("new", Object.fromEntries(new FormData(f)));
    f.reset();
    $("create").close();
    location.hash = "app/" + id;
  } catch (error) {
    alert(error.message);
  }
};
function attempt(t) {
  const r = t.evaluation;
  const parts = r.scores
    ? text(
        ["正确性", "完整性", "实践", "边界", "表达"]
          .map(
            (v, i) =>
              v +
              " " +
              r.scores[
                [
                  "accuracy",
                  "coverage",
                  "application",
                  "boundaries",
                  "expression",
                ][i]
              ] +
              "/" +
              [35, 20, 20, 15, 10][i],
          )
          .join(" · "),
      )
    : "";
  const name =
    data.apps.find((a) => a.id === t.application)?.company || t.application;
  return fold(
    t.submitted.slice(0, 16).replace("T", " ") +
      " · " +
      name +
      " · " +
      (t.assisted ? "参考后" : "独立") +
      " · " +
      (r.score == null ? "待批改" : r.score + " 分"),
    "<small>" +
      e(t.id) +
      " · " +
      labels[t.grade] +
      "</small>" +
      text(t.answer) +
      (t.note ? "<b>当时的笔记</b>" + text(t.note) : "") +
      (r.score == null
        ? ""
        : parts +
          "<b>批改依据</b>" +
          text(r.evidence) +
          "<b>优势</b>" +
          text(r.strengths) +
          "<b>缺口</b>" +
          text(r.gaps) +
          "<b>下一步</b>" +
          text(r.next)),
  );
}
function historyView() {
  main.innerHTML =
    '<h1>回答记录</h1><div class="row"><input type="search" id="query" placeholder="题目或回答" aria-label="检索历史"><select id="scope" aria-label="批改状态"><option>全部</option><option>待批改</option><option>低于 80 分</option><option>独立作答</option></select></div><div id="results"></div>';
  function render() {
    $("results").innerHTML =
      data.attempts
        .filter(
          (t) =>
            (t.title + t.answer)
              .toLowerCase()
              .includes($("query").value.toLowerCase()) &&
            [
              true,
              t.evaluation.score == null,
              t.evaluation.score < 80,
              !t.assisted,
            ][$("scope").selectedIndex],
        )
        .map(
          (t) =>
            '<section class="panel"><a href="#app/' +
            t.application +
            "/" +
            t.question +
            '">' +
            e(t.title) +
            "</a>" +
            attempt(t) +
            "</section>",
        )
        .join("") || "<p>暂无记录</p>";
  }
  $("scope").oninput = $("query").oninput = render;
  render();
}
function profileView() {
  const groups = data.profile.practice;
  const independent = data.attempts
    .filter((t) => !t.assisted && t.evaluation.score != null)
    .reverse();
  main.innerHTML =
    '<h1>能力趋势</h1><p class="sub">每题最近一次独立批改计入均分。掌握参考线为 80 分，面试按独立的五分制展示。</p><div class="grid">' +
    (Object.entries(groups)
      .map(
        ([
          k,
          v,
        ]) => `<section class="panel"><h2>${e(k)} · ${v.average ?? "待评"}</h2>
  <progress max="100" value="${v.average || 0}" aria-label="独立均分"></progress><small>提交 ${v.submitted} 次 · 达标 ${v.mastered} / ${v.independent} 题</small>
  ${v.evidence
    .map((s) =>
      fold(
        s.question + " · " + s.score + " 分",
        text(s.gaps) +
          text(
            "历次独立得分　" +
              independent
                .filter((t) => t.question === s.question)
                .map((t) => t.evaluation.score)
                .join(" → "),
          ),
      ),
    )
    .join("")}</section>`,
      )
      .join("") || "<p>还没有作答记录。</p>") +
    '</div><h2>模拟面试维度</h2><section class="panel">' +
    (Object.entries(data.profile.interviews)
      .map(([k, v]) =>
        fold(
          k + " · " + v.length + " 道",
          v.map((i) => text(i.source + "　" + i.score + "/5")).join(""),
        ),
      )
      .join("") || "尚无面试证据") +
    "</section>" +
    '<h2>最近独立评分</h2><section class="panel">' +
    (independent
      .slice(-12)
      .reverse()
      .map(
        (t) =>
          e(
            t.submitted.slice(0, 10) +
              " · " +
              t.title +
              " · " +
              t.evaluation.score,
          ) +
          '<progress max="100" value="' +
          t.evaluation.score +
          '" aria-label="评分"></progress>',
      )
      .join("") || "等待批改") +
    "</section>";
}
function report() {
  const rows = ["技术一面", "经理二面", "HR 终面"].map((name, i) => {
    const r = app.rounds.find((r) => r.round === i + 1);
    return (
      '<section class="panel"><h3>' +
      name +
      "</h3>" +
      (r
        ? '<span class="tag">' +
          decision[r.decision] +
          "</span> " +
          (r.score == null ? "" : r.score + "/5") +
          text(r.strengths) +
          text("疑虑 · " + r.concerns) +
          text("下一步 · " + r.focus) +
          r.qa
            .map((item, j) =>
              fold(
                "Q" + (j + 1) + " · " + item.dimension,
                text(item.question) +
                  text(item.answer) +
                  text(item.score + "/5　" + item.reason),
              ),
            )
            .join("")
        : "<small>未进行</small>") +
      "</section>"
    );
  });
  main.innerHTML =
    "<h1>" +
    e(app.company + " · " + app.position) +
    "</h1>" +
    btn("岗位与刷题", "app/" + app.id) +
    '<p class="callout">' +
    mode(app) +
    " · 在助手中运行 $mock-interview " +
    app.id +
    "，或 $interview-summary " +
    app.id +
    '</p><div class="grid">' +
    rows.join("") +
    '</div><h2>岗位报告</h2><div class="panel">' +
    (docs(app.reports) || "暂无报告") +
    "</div>";
}
function reports() {
  const stats = data.stats
    .map((s) => {
      const total = s.pass + s.reject;
      return (
        '<section class="panel"><small>' +
        mode(s) +
        "</small><h3>" +
        s.role +
        " · " +
        (total ? Math.round((100 * s.pass) / total) + "%" : "无定论") +
        "</h3>" +
        "<p>通过 " +
        s.pass +
        "　未通过 " +
        s.reject +
        "</p><small>待定 " +
        s.hold +
        "　中止 " +
        s.aborted +
        "　未进行 " +
        s.absent +
        "</small></section>"
      );
    })
    .join("");
  main.innerHTML =
    '<h1>面试复盘</h1><p class="sub">通过率仅统计有明确通过或未通过结论的模拟轮次。</p><div class="grid">' +
    stats +
    '</div><h2>按岗位查看</h2><div class="grid">' +
    data.apps
      .map(
        (a) =>
          '<section class="panel">' +
          btn(a.company + " · " + a.position, "report/" + a.id) +
          text(
            a.rounds
              .map((r) => r.role + " · " + decision[r.decision])
              .join("\n") || "尚未面试",
          ) +
          "</section>",
      )
      .join("") +
    '</div><h2>跨岗位报告与历史记录</h2><section class="panel">' +
    (docs(data.reports) + docs(data.legacy) || "暂无记录") +
    "</section>";
}
const draft = (q) =>
  (plan.drafts[q.id] ??= {
    answer: "",
    note: "",
    grade: 0,
    assisted: false,
    star: false,
    revision: 0,
  });
function change() {
  dirty = true;
  clearTimeout(timer);
  $("saveState").textContent = "正在保存…";
  timer = setTimeout(() => flush(), 350);
}
async function flush() {
  clearTimeout(timer);
  if (saving) await saving;
  while (dirty) {
    const d = draft(current);
    dirty = false;
    saving = api("save/" + app.id + "/" + current.id, d);
    try {
      d.revision = (await saving).revision;
      $("saveState").textContent = "已保存到本地";
      $("status").textContent = "";
    } catch (error) {
      dirty = true;
      $("saveState").textContent = "保存失败";
      throw error;
    } finally {
      saving = null;
    }
  }
}
window.onbeforeunload = (ev) => {
  if (dirty || saving) {
    ev.preventDefault();
    ev.returnValue = true;
  }
};
function list() {
  const query = $("search").value.toLowerCase(),
    rank = $("rank").value;
  selected = plan.questions.filter((q) => {
    const r = draft(q);
    const latest = own(app).find((t) => t.question === q.id);
    return (
      (!rank || q.priority === rank) &&
      (q.title + q.id + q.tags.join(" ")).toLowerCase().includes(query) &&
      [
        true,
        !latest,
        !!r.star,
        r.grade === 1 || r.grade === 2 || latest?.evaluation.score < 80,
        r.grade === 3,
      ][$("filter").selectedIndex]
    );
  });
  $("items").innerHTML =
    [...new Set(selected.map((q) => q.category))]
      .map((name) => {
        const qs = selected.filter((q) => q.category === name);
        return (
          "<details " +
          (current?.category === name || $("search").value ? "open" : "") +
          "><summary>" +
          e(name) +
          " · " +
          qs.length +
          "</summary>" +
          qs
            .map(
              (q) =>
                '<button data-q="' +
                q.id +
                '" class="' +
                (current === q ? "active" : "") +
                '">' +
                (draft(q).star
                  ? "★ "
                  : own(app).some((t) => t.question === q.id)
                    ? "✓ "
                    : "○ ") +
                e(q.title) +
                "</button>",
            )
            .join("") +
          "</details>"
        );
      })
      .join("") || "没有匹配题目";
  for (const b of $("items").querySelectorAll("button"))
    b.onclick = () => show(b.dataset.q);
  if ($("next")) {
    $("prev").disabled = selected.indexOf(current) <= 0;
    $("next").disabled =
      !selected.length || selected.indexOf(current) === selected.length - 1;
  }
}
let version = 0;
async function show(id) {
  await flush();
  const turn = ++version;
  const q = plan.questions.find((q) => q.id === id);
  if (!q) return;
  const sections = await api("question/" + q.id);
  if (turn !== version) return;
  await flush();
  current = q;
  api("current/" + app.id + "/" + id, {}).catch(fail);
  const d = draft(q),
    old = data.attempts.filter((t) => t.question === id);
  const notes = Object.entries(data.notes || {}).filter(
    ([a, x]) => a !== app.id && x[id],
  );
  $("work").innerHTML =
    `<div class="line"><span class="tag">${e(q.category)} · ${q.priority} · ${e(q.level)}</span><button id="star" aria-pressed="${d.star}">★ 收藏</button></div>
  <h2>${e(q.title)}</h2><p class="callout">${e(q.reason)}</p>
  <form id="write"><label for="answer">我的回答</label><textarea id="answer" required placeholder="先独立回答，提交后会保留这一次的原文。"></textarea>
  <div class="line"><select id="grade" aria-label="自评">${labels.map((v) => "<option>" + v + "</option>").join("")}</select>
  <span id="saveState" role="status">本地草稿</span><button class="primary">提交本次回答</button></div></form>
  <p class="sub" id="hint"></p>
  <section id="assistance">${fold("历史回答与批改 · " + old.length, old.map(attempt).join("") || "暂无历史")}
  ${notes.length ? fold("其他岗位的笔记", notes.map(([a, x]) => text(a + "　" + x[id])).join("")) : ""}
  ${sections.map(([k, v]) => fold(k, v)).join("")}</section>
  <label for="note">我的笔记</label><textarea id="note" placeholder="复习要点与补充，不计入回答评分"></textarea>
  <footer class="line"><button id="prev">← 上一题</button><small>${id}</small><button id="next">下一题 →</button></footer>`;
  $("answer").value = d.answer;
  $("note").value = d.note;
  $("grade").selectedIndex = d.grade;
  const hint = () =>
    ($("hint").textContent = d.assisted
      ? "本次已查看辅助材料，单独记录。"
      : "展开参考内容或历史回答会标记为参考后作答。");
  hint();
  $("assistance").addEventListener(
    "toggle",
    (ev) => {
      if (
        ev.target.open &&
        !d.assisted &&
        (ev.target !== $("assistance").firstElementChild || old.length)
      ) {
        d.assisted = true;
        hint();
        change();
      }
    },
    true,
  );
  $("answer").oninput = () => {
    d.answer = $("answer").value;
    change();
  };
  $("note").oninput = () => {
    d.note = $("note").value;
    change();
  };
  $("grade").oninput = () => {
    d.grade = $("grade").selectedIndex;
    change();
    list();
  };
  $("star").onclick = () => {
    d.star = !d.star;
    $("star").setAttribute("aria-pressed", d.star);
    change();
    list();
  };
  $("write").onsubmit = async (event) => {
    event.preventDefault();
    if (!d.answer.trim()) return $("answer").focus();
    const workspace = $("workspace");
    workspace.inert = true;
    try {
      await flush();
      plan.drafts[id] = await api(
        "save/" + app.id + "/" + id + "?submit=true",
        d,
      );
      data = await api("home");
      data.attempts.sort((a, b) => b.submitted.localeCompare(a.submitted));
      $("total").textContent = count(app) + " / " + app.total + " 题已作答";
      await show(id);
      $("saveState").textContent = "已提交 · 待批改";
    } finally {
      workspace.inert = false;
    }
  };
  $("prev").onclick = () => show(selected[selected.indexOf(q) - 1].id);
  $("next").onclick = () => show(selected[selected.indexOf(q) + 1].id);
  list();
  if ($("work").getBoundingClientRect().top < 0 || innerWidth < 800)
    $("work").scrollIntoView();
}
async function practice(id) {
  plan = await api("app/" + app.id);
  main.innerHTML = `<div class="line"><h2>${e(app.company)} · ${e(app.position)}</h2>${btn("面试与复盘", "report/" + app.id)}</div>
    <small id="total">${count(app)} / ${app.total} 题已作答</small>
    ${fold("原始 JD 与选题依据", text(plan.jd) + text(plan.analysis))}
    <p class="sub">岗位 ID　${app.id}</p>`;
  if (!app.total) {
    main.innerHTML +=
      '<section class="panel"><h2>下一步 · 生成练习</h2>复制给 AI 助手' +
      text(
        "使用 $interview-practice 为已有岗位 " +
          app.id +
          " 按本地 JD 选题并挂载计划。",
      ) +
      "生成后刷新页面。</section>";
    return;
  }
  main.innerHTML +=
    '<div class="workspace" id="workspace"><aside class="panel list"><input type="search" id="search" aria-label="搜索题目" placeholder="搜索题目或标签"><div class="row"><select id="filter" aria-label="状态"><option>全部</option><option>未提交</option><option>收藏</option><option>待复习</option><option>已掌握</option></select><select id="rank" aria-label="优先级"><option value="">优先级</option><option>P0</option><option>P1</option><option>P2</option></select></div><div id="items"></div></aside><section id="work" class="panel"></section></div>';
  for (const name of ["search", "filter", "rank"]) $(name).oninput = list;
  await show(
    plan.questions.find((q) => q.id === (id || plan.current))?.id ||
      plan.questions[0].id,
  );
}
async function route() {
  await flush();
  version++;
  current = null;
  data = await api("home");
  data.attempts.sort((a, b) => b.submitted.localeCompare(a.submitted));
  const [page, id, q] = location.hash.slice(1).split("/");
  app = data.apps.find((a) => a.id === id);
  $("status").textContent = "";
  for (const link of document.querySelectorAll("nav a"))
    link.classList.toggle(
      "active",
      link.hash ===
        "#" + ({ report: "reports", app: "home" }[page] || page || "home"),
    );
  window.scrollTo(0, 0);
  if (page === "app" && app) await practice(q);
  else if (page === "report" && app) report();
  else if (page === "history") historyView();
  else if (page === "profile") profileView();
  else if (page === "reports") reports();
  else home();
}
document.onkeydown = (ev) => {
  if (
    !current ||
    ev.target.closest("input,textarea,select,summary") ||
    ev.altKey ||
    ev.ctrlKey ||
    ev.metaKey ||
    ev.isComposing
  )
    return;
  if (ev.key === "ArrowLeft") $("prev").click();
  if (ev.key === "ArrowRight") $("next").click();
  if (["1", "2", "3"].includes(ev.key)) {
    $("grade").value = labels[Number(ev.key)];
    $("grade").oninput();
  }
  if (ev.key === "a") {
    const d = [...$("assistance").children].find(
      (x) => x.firstChild.textContent === "标准答案",
    );
    if (d) {
      d.open = !d.open;
      if (d.open) d.scrollIntoView();
    }
  }
};
window.onhashchange = route;
route();
