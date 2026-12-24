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
const inline = (v) =>
  e(v)
    .replace(/`([^`\n]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
const text = (v) => '<div class="text">' + inline(v) + "</div>";
const fold = (title, body) =>
  "<details><summary>" + e(title) + "</summary>" + body + "</details>";
const btn = (title, href) =>
  '<a class="button primary" href="#' + e(href) + '">' + e(title) + "</a>";
const mode = (a) => (a.mode === "training" ? "专项训练" : "真实流程");
const decision = {
  pass: "通过",
  hold: "待定",
  reject: "未通过",
  aborted: "中止",
};
const labels = ["未自评", "不会", "模糊", "已掌握"];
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
    {
      const detail=(await response.json().catch(()=>({}))).detail;
      throw Error(Array.isArray(detail)?detail.map(v=>v.loc.slice(1).join(".")+" "+v.msg).join(" · "):detail||"服务异常");
    }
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
const count = (a) => a.answered ?? new Set(own(a).map((t) => t.question)).size;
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
    date(t.submitted, true) +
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
          timeLine("批改", r.reviewed) +
          "<br><b>批改依据</b>" +
          text(r.evidence) +
          "<b>优势</b>" +
          text(r.strengths) +
          "<b>缺口</b>" +
          text(r.gaps) +
          "<b>下一步</b>" +
          text(r.next)),
  );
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
      const saved = await saving;
      d.revision = saved.revision;
      d.updated = saved.updated;
      d.note_updated = saved.note_updated;
      if (saved.note_updated)
        $("noteTime").textContent = "更新于 " + date(saved.note_updated, true);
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
  for (const b of $("items").querySelectorAll("button")) {
    b.title = qname(b.dataset.q);
    b.onclick = () => show(b.dataset.q);
  }
  if ($("next")) {
    $("prev").disabled = selected.indexOf(current) <= 0;
    $("next").disabled =
      !selected.length || selected.indexOf(current) === selected.length - 1;
  }
}
let version = 0;
async function show(id, submitted = null) {
  await flush();
  const turn = ++version;
  const q = plan.questions.find((q) => q.id === id);
  if (!q) return;
  const [sections, context] = await Promise.all([
    api("question/" + q.id),
    api("view/compare?id=" + q.id),
  ]);
  if (turn !== version) return;
  await flush();
  if (turn !== version) return;
  current = q;
  localStorage.resumeId = app.id;
  history.replaceState(null, "", "#app/" + app.id + "/" + id);
  api("current/" + app.id + "/" + id, {}).catch(fail);
  const d = draft(q),
    old = context.attempts;
  data.apps = [...context.apps.filter((a) => a.id !== app.id), app];
  const notes = Object.entries(context.notes || {}).filter(
    ([a, x]) => a !== app.id && x[id],
  );
  $("work").innerHTML =
    `<div class="study"><div class="question"><div class="line"><span class="tag">${e(q.category)} · ${q.priority} · ${e(q.level)}</span><button id="star" aria-pressed="${d.star}">★ 收藏</button></div>
  <h1>${e(q.title)}</h1><p class="callout">${e(q.reason)}</p>
  ${submitted ? '<section class="submitted"><b>刚刚提交</b>' + text(submitted) + "</section>" : ""}
  <form id="write"><label for="answer">我的回答</label><textarea id="answer" required placeholder="先独立回答，提交后会保留这一次的原文。"></textarea>
  <div class="line"><select id="grade" aria-label="自评">${labels.map((v) => "<option>" + v + "</option>").join("")}</select>
  <small id="words"></small><span id="saveState" role="status">本地草稿</span><button class="primary">提交本次回答</button></div></form>
  <p class="sub" id="hint"></p>
  <footer class="line"><button id="prev">← 上一题</button><small>${id}</small><button id="next">下一题 →</button></footer>
  </div>
  <aside id="resources" aria-label="答题辅助">
  <div class="tabs" id="panes" role="group" aria-label="选择辅助内容">
    <button aria-controls="assistance">参考答案</button>
    <button aria-controls="past">历史回答 · ${old.length}</button>
    <button aria-controls="notes">笔记</button>
    <button aria-controls="feedback">AI 评价</button>
  </div>
  <div id="resourceBody">
  <section id="assistance" class="markdown" hidden>${sections.map(([k, v]) => fold(k, v)).join("")}</section>
  <section id="past" hidden>${old.map(attempt).join("") || "暂无历史"}</section>
  <section id="notes" hidden><label for="note">我的笔记</label><small id="noteTime">${d.note_updated ? "更新于 " + date(d.note_updated, true) : d.note ? "更新时间未记录" : ""}</small><textarea id="note" placeholder="支持 Markdown，不计入评分"></textarea><button id="preview">预览笔记</button><div class="markdown" id="previewBody"></div>
  ${notes.length ? fold("其他岗位的笔记", notes.map(([a, x]) => text(findApp(a)?.company + "　" + x[id])).join("")) : ""}</section>
  <section id="feedback" hidden>${
    old.some((t) => t.evaluation.score != null)
      ? link("compare/" + id, "查看分项评分与回答对比 →") +
        old
          .filter((t) => t.evaluation.score != null)
          .map(
            (t) =>
              heading(
                (findApp(t.application)?.company || t.application) +
                  " · " +
                  date(t.submitted) +
                  " · " +
                  t.evaluation.score +
                  " 分",
              ) +
              text(t.evaluation.evidence) +
              "<b>待补强</b>" +
              text(t.evaluation.gaps) +
              "<b>下次练习</b>" +
              text(t.evaluation.next),
          )
          .join("")
      : "尚无评分，提交后可用 $sre-interview-practice-review 批改。"
  }</section>
  </div></aside></div>`;
  $("answer").value = d.answer;
  const savedNote = d.note.trim();
  $("note").value = savedNote;
  $("grade").selectedIndex = d.grade;
  if (d.updated) $("saveState").textContent = "保存于 " + date(d.updated);
  const hint = () =>
    ($("hint").textContent = d.assisted
      ? "本次已查看辅助材料，单独记录。"
      : "查看答案、历史原文、已有笔记或评价后，将标记为参考后作答。");
  hint();
  $("words").textContent = d.answer.length + " 字";
  function assisted() {
    if (!d.assisted) {
      d.assisted = true;
      hint();
      change();
    }
  }
  const controls = [...$("panes").children];
  const positions = new Map();
  let active = null;
  function selectPane(button) {
    const body = $("resourceBody");
    if (active) positions.set(active, body.scrollTop);
    active = button === active ? null : button;
    for (const control of controls) {
      const visible = control === active;
      control.setAttribute("aria-expanded", String(visible));
      control.classList.toggle("active", visible);
      $(control.getAttribute("aria-controls")).hidden = !visible;
    }
    body.hidden = !active;
    body.scrollTop = positions.get(active) || 0;
    if (
      (active === controls[3] && old.some((t) => t.evaluation.score != null)) ||
      (active === controls[2] && savedNote)
    )
      assisted();
  }
  controls.forEach((button) => (button.onclick = () => selectPane(button)));
  selectPane(controls[0]);
  const resources = $("resources");
  resources.onkeydown = (ev) => {
    if (ev.key === "Escape" && active && !ev.target.closest("textarea")) {
      ev.stopPropagation();
      active.focus();
      selectPane(active);
    }
  };
  resources.addEventListener(
    "toggle",
    (ev) => {
      if (ev.target.matches("details[open]") && resources.isConnected)
        assisted();
    },
    true,
  );
  $("preview").onclick = async () => {
    const target = $("previewBody"),
      source = d.note;
    const html = await api("markdown", { source });
    if (target.isConnected && d.note === source) target.innerHTML = html;
  };
  for (const pre of $("assistance").querySelectorAll("pre")) {
    const b = document.createElement("button");
    b.textContent = "复制代码";
    b.onclick = async () => {
      await navigator.clipboard.writeText(pre.innerText);
      b.textContent = "已复制";
    };
    pre.before(b);
  }
  $("answer").oninput = () => {
    d.answer = $("answer").value;
    $("words").textContent = d.answer.length + " 字";
    change();
  };
  $("note").oninput = () => {
    $("previewBody").replaceChildren();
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
    const submitting = version;
    workspace.inert = true;
    try {
      await flush();
      plan.drafts[id] = await api(
        "save/" + app.id + "/" + id + "?submit=true",
        d,
      );
      if (version !== submitting) return;
      const fresh = await api("view/app?id=" + app.id);
      if (version !== submitting) return;
      data = fresh;
      app = findApp(app.id);
      data.attempts.sort((a, b) => b.submitted.localeCompare(a.submitted));
      $("total").textContent = count(app) + " / " + app.total + " 题已作答";
      await show(id, d.answer);
      $("saveState").textContent = "已提交 · 待批改";
    } finally {
      workspace.inert = false;
    }
  };
  $("prev").onclick = () => show(selected[selected.indexOf(q) - 1].id);
  $("next").onclick = () => show(selected[selected.indexOf(q) + 1].id);
  list();
  const activeQuestion = $("items").querySelector(".active");
  if (activeQuestion) {
    const box = activeQuestion.closest(".list");
    if (box) box.scrollTop = activeQuestion.offsetTop - box.clientHeight / 2;
  }
  if ($("work").getBoundingClientRect().top < 0) $("work").scrollIntoView();
}
async function practice(id) {
  const loadId = version;
  const response = await api("app/" + app.id);
  if (loadId !== version) return;
  plan = response;
  $("tools").innerHTML =
    '<button id="toggleList">题目目录</button><button id="focus">专注模式</button>' +
    link("report/" + app.id, "岗位详情");
  document.body.classList.toggle("hideList", innerWidth < 1300);
  $("toggleList").onclick = () => document.body.classList.toggle("hideList");
  $("focus").onclick = () => {
    document.body.classList.toggle("focus");
    $("focus").textContent = document.body.classList.contains("focus")
      ? "退出专注"
      : "专注模式";
  };
  main.innerHTML = `<div class="line heading"><b>${e(app.company)}　/　${e(app.position)}</b>
    <small id="total">${count(app)} / ${app.total} 题已作答</small>
    </div>${timeLine("计划创建", app.planned)}${fold("原始 JD 与选题依据", text(plan.jd) + text(plan.analysis))}`;
  if (!app.total) {
    main.innerHTML +=
      '<section class="panel"><h2>下一步 · 生成练习</h2>复制给 AI 助手' +
      text(
        "使用 $sre-interview-practice 为已有岗位 " +
          app.id +
          " 按本地 JD 选题并挂载计划。",
      ) +
      "生成后刷新页面。</section>";
    return;
  }
  main.innerHTML +=
    '<div class="workspace" id="workspace"><aside class="panel list"><input type="search" id="search" aria-label="搜索题目" placeholder="搜索题目或标签"><div class="row"><select id="filter" aria-label="状态"><option>全部</option><option>未提交</option><option>收藏</option><option>待复习</option><option>已掌握</option></select><select id="rank" aria-label="优先级"><option value="">优先级</option><option>P0</option><option>P1</option><option>P2</option></select></div><div id="items"></div></aside><div id="grip" role="separator" aria-label="调整目录宽度" tabindex="0" aria-orientation="vertical"></div><section id="work" class="panel"></section></div>';
  for (const name of ["search", "filter", "rank"]) $(name).oninput = list;
  function resize(value) {
    const width = Math.min(430, Math.max(215, value));
    $("workspace").style.setProperty("--list", width + "px");
    $("grip").setAttribute("aria-valuenow", width);
    localStorage.listWidth = width;
  }
  resize(Number(localStorage.listWidth) || 240);
  $("grip").onpointerdown = (ev) => $("grip").setPointerCapture(ev.pointerId);
  $("grip").onpointermove = (ev) => {
    if ($("grip").hasPointerCapture(ev.pointerId))
      resize(ev.clientX - $("workspace").getBoundingClientRect().left);
  };
  $("grip").onkeydown = (ev) => {
    if (["ArrowRight", "ArrowLeft"].includes(ev.key)) {
      ev.stopPropagation();
      resize(
        Number(localStorage.listWidth) + (ev.key === "ArrowRight" ? 12 : -12),
      );
    }
  };
  await show(
    plan.questions.find((q) => q.id === (id || plan.current))?.id ||
      plan.questions[0].id,
  );
}
document.onkeydown = (ev) => {
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") {
    ev.preventDefault();
    if (!document.querySelector("dialog[open]")) $("find").click();
    return;
  }
  if (document.querySelector("dialog[open]")) return;
  if (ev.key === "Escape" && innerWidth < 900)
    document.body.classList.remove("collapse");
  if (ev.key === "Escape" && document.body.classList.contains("focus"))
    $("focus").click();
  if (
    !current ||
    ev.target.closest("input,textarea,select,summary,#resources button") ||
    ev.altKey ||
    ev.ctrlKey ||
    ev.metaKey ||
    ev.isComposing
  )
    return;
  if (ev.key === "ArrowLeft") $("prev").click();
  if (ev.key === "ArrowRight") $("next").click();
  if (["1", "2", "3"].includes(ev.key)) {
    $("grade").selectedIndex = Number(ev.key);
    $("grade").oninput();
  }
  if (ev.key === "a") {
    if ($("assistance").hidden) $("panes").firstElementChild.click();
    const d = [...$("assistance").children].find(
      (x) => x.firstChild.textContent === "标准答案",
    );
    if (d) {
      d.open = !d.open;
      if (d.open) $("resourceBody").scrollTop = d.offsetTop;
    }
  }
};
