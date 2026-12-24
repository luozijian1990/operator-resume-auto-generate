"use strict";
function careerPage(page, d, selected) {
  const p = d.profiles[0],
    ok = d.days > 0,
    confirmed = d.projects.filter((x) => x.confirmed),
    focus = d.jobs.find((x) => x.n === +selected),
    run = d.run;
  const linkTo = (page, n = "") => page + "/" + run + "/" + n;
  const card = (html) => `<section class="cv-card">${html}</section>`;
  const actions = (html) => `<div class="row">${html}</div>`;
  const input = (k, label, val = "", type = "text", attrs = "") =>
    `<label>${e(label)}<input name="${k}" type="${type}" value="${e(
      val
    )}" ${attrs}></label>`;
  const area = (k, label, v = "") =>
    `<label class="wide">${e(label)}<textarea name="${k}" rows="2">${e(
      v
    )}</textarea></label>`;
  const choices = (key, name, items, value) =>
    `<label>${name}<select name="${key}">${items
      .map(
        ([k, t]) =>
          `<option value="${e(k)}" ${k === value ? "selected" : ""}>${e(
            t
          )}</option>`
      )
      .join("")}</select></label>`;
  const check = (key, v, t, checked = false) =>
    `<label class="cv-check"><input type="checkbox" name="${key}" value="${e(
      v
    )}" ${checked ? "checked" : ""}>${e(t)}</label>`;
  const styles = (style = p?.style) =>
    choices(
      "style",
      "简历侧重",
      ["结合", "技术", "业务"].map((v) => [
        v,
        v === "结合" ? "技术与业务结合" : v,
      ]),
      style
    );
  const dataOf = (form) => Object.fromEntries(new FormData(form));
  const all = (form, k) => new FormData(form).getAll(k);
  const success = async (kind, body) => {
    const result = await api("career/" + kind, body);
    if (kind === "resume") location.hash = linkTo("resumes", result.version);
    else await route();
  };
  const status = !p ? "未建立" : ok ? `剩余 ${d.days} 天` : "已过期，待确认";
  const market = run ? "market/" + run : "market";
  const labels = {
    career: "求职概览",
    preferences: "求职画像",
    projects: "项目素材库",
    resumes: "简历管理",
    growth: "能力差距",
    trends: "批次与投递",
  };
  main.innerHTML = `<div id="career">${title(
    labels[page],
    d.demo
      ? "林舟 · 示例工作区，重启后恢复初始内容"
      : "本机工作区 · 仅保存个人材料"
  )}<div id="cv-body"></div></div>`;
  const root = $("cv-body");
  const groupOptions = [...new Set(d.jobs.map((j) => j.group))];
  const jobPicker = () =>
    `<div class="cv-picker">${choices(
      "batch",
      "样本批次",
      d.runs.map((r) => [r.run, r.run]),
      run
    )}${choices(
      "job",
      "参考岗位",
      [
        ["", "目标市场"],
        ...d.jobs.map((j) => [
          String(j.n),
          `#${j.n} ${j.job_name} · ${j.company_name}`,
        ]),
      ],
      String(focus?.n || "")
    )}</div>`;
  function pick() {
    for (const node of root.querySelectorAll("[name=batch],[name=job]"))
      node.onchange = () =>
        (location.hash =
          page +
          "/" +
          root.querySelector("[name=batch]").value +
          "/" +
          (node.name === "job" ? node.value : ""));
  }
  if (page === "career") {
    const n = d.jobs.filter((j) => !d.reasons[j.n]).length;
    const todo = [
      !ok && ["确认求职方向与硬性条件", "preferences"],
      !d.jobs.length && ["导入岗位，建立招聘样本", "market"],
      !confirmed.length && ["从一段真实经历开始盘点", "projects"],
      confirmed.length &&
        !d.resumes.length && ["把确认过的项目写成简历", "resumes"],
      d.hasRanking && ["核对投递门槛与优先顺序", market + "/ranking"],
      [
        d.task || "对照简历检查能力差距",
        d.task ? market + "/roadmap" : "growth",
      ],
      ["查看待复测题目", "errors"],
    ]
      .filter(Boolean)
      .slice(0, 3);
    root.innerHTML =
      `<section class="cv-hero"><div>${note("求职目标 · " + status)}<h2>${e(
        p?.target || "你想找一份怎样的工作？"
      )}</h2><p>${e(
        p?.goal || "先了解目标市场，再从做过的事里挑出能证明能力的项目。"
      )}</p></div>${btn(
        ok ? "修改画像" : "建立或续期",
        "preferences"
      )}</section>` +
      `<div class="cv-stats">${[
        [
          d.jobs.length,
          "有效岗位",
          d.jobs.length ? market + "/pool-valid" : market,
        ],
        [
          ok ? n : "—",
          "目标岗位",
          ok && d.jobs.length ? market + "/pool-personal" : "preferences",
        ],
        [confirmed.length, "确认项目", "projects"],
        [d.resumes.length, "简历版本", "resumes"],
      ]
        .map(([v, t, h]) => `<a href="#${e(h)}"><b>${v}</b>${t} ›</a>`)
        .join("")}</div>` +
      `<div class="cv-grid">${card(
        "<h2>下一步</h2>" +
          todo
            .map(
              ([t, h], i) =>
                `<p>${link(h, "0" + (i + 1) + "　" + t + " →")}</p>`
            )
            .join("")
      )}${card(
        "<h2>最近的简历</h2>" +
          (d.resumes
            .slice(0, 3)
            .map(
              (v) =>
                `<p>${link(
                  linkTo("resumes", v.version),
                  v.mode + " · " + v.title
                )}</p>`
            )
            .join("") || note("已有简历可直接进入岗位管理，跳过生成。"))
      )}</div>` +
      heading("从任意一步继续") +
      actions(
        [
          ["市场研究", market],
          ["项目盘点", "projects"],
          ["简历设计", "resumes"],
          ["学习路线", d.task ? market + "/roadmap" : "growth"],
          ["面试准备", "jobs"],
          ["复盘", "reports"],
        ]
          .map(([t, h]) => link(h, t, "button"))
          .join("")
      );
  } else if (page === "preferences") {
    function form(v) {
      root.innerHTML =
        heading(status, note(p ? "复核日 " + p.expires : "默认 30 天")) +
        actions(
          p
            ? `<button id="renew">沿用并续期</button><button id="reset-p">重新填写</button>`
            : ""
        ) +
        `<form class="cv-form">${input(
          "target",
          "目标岗位 *",
          v.target,
          "text",
          "required"
        )}${input("adjacent", "相邻方向", v.adjacent)}${input(
          "cities",
          "目标城市（逗号分隔）",
          v.cities
        )}${input(
          "minimum",
          "最低月薪（税前 K，可留空）",
          v.minimum ?? "",
          "number",
          'min="0" step="any"'
        )}${input("expected", "期望收入与计薪方式", v.expected)}${input(
          "days",
          "有效天数",
          v.days || 30,
          "number",
          'min="1" max="365" required'
        )}
 <fieldset class="wide"><legend>明确不接受</legend>${actions(
   ["外包", "长期驻场", "夜班", "轮值", "异地"]
     .map((k) => check("reject", k, k, v.reject?.includes(k)))
     .join("")
 )}</fieldset>
 <fieldset class="wide"><legend>目标市场方向 · 不选则不限</legend>${
   actions(
     [...new Set([...groupOptions, ...(v.directions || [])])]
       .map((k) => check("directions", k, k, v.directions?.includes(k)))
       .join("")
   ) || note("发布市场报告后可选")
 }</fieldset>
 ${input("name", "显示名或代号", v.name)}${input(
          "role",
          "当前岗位",
          v.role
        )}${input("years", "工作年限", v.years)}${input(
          "degree",
          "学历",
          v.degree
        )}${area("history", "公开工作履历（会用于简历）", v.history)}${area(
          "goal",
          "未来希望承担的职责",
          v.goal
        )}${area(
          "preferences",
          "个人优先级、到岗时间与可协商条件",
          v.preferences
        )}${styles(
          v.style || "结合"
        )}<button class="primary">确认并保存新版本</button></form>` +
        fold(
          "历史画像 · " + d.profiles.length,
          d.profiles
            .map(
              (x, i) =>
                `<p>${e(
                  x.saved + " · " + x.target + " · " + x.cities
                )} <button data-use="${i}">载入</button></p>`
            )
            .join("")
        );
      root.querySelector("form").onsubmit = async (ev) => {
        ev.preventDefault();
        const f = ev.target,
          o = dataOf(f);
        await success("profile", {
          ...o,
          minimum: o.minimum || null,
          previous: p?.version || "",
          reject: all(f, "reject"),
          directions: all(f, "directions"),
        });
      };
      if (p) {
        $("reset-p").onclick = () => form({});
        $("renew").onclick = () => {
          const { version, expires, saved, ...fields } = p;
          return success("profile", { ...fields, previous: version });
        };
      }
      for (const b of root.querySelectorAll("[data-use]"))
        b.onclick = () => form(d.profiles[b.dataset.use]);
    }
    form(p || {});
  } else if (page === "projects") {
    root.innerHTML =
      heading(
        "项目盘点",
        '<button id="add-project" class="primary">＋ 记录项目</button>'
      ) +
      `<div id="project-editor"></div>` +
      jobPicker() +
      note(
        "按确认材料中的技术与 JD 正文交集排序，辅助回忆和选材。实际贡献需要逐项核实。"
      ) +
      (d.recommended.length
        ? `<p class="m-callout">建议先核实　${d.recommended
            .map((id) => e(d.projects.find((x) => x.id === id).title))
            .join(" → ")}<br>${note(
            "优先使用已确认且能补充不同技术证据的项目，最终按本人责任与交付结果取舍。"
          )}</p>`
        : "") +
      d.matches
        .map((m) => {
          const v = d.projects.find((j) => j.id === m.id);
          return card(`<div class="line"><h3>${e(
            v.title
          )}</h3><button data-edit="${v.id}">查看与补充</button></div>${note(
            [
              v.confirmed ? "已确认" : "草稿",
              v.origin,
              d.catalog[v.area].title,
              v.company,
              v.period,
            ]
              .filter(Boolean)
              .join(" · ")
          )}
 <div class="cv-star">
  ${v.problem ? `<div class="cv-star-row"><b>S · 背景痛点</b><span>${inline(v.problem)}</span></div>` : ""}
  ${v.role ? `<div class="cv-star-row"><b>T · 目标职责</b><span>${inline(v.role)}</span></div>` : ""}
  ${v.action ? `<div class="cv-star-row"><b>A · 核心动作</b><span>${inline(v.action)}</span></div>` : ""}
  ${v.result ? `<div class="cv-star-row"><b>R · 量化结果</b><span>${inline(v.result)}</span></div>` : ""}
 </div>
 ${note(
   m.count
     ? `正文技能交集 ${m.count} 个岗位 · ${m.skills.join("、")}`
     : "未命中正文技能，仍可按职责选用"
 )}
 ${fold(
   "来源和职责边界",
   text([v.role, v.source, v.boundary, d.catalog[v.area].boundary].join("\n"))
 )}`);
        })
        .join("") +
      actions(
        [
          link(linkTo("resumes", focus?.n), "选择项目生成简历 →", "button"),
          link("growth", "判断短板"),
        ].join("")
      );
    pick();
    function edit(v = {}) {
      const target = $("project-editor");
      target.innerHTML =
        `<form class="cv-form">${input(
          "title",
          "项目名称 *",
          v.title,
          "text",
          "required"
        )}${input("company", "所属经历 / 公司代号", v.company)}${input(
          "period",
          "项目时期",
          v.period
        )}${choices(
          "origin",
          "项目性质",
          ["工作", "个人实践", "实验", "计划"].map((x) => [x, x]),
          v.origin
        )}
 ${choices(
   "area",
   "参考方向",
   Object.entries(d.catalog).map(([k, x]) => [k, x.title]),
   v.area
 )}<div id="prompt"></div>
 ${area("problem", "当时的业务问题", v.problem)}${area(
          "role",
          "我的责任与权限",
          v.role
        )}${area("action", "本人动作与技术取舍", v.action)}${area(
          "result",
          "可核实的结果",
          v.result
        )}${area(
          "skills",
          "能证明的个人技能 · 每行一条",
          v.skills?.join("\n")
        )}${input("source", "材料位置 / 访谈来源", v.source)}${input(
          "boundary",
          "未验证或不能夸大的内容",
          v.boundary
        )}
 ${check("confirmed", "yes", "确认上述事实，可用于简历", v.confirmed)}${actions(
          '<button class="primary">保存版本</button> <button type="button" id="close-editor">取消</button>'
        )}</form>` +
        (v.id
          ? fold(
              "查看旧版本",
              d.history
                .filter((h) => h.id === v.id)
                .map((h) =>
                  text([h.saved, h.role, h.action, h.result].join("\n"))
                )
                .join("")
            )
          : "");
      const f = target.querySelector("form");
      const prompt = () => {
        const x = d.catalog[f.elements.area.value];
        $("prompt").innerHTML =
          note(x.scenario + " · " + x.questions[0]) +
          fold("继续追问", text(x.questions[1] + "\n" + x.boundary));
      };
      prompt();
      f.elements.area.onchange = prompt;
      $("close-editor").onclick = () => target.replaceChildren();
      f.onsubmit = async (ev) => {
        ev.preventDefault();
        const o = dataOf(f);
        if (
          o.confirmed &&
          (!o.problem ||
            !o.action ||
            !o.role ||
            !o.source ||
            !o.result ||
            o.origin === "计划")
        )
          return alert(
            "仅完成且有来源、职责、行动、问题和结果的项目可确认。其余请先取消勾选，保存草稿。"
          );
        await success("project", {
          ...o,
          id: v.id || "",
          previous: v.version || "",
          confirmed: !!o.confirmed,
          skills: [
            ...new Set(
              o.skills
                .split("\n")
                .map((x) => x.trim())
                .filter(Boolean)
            ),
          ],
        });
      };
      target.scrollIntoView({ block: "start" });
    }
    $("add-project").onclick = () => edit();
    for (const b of root.querySelectorAll("[data-edit]"))
      b.onclick = () => edit(d.projects.find((v) => v.id === b.dataset.edit));
  } else if (page === "resumes") {
    const version =
      d.resumes.find((r) => r.version === selected) || d.resumes[0];
    root.innerHTML =
      heading(
        "简历版本",
        '<button id="compose" class="primary">＋ 组合简历</button>'
      ) +
      `<div id="compose-editor"></div>` +
      (version
        ? `<div class="cv-split"><div>${d.resumes
            .map((v) =>
              link(
                linkTo("resumes", v.version),
                `${v.mode} · ${v.title} · ${v.style}`,
                v.version === version.version ? "active" : ""
              )
            )
            .join("")}</div><div>${note(
            [
              version.saved,
              version.company,
              version.confirmed ? "已核对" : "草稿",
            ]
              .filter(Boolean)
              .join(" · ")
          )}<article id="cv-paper"></article>${fold(
            "查看版本号与原文",
            text(version.version + "\n\n" + version.body)
          )}${actions(
            '<button id="download-cv">下载 Markdown</button><button id="print-cv">打印简历</button>' +
              link("jobs", "进入面试准备 →")
          )}${fold(
            "技能依据",
            Object.entries(version.evidence)
              .map(([s, ids]) =>
                text(
                  s +
                    " ← " +
                    ids
                      .map(
                        (id) =>
                          d.history.find(
                            (h) => h.version === version.versions[id]
                          )?.title
                      )
                      .join("、")
                )
              )
              .join("")
          )}
 ${
   d.resumes.length > 1
     ? choices(
         "compare",
         "选择对照版本",
         [
           ["", "不对比"],
           ...d.resumes
             .filter((v) => v.version !== version.version)
             .map((v) => [v.version, v.title + " · " + v.style]),
         ],
         ""
       ) + '<div id="cv-diff"></div>'
     : ""
 }</div></div>`
        : note("可从已确认项目生成第一版简历。"));
    if (version) {
      const paper = $("cv-paper");
      $("print-cv").disabled = true;
      api("markdown", { source: version.body })
        .then((html) => {
          if (!paper.isConnected) return;
          paper.innerHTML = html;
          $("print-cv").disabled = false;
          $("print-cv").onclick = () => window.print();
        })
        .catch(fail);
      $("download-cv").onclick = () => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(
          new Blob([version.body], { type: "text/markdown" })
        );
        a.download = version.title + ".md";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      };
      const other = root.querySelector("[name=compare]");
      if (other)
        other.onchange = () => {
          const old = d.resumes.find((v) => v.version === other.value);
          $("cv-diff").innerHTML = old
            ? heading("与所选版本相比") +
              text(
                [
                  "本版新增",
                  ...version.body
                    .split("\n")
                    .filter((l) => l && !old.body.split("\n").includes(l)),
                  "本版移除",
                  ...old.body
                    .split("\n")
                    .filter((l) => l && !version.body.split("\n").includes(l)),
                ].join("\n")
              )
            : "";
        };
    }
    function compose() {
      const editor = $("compose-editor");
      if (!ok || !confirmed.length) {
        editor.innerHTML = link(
          !ok ? "preferences" : "projects",
          !ok ? "请先确认求职画像 →" : "请先确认项目经历 →"
        );
        return;
      }
      const sorted = d.matches
        .map((m) => confirmed.find((x) => x.id === m.id))
        .filter(Boolean);
      editor.innerHTML =
        jobPicker() +
        `<form class="cv-form">${input(
          "title",
          "简历标题",
          focus?.job_name || p.target,
          "text",
          "required"
        )}${styles()}${choices(
          "mode",
          "版本类型",
          ["基础", "方向", "岗位"].map((x) => [x, x]),
          focus ? "岗位" : "基础"
        )}
 <div class="wide">${note(
   "按勾选顺序排列项目。技能从入选素材提取，建议 6–8 条，不足时保留真实条数。"
 )}${sorted
          .map((v) => check("projects", v.id, v.title + " · " + v.origin))
          .join("")}</div><div id="selected-skills" class="wide"></div>
 ${check(
   "confirmed",
   "yes",
   "已核实入选项目及技能"
 )}<button class="primary">保存简历版本</button></form>`;
      pick();
      const f = editor.querySelector("form");
      let ids = [];
      for (const box of f.querySelectorAll("[name=projects]"))
        box.onchange = () => {
          ids = box.checked
            ? [...ids, box.value]
            : ids.filter((id) => id !== box.value);
          const list = ids.map((id) => sorted.find((v) => v.id === id));
          $("selected-skills").innerHTML =
            note(list.map((v) => v.title).join(" → ")) +
            [...new Set(list.flatMap((v) => v.skills))]
              .map((v, i) => check("skills", v, v, i < 8))
              .join("");
        };
      if (focus)
        for (const box of f.querySelectorAll("[name=projects]"))
          if (d.recommended.includes(box.value)) box.click();
      f.onsubmit = async (ev) => {
        ev.preventDefault();
        const o = dataOf(f);
        if (!ids.length || all(f, "skills").length > 8)
          return alert("请选项目，技能最多八条。");
        if (o.mode === "岗位" && !focus) return alert("请先选参考岗位");
        await success("resume", {
          ...o,
          projects: ids,
          skills: all(f, "skills"),
          profile: p.version,
          versions: Object.fromEntries(
            sorted
              .filter((v) => ids.includes(v.id))
              .map((v) => [v.id, v.version])
          ),
          run,
          n: focus?.n || null,
          confirmed: !!o.confirmed,
        });
      };
    }
    $("compose").onclick = compose;
    if (focus || selected === "new") compose();
  } else if (page === "trends") {
    root.innerHTML =
      (d.imports.length
        ? fold(
            "待复核导入 · " + d.imports.length,
            text(
              d.imports
                .map((id) => "$sre-job-market-analysis 分析已导入批次 " + id)
                .join("\n")
            )
          )
        : "") +
      heading("批次对比") +
      note(
        "只比较同来源、同范围且采样方式相近的批次。单次浏览不能判断市场趋势。"
      ) +
      (d.runs.length
        ? table(
            "批次与状态",
            ["日期与来源", "研究范围", "有效", "个人状态记录"],
            d.runs.map((r) => [
              e(r.date + " · " + r.source),
              link("market/" + r.run, r.target),
              r.count,
              e(
                [...new Set(r.states)]
                  .map((v) => v + " " + r.states.filter((x) => x === v).length)
                  .join(" · ") || "暂无"
              ),
            ])
          ) +
          heading("各批次正文提及率") +
          table(
            "能力频次",
            ["维度", ...d.runs.map((r) => r.run)],
            Object.keys(d.runs[0].counts).map((a) => [
              e(a),
              ...d.runs.map(
                (r) =>
                  `${r.counts[a] || 0}/${r.count} · ${Math.round(
                    (100 * (r.counts[a] || 0)) / r.count
                  )}%`
              ),
            ])
          )
        : "");
  } else if (page === "growth") {
    const cmp = Object.entries(d.comparison || {});
    const lvl = (n) => (n == null ? "待定级" : "L" + n);
    const diffTag = (cur, tgt) => {
      if (cur == null) return '<span class="cv-badge warn">缺证待定级</span>';
      const delta = tgt - cur;
      if (delta <= 0) return '<span class="cv-badge ok">已达标</span>';
      return `<span class="cv-badge ${delta >= 2 ? "high" : "warn"}">差 ${delta} 级</span>`;
    };
    const kindClass = {
      项目证据: "warn",
      简历表达: "info",
      能力验证: "high",
      面试表达: "ok",
    };
    const types = [...new Set(d.gaps.map((g) => g.type))];
    const renderCards = (filter = "") =>
      d.gaps
        .filter((g) => !filter || g.type === filter)
        .map((g) =>
          card(
            `<div class="line"><h3><span class="cv-badge ${kindClass[g.type] || ""}">${e(
              g.type
            )}</span> ${e(g.topic)}</h3>${link(g.href, "查看依据 →")}</div>` +
              `<div class="cv-star">` +
              `<div class="cv-star-row"><b>现状与依据</b><span>${inline(g.basis)}</span></div>` +
              `<div class="cv-star-row"><b>核实与行动</b><span>${inline(g.action)}</span></div>` +
              `</div>`
          )
        )
        .join("");
    root.innerHTML =
      heading(
        "先辨别缺口，再决定是否学习",
        link(market + "/roadmap", "学习路线 →")
      ) +
      note(
        "区分「缺原始证据」「简历未呈现」「需实操复测」与「面试表达」四类缺口。简历未写时先查素材，不直接判定能力不足。"
      ) +
      (cmp.length
        ? heading("能力域目标与当前验证对照") +
          table(
            "能力差距矩阵",
            ["能力域", "参考岗位", "市场目标", "当前验证", "差距", "核查说明"],
            cmp.map(([axis, v]) => [
              e(axis),
              v.n ? link(market + "/pool-valid", "#" + v.n) : "—",
              lvl(v.target),
              lvl(v.current),
              diffTag(v.current, v.target),
              inline(v.note || ""),
            ])
          )
        : "") +
      heading("逐项缺口诊断与行动清单") +
      `<div class="cv-gap-tabs">${[
        ["", `全部 ${d.gaps.length}`],
        ...types.map((t) => [
          t,
          `${t} ${d.gaps.filter((g) => g.type === t).length}`,
        ]),
      ]
        .map(
          ([val, label], idx) =>
            `<button type="button" data-gap="${e(val)}" class="${
              idx === 0 ? "primary" : ""
            }">${e(label)}</button>`
        )
        .join("")}</div>` +
      `<div id="cv-gap-list">${renderCards()}</div>` +
      heading("下一步") +
      actions(
        link("projects", "查找项目证据", "button") +
          link("resumes", "调整简历", "button") +
          link("profile", "复核能力档案", "button")
      );
    for (const b of root.querySelectorAll("[data-gap]")) {
      b.onclick = () => {
        for (const x of root.querySelectorAll("[data-gap]"))
          x.classList.toggle("primary", x === b);
        $("cv-gap-list").innerHTML = renderCards(b.dataset.gap);
      };
    }
  }
}
