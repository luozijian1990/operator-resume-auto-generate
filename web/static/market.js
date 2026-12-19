"use strict";
function showMarket(catalog, run, d, tab = "overview") {
  $("tools").innerHTML =
    '<button id="import-jd">导入 JD</button><input id="batch-files" type="file" multiple accept=".json" hidden>';
  $("import-jd").onclick = () => $("batch-files").click();
  $("batch-files").onchange = async (ev) => {
    const files = [...ev.target.files];
    if (!files.length) return;
    try {
      const docs = await Promise.all(
        files.map(async (f) => JSON.parse(await f.text()))
      );
      const info = await api("career/import", docs);
      $("status").textContent =
        "已导入 " +
        info.count +
        " 条。请在本地调用 $sre-job-market-analysis 分析批次 " +
        info.run +
        "，复核后刷新。";
    } catch (err) {
      fail(err);
    }
  };
  if (!d) {
    main.innerHTML = title(
      "招聘分析",
      "先导入同一批次的 JSON，再用 sre-job-market-analysis 复核职责与范围，发布后刷新。"
    );
    return;
  }
  const blocked = d.blocked || d.ranking.filter((r) => r.stop);
  const ranked = d.ranking.filter((r) => !r.stop);
  const reviewed = [...ranked, ...blocked];
  const pending = new Set(
    d.pending ||
      d.rows
        .filter((r) => r.group && !reviewed.some((x) => x.n === r.n))
        .map((r) => r.n)
  );
  const root = `market/${run}/`,
    valid = d.rows.filter((r) => r.group),
    job = (n) => d.rows[n - 1],
    groups = [...new Set(valid.map((r) => r.group))],
    dives = Object.keys(d.dives),
    skills = d.demand.skills;
  const pct = (n, total) => `${((100 * n) / total).toFixed(1)}%`;
  const tags = (items) =>
    items.map((x) => `<span class="m-tag">${e(x)}</span>`).join(" ");
  const card = (body) => `<section class="m-card">${body}</section>`;
  const select = (key, choices) =>
    `<select aria-label="更新进度 ${e(key)}" data-progress="${e(key)}">${choices
      .map(
        (x) =>
          `<option ${x === d.status[key] ? "selected" : ""}>${e(x)}</option>`
      )
      .join("")}</select>`;
  const jobBtn = (r, label = r.job_name) =>
    `<button class="m-open" data-jd="${r.n}">${e(label)}</button>`;
  const reportBtn = (k) =>
    k === "market" && d.reports.market
      ? link(root + "study", "阅读深度报告 →", "button primary")
      : d.reports[k]
      ? link(root + "full-" + k, "完整报告 →", "button")
      : "";
  const detail = (n) => link(root + "dive-" + n, "深度分析 →");
  const tabs = {
    overview: "市场画像",
    study: "深度报告",
    pool: `岗位库 ${d.rows.length}`,
    ranking: `投递决策 ${reviewed.length}`,
    dive: `岗位深析 ${dives.length}`,
    roadmap: "学习路线",
  };
  const full = tab.startsWith("full-") ? tab.slice(5) : "";
  const key = (full || tab).split("-")[0];
  if (!d.reports.market) delete tabs.study;
  if (!reviewed.length) delete tabs.ranking;
  if (!dives.length) delete tabs.dive;
  if (!d.roadmap.length) delete tabs.roadmap;
  main.innerHTML = `<div id="market"><div class="line"><div>${title(
    d.target,
    `${d.exported_at.slice(0, 10)}  ·  ${e(
      d.source === "boss" || !d.source ? "BOSS 直聘" : d.source
    )} 浏览样本  /  ${d.profile.name || "未关联简历"}`
  )}</div>${options(
    "m-run",
    "切换分析批次",
    catalog
  )}</div><div class="tabs">${Object.entries(tabs)
    .map(([k, v]) => link(root + k, v, key === k ? "active" : ""))
    .join("")}</div><div id="m-content"></div></div>`;
  $("m-run").hidden = catalog.length < 2;
  $("m-run").value = run;
  $("m-run").onchange = (ev) => (location.hash = "market/" + ev.target.value);
  const content = $("m-content");
  if (d.changes?.length)
    content.before(
      Object.assign(document.createElement("p"), {
        className: "m-callout",
        textContent:
          "以下证据已变化，当前个人判断仍为旧版本，请重新复核。" +
          d.changes.join("、"),
      })
    );
  const refLink = (ref) => {
    const [id, r, q] = ref.split("/");
    return link(roundHref(id, r, q), id + " · " + r + " 面 Q" + q);
  };
  const counts = (rows) =>
    d.axes.map((axis) => rows.filter((r) => r.axes.includes(axis)).length);
  function radar(labels, values, current) {
    const point = (i, v) => [
      210 + 112 * v * Math.sin((i * 2 * Math.PI) / labels.length),
      156 - 112 * v * Math.cos((i * 2 * Math.PI) / labels.length),
    ];
    const poly = (vs, cl) =>
      `<polygon class="${cl}" points="${vs
        .map((v, i) => point(i, v).join(","))
        .join(" ")}"/>`;
    const points = (vs) =>
      vs
        .map((v, i) =>
          v == null
            ? ""
            : `<circle cx="${point(i, v)[0]}" cy="${point(i, v)[1]}" r="4"/>`
        )
        .join("");
    return `<svg class="m-radar" viewBox="0 0 420 318" role="img" aria-label="${e(
      labels
        .map((x, i) => x + " " + (current ? values[i] * 4 : pct(values[i], 1)))
        .join("，")
    )}">${[1, 0.75, 0.5, 0.25]
      .map((v) =>
        poly(
          labels.map(() => v),
          "grid"
        )
      )
      .join("")}${labels
      .map(
        (x, i) =>
          `<line x1="210" y1="156" x2="${point(i, 1)[0]}" y2="${
            point(i, 1)[1]
          }"/>`
      )
      .join("")}${poly(values, "demand")}${points(values)}${
      current
        ? `<g class="actual">${
            current.includes(null) ? "" : poly(current, "")
          }${points(current)}</g>`
        : ""
    }${labels
      .map((x, i) => {
        const [a, b] = point(i, i % 3 ? 1.49 : 1.29);
        return `<text x="${a}" y="${b - 1}">${e(x)}<tspan x="${a}" dy="17">${
          current
            ? `目标 ${values[i] * 4} · ${
                current[i] == null ? "待证" : current[i] * 4
              }`
            : pct(values[i], 1)
        }</tspan></text>`;
      })
      .join("")}</svg>`;
  }
  function overview() {
    const compare = d.axes.every((a) => d.comparison[a]);
    content.innerHTML = `<div class="m-kpi">${[
      ["采集岗位", d.rows.length, "条"],
      ["有效样本", valid.length, "条"],
      [
        "覆盖公司",
        new Set(valid.map((r) => r.company_name).filter(Boolean)).size,
        "家",
      ],
      ["识别技能", skills.length, "项"],
    ]
      .map(
        ([t, v, u]) =>
          `<div>${note(t)}<div><strong>${v}</strong> ${note(u)}</div></div>`
      )
      .join("")}</div>
 <div class="m-grid">${card(
   `<div class="line"><h2>能力需求雷达</h2>${options("m-axis", "雷达图范围", [
     "全部方向",
     ...(d.personal ? ["个人目标市场"] : []),
     ...groups,
     ...(compare ? ["目标与个人"] : []),
   ])}</div><div id="m-plot"></div>`
 )}
 ${card(
   `<div class="line"><h2>高频技能</h2>${note(
     "按岗位去重"
   )}</div><div id="m-bars"></div>`
 )}</div>
 <div id="m-compare"></div>${heading("样本解读", reportBtn("market"))}
 ${valid.length < 10 ? `<p>有效样本少于 10 条，仅适合初步观察。</p>` : ""}
 ${d.market
   .map((x, i) => `<p class="m-read"><b>0${i + 1}</b>${e(x)}</p>`)
   .join("")}
 ${heading("岗位方向", link(root + "pool", "查看全部及排除项 →"))}
 <div class="m-groups">${groups
   .map(
     (g) =>
       `<button data-group="${e(g)}">${e(g)} · ${
         valid.filter((r) => r.group === g).length
       }</button>`
   )
   .join("")}</div>
 ${fold(
   "统计口径与限制",
   text(
     "雷达图按 JD 正文关键词计数。技能合并标题、标签和正文中的同义词。同一岗位可命中多个维度。提及频率不能说明掌握深度，本批样本不能代表整个市场。"
   )
 )}`;
    function paint() {
      const mode = $("m-axis").value,
        match = mode === "目标与个人",
        rows =
          mode === "个人目标市场"
            ? valid.filter((r) => !d.personal[r.n])
            : groups.includes(mode)
            ? valid.filter((r) => r.group === mode)
            : valid;
      if (!rows.length) {
        $("m-plot").innerHTML = note("没有满足当前硬条件的样本");
        $("m-bars").innerHTML = "";
        $("m-compare").innerHTML = link("preferences", "调整画像");
        return;
      }
      const c = counts(rows),
        cmp = d.axes.map((a) => d.comparison[a]);
      $("m-plot").innerHTML = match
        ? radar(
            d.axes,
            cmp.map((x) => x.target / 4),
            cmp.map((x) => (x.current == null ? null : x.current / 4))
          ) + note("蓝色为代表岗位目标，绿色为个人证据。缺证留空。")
        : radar(
            d.axes,
            c.map((n) => n / rows.length)
          ) +
          note(
            `正文提及率 · ${rows.length} 条${
              rows.length < 10 ? " · 小样本，仅作观察" : ""
            }`
          );
      $("m-compare").innerHTML =
        mode === "个人目标市场"
          ? link(
              root + "pool-personal",
              "查看 " + rows.length + " 个目标岗位 →"
            ) +
            "　" +
            note("仅重算上方图表，以下报告仍为整体样本。")
          : match
          ? heading("岗位要求与个人证据", link("profile", "能力档案 →")) +
            note(
              "1 理解 · 2 常规操作 · 3 独立排障 · 4 设计优化。各轴选取代表岗位，非市场均值。"
            ) +
            table(
              "能力对比",
              ["维度", "目标岗位", "要求", "个人", "判断依据"],
              cmp.map((x, i) => [
                e(d.axes[i]),
                jobBtn(job(x.n)),
                x.target,
                x.current ?? "待证",
                e(x.note),
              ])
            )
          : "";
      const filtered = skills
        .map((s) => ({
          ...s,
          hits: rows.filter((r) =>
            r.screening.skillEvidence.some((v) => v.id === s.id)
          ),
        }))
        .filter((s) => s.hits.length)
        .sort((a, b) => b.hits.length - a.hits.length);
      $("m-bars").innerHTML =
        filtered
          .slice(0, 8)
          .map(
            (s) =>
              `<button class="m-bar" data-skill="${e(s.id)}" data-group="${e(
                rows === valid ? "" : mode
              )}"><span>${e(s.name)}</span><progress max="${
                rows.length
              }" value="${s.hits.length}"></progress><span>${s.hits.length}/${
                rows.length
              }</span><b>${pct(s.hits.length, rows.length)}</b></button>`
          )
          .join("") + note("点击技能查看命中岗位及来源");
    }
    $("m-axis").onchange = paint;
    paint();
  }
  function pool(group = "", skill = "") {
    content.innerHTML = `<div class="row"><input id="m-search" type="search" placeholder="搜索岗位、公司或正文" aria-label="搜索岗位">${options(
      "m-group",
      "筛选范围",
      [
        "全部岗位",
        "有效样本",
        ...(d.personal ? ["个人目标市场", "个人条件排除"] : []),
        "待复核",
        "已复核",
        "硬性冲突",
        ...groups,
        "已排除",
      ]
    )}${options("m-skill", "筛选技能", [
      "全部技能",
      ...skills.map((s) => s.name),
    ])}<small id="m-num"></small></div><div id="m-list"></div>`;
    if (
      groups.includes(group) ||
      [
        "有效样本",
        "待复核",
        "硬性冲突",
        "个人目标市场",
        "个人条件排除",
      ].includes(group)
    )
      $("m-group").value = group;
    if (skill)
      $("m-skill").value =
        skills.find((s) => s.id === skill)?.name || "全部技能";
    function filter() {
      const g = $("m-group").value,
        s = skills.find((v) => v.name === $("m-skill").value),
        q = $("m-search").value.toLowerCase().trim();
      const rows = d.rows.filter(
        (r) =>
          (g === "全部岗位" ||
            (g === "有效样本" && r.group) ||
            (g === "个人目标市场" &&
              r.group &&
              d.personal &&
              !d.personal[r.n]) ||
            (g === "个人条件排除" && d.personal?.[r.n]) ||
            (g === "待复核" && pending.has(r.n)) ||
            (g === "已复核" && reviewed.some((x) => x.n === r.n)) ||
            (g === "硬性冲突" && blocked.some((x) => x.n === r.n)) ||
            g === r.group ||
            (g === "已排除" && r.excluded)) &&
          (!s || r.screening.skillEvidence.some((x) => x.id === s.id)) &&
          [r.job_name, r.company_name, r.description].some((x) =>
            x.toLowerCase().includes(q)
          )
      );
      $("m-num").textContent = rows.length + " 条";
      $("m-list").innerHTML = rows.length
        ? table(
            "岗位库",
            [
              "岗位 / 公司",
              "薪资",
              "年限",
              "方向或排除原因",
              "初筛",
              "投递复核",
            ],
            rows.map((r) => [
              jobBtn(r, `${r.n} · ${r.job_name}`) +
                "<br>" +
                note(r.company_name),
              e(r.salary),
              e(r.experience),
              e(d.personal?.[r.n] || r.group || r.excluded),
              r.group
                ? e(r.screening.score ?? "—") +
                  (r.screening.review?.length
                    ? "<br>" + note("需核对职责")
                    : "")
                : "—",
              r.group
                ? e(reviewed.find((x) => x.n === r.n)?.label || "待复核")
                : "—",
            ])
          )
        : note("未找到匹配岗位");
    }
    for (const name of ["m-search", "m-group", "m-skill"])
      $(name).oninput = filter;
    filter();
  }
  function ranking() {
    const top = ranked.filter((r) => r.score >= 55).slice(0, 3);
    const scoreInfo = ranked[0]?.missing;
    const brief = (r) => jobBtn(job(r.n), "#" + r.n + " " + job(r.n).job_name);
    content.innerHTML =
      heading("投递顺序", reportBtn("ranking")) +
      `<div class="m-scope">${note(
        "有效 " +
          valid.length +
          " · 已复核 " +
          reviewed.length +
          " · 参与排序 " +
          ranked.length
      )}
       ${link(root + "pool-pending", "待复核 " + pending.size)} ${link(
        root + "pool-stop",
        "硬性冲突 " + blocked.length
      )}</div>` +
      (top.length
        ? card(
            "<h3>先确认这 " +
              top.length +
              " 件事</h3>" +
              top
                .map(
                  (r) =>
                    `<div class="m-next">${brief(r)}<span>${e(
                      r.ask
                    )}</span></div>`
                )
                .join("")
          )
        : note("目前没有建议优先沟通的岗位。")) +
      (d.selection
        ? fold(
            "为什么这样选、这样排",
            text(
              d.selection.scope +
                "\n" +
                d.selection.comparison +
                "\n" +
                d.selection.gaps
            )
          )
        : "") +
      (ranked.length
        ? heading("已复核岗位", note("决策分按已评权重折算"))
        : "") +
      (scoreInfo
        ? note(
            "已评权重 " +
              ranked[0].base +
              "/100 · 未评项 " +
              (scoreInfo.join("、") || "无") +
              "。初筛分仅用于查找候选。"
          )
        : "") +
      ranked
        .map((r, i) => {
          const j = job(r.n);
          const breakdown = ["方向", "技能", "职责", "薪资", "偏好", "清晰度"]
            .map(
              (v, k) =>
                v +
                " " +
                (r.scores[k] == null
                  ? "未评"
                  : r.scores[k] + "/" + [25, 25, 20, 15, 10, 5][k])
            )
            .join(" · ");
          return card(`<div class="line"><h3>${i + 1}. ${brief(r)}</h3>${select(
            "job-" + r.n,
            d.states
          )}</div>
        ${note(j.company_name + " · " + j.salary + " · " + j.group)}
        <div class="row">${tags([
          r.label,
          "决策 " + r.score + "/100",
          "置信度" + r.confidence,
        ])}${d.dives[r.n] ? detail(r.n) : ""}</div>
        <p>${e(r.reason)}</p><p class="m-warn">${e(r.risk)}</p>
        ${fold(
          "分项得分与沟通问题",
          text(
            breakdown +
              "\n初筛 " +
              (j.screening.score ?? "未评") +
              " · " +
              (r.gate === "PASS" ? "未发现冲突" : "有待确认项") +
              "\n" +
              r.ask
          )
        )}`);
        })
        .join("") +
      (blocked.length
        ? heading("硬性冲突 · 不参与排序") +
          blocked
            .map((r) =>
              card(
                brief(r) + `<p class="m-warn">${e(r.stop)}</p>${note(r.ask)}`
              )
            )
            .join("")
        : "");
  }
  function dive() {
    const n =
        Number(tab.split("-")[1]) ||
        d.ranking.find((r) => d.dives[r.n])?.n ||
        dives[0],
      x = d.dives[n];
    if (!x) {
      content.innerHTML = note("暂无该岗位的深度分析");
      return;
    }
    content.innerHTML =
      `<div class="row">${dives
        .map((id) =>
          link(
            root + "dive-" + id,
            job(id).job_name,
            "button " + (+id === +n ? "primary" : "")
          )
        )
        .join("")}</div>` +
      heading(job(n).company_name, reportBtn("dive-" + n)) +
      `<p class="m-callout">${e(x.verdict)}</p>` +
      `<div class="row">${jobBtn(job(n), "查看原始 JD")}${select(
        "job-" + n,
        d.states
      )}${note("简历 · " + d.profile.resume)}</div>` +
      (x.role
        ? fold(
            "岗位职责与关键门槛",
            text([x.role, x.fit, x.gate, x.risk].join("\n\n"))
          )
        : "") +
      heading("投递前准备", link(root + "roadmap", "查看学习路线 →")) +
      x.plan
        .map(
          (v, i) =>
            `<p class="m-next"><b>${
              ["今天", "三天内", "一周内"][i] || "准备"
            }</b> ${e(v)}</p>`
        )
        .join("") +
      link("projects/" + run + "/" + n, "查看这个岗位的项目组合 →", "button") +
      heading("简历与岗位要求") +
      table(
        "逐项判断",
        ["岗位要求", "简历证据", "判断"],
        x.mapping.map((v) => v.map(e))
      ) +
      heading("历史模拟面试", link("profile", "查看能力档案 →")) +
      (x.progress ? `<p>${e(x.progress)}</p>` : "") +
      fold(
        "查看关联面试与复测证据（" +
          (x.evidence.length + (x.practice?.length || 0)) +
          " 条）",
        Object.entries(x.relations)
          .map(
            ([id, reason]) =>
              `<p class="m-read">${link(
                "report/" + id + "/jd",
                x.evidence.find((q) => q.app === id)?.company || id
              )}${e(reason)}</p>`
          )
          .join("") +
          (x.evidence.length
            ? table(
                "面试证据",
                ["时间", "原题", "维度", "评分", "评语"],
                x.evidence.map((q) => [
                  e(q.date.slice(0, 10)),
                  link(
                    roundHref(q.app, q.round, q.index),
                    `${q.company} · ${q.round} 面 Q${q.index}`
                  ),
                  e(q.dimension),
                  e(q.score) + "/5",
                  e(q.reason),
                ])
              )
            : note("没有可关联的历史记录")) +
          (x.practice?.length
            ? heading("专项训练与复测") +
              table(
                "专项证据",
                ["日期", "查看原答", "作答方式", "得分", "尚需验证"],
                x.practice.map((t) => [
                  e(t.date.slice(0, 10)),
                  link("compare/" + t.question + "/" + t.attempt, t.question),
                  t.assisted ? "参考后" : "独立",
                  e(t.score) + "/100",
                  e(t.gaps),
                ])
              )
            : "") +
          ""
      ) +
      (x.probes
        ? fold(
            "简历调整与面试追问",
            text(x.resume_change) +
              table(
                "模拟追问",
                ["追问", "判断依据"],
                x.probes.map((row) => row.map(e))
              )
          )
        : "");
  }
  function roadmap() {
    const step = (r, i) =>
      card(
        `<div class="line"><h3>0${i + 1}　${e(r.title)}</h3>${select(
          "step-" + (r.id ?? i),
          d.learning
        )}</div>
       <div class="row">${tags([r.priority])}${(r.jobs || [])
          .map((n) => jobBtn(job(n), "#" + n))
          .join(" ")}</div>
       <p>${e(r.why || r.action)}</p><p class="m-good">验收 · ${e(
          r.verify
        )}</p>` +
          fold(
            "练习步骤、交付物与证据",
            text(
              [r.target, r.action, r.deliverable].filter(Boolean).join("\n")
            ) +
              `<div class="row">${(r.refs || [])
                .map(refLink)
                .join(" ")}</div><div class="row">${(r.questions || [])
                .map((id) => link("question/" + id, "练习 " + id + " ↗"))
                .join(" ")}</div>`
          )
      );
    const rows = d.roadmap.map(step);
    content.innerHTML =
      heading("学习与复测", reportBtn("roadmap")) +
      note("按求职优先级安排。手动进度不会改变能力等级。") +
      rows.slice(0, 3).join("") +
      (rows.length > 3
        ? fold("后续任务 · " + (rows.length - 3), rows.slice(3).join(""))
        : "") +
      (d.defer ? fold("暂缓与调整条件", text(d.defer)) : "") +
      heading("已有判断", link("profile", "查看能力档案 →")) +
      d.levels
        .filter((s) => s.assessment)
        .map((s) =>
          fold(
            s.name + " · " + s.candidate_level + " · " + s.assessment.status,
            text(s.assessment.basis + "\n" + s.assessment.limit) +
              s.assessment.refs.map(refLink).join("　")
          )
        )
        .join("") +
      fold(
        "全部技能矩阵 · " + d.levels.length + " 项",
        note("词典等级仅供参考。未经验证的能力保留未定级。") +
          table(
            "技能矩阵",
            ["技能", "需求", "画像", "入门", "成长"],
            d.levels.map((s) => [
              e(s.name),
              s.demand_count + "/" + valid.length,
              e(s.candidate_level === "unknown" ? "未定级" : s.candidate_level),
              e(s.entry_target),
              e(s.growth_target),
            ])
          )
      );
  }
  if (
    (key === "study" && d.reports.market) ||
    (full && Object.hasOwn(d.reports, full))
  ) {
    content.innerHTML =
      '<div class="hiring-study"><article>正在加载报告…</article></div>';
    const study = content.firstElementChild;
    if (full)
      content.insertAdjacentHTML(
        "afterbegin",
        link(root + full, "← 返回分析摘要")
      );
    api("markdown", { source: d.reports[full || "market"] })
      .then((html) => {
        if (!study.isConnected) return;
        study.querySelector("article").innerHTML = html;
        enhanceStudy(study, d.rows.length, pageListeners.signal);
      })
      .catch(fail);
  } else if (key === "pool") {
    const [, group, ...skill] = tab.split("-");
    pool(
      groups[group] ||
        {
          personal: "个人目标市场",
          pending: "待复核",
          stop: "硬性冲突",
          valid: "有效样本",
        }[group] ||
        "",
      skill.join("-")
    );
  } else if (key === "ranking") ranking();
  else if (key === "dive") dive();
  else if (key === "roadmap") roadmap();
  else overview();
  const container = $("market");
  container.onchange = async (ev) => {
    const node = ev.target,
      k = node.dataset.progress;
    if (!k) return;
    node.disabled = true;
    try {
      d.status = await api("recruiting/" + run, {
        revision: d.revision,
        key: k,
        value: node.value,
      });
      $("status").textContent = "";
    } catch (err) {
      node.value = d.status[k] || node.options[0].value;
      fail(err);
    } finally {
      node.disabled = false;
    }
  };
  container.onclick = async (ev) => {
    const b = ev.target.closest("button");
    if (!b) return;
    const { jd, group, skill } = b.dataset;
    if (group !== undefined) {
      location.hash =
        root +
        "pool-" +
        (group === "个人目标市场"
          ? "personal"
          : group
          ? groups.indexOf(group)
          : "valid") +
        "-" +
        (skill || "");
      return;
    }
    if (!jd) return;
    const drawer = $("drawer");
    let html = "";
    if (jd) {
      const j = job(jd),
        m = j.screening;
      html = `<h2>${e(j.job_name)}</h2><p>${e(j.company_name)}</p>${tags([
        j.city,
        j.salary,
        j.experience,
        j.degree,
      ])}<p>${e(j.group || j.excluded)}</p>${d.dives[jd] ? detail(jd) : ""} ${
        j.group
          ? link("projects/" + run + "/" + jd, "推荐项目", "button") +
            ' <button id="m-prepare">加入面试准备</button>'
          : ""
      }${
        j.group && m.review?.length
          ? `<p class="m-callout">${e(m.review.join("。"))}</p>`
          : ""
      }${heading("原始 JD")}${text(j.description)}${heading(
        "技能来源"
      )}${m.skillEvidence
        .map(
          (s) =>
            `<p>${e(skills.find((t) => t.id === s.id)?.name || s.id)} · ${e(
              s.sources
                .map(
                  (a) =>
                    ({ description: "正文", skills: "标签", job_name: "标题" }[
                      a
                    ])
                )
                .join(" / ")
            )}</p>`
        )
        .join("")}${fold(
        "初筛依据",
        text([...m.hardStopReasons, ...m.reasons].join("\n"))
      )}`;
    }
    drawer.innerHTML = `<form method="dialog"><button>关闭</button></form><article class="m-doc">${html}</article>`;
    if ($("m-prepare"))
      $("m-prepare").onclick = () => {
        drawer.close();
        $("company").value = job(jd).company_name;
        $("position").value = job(jd).job_name;
        $("jd").value = job(jd).description;
        $("create").showModal();
      };
    drawer.showModal();
    drawer.scrollTop = 0;
  };
}
