"use strict";
// The same reader runs in the workspace and in the offline HTML export.
function enhanceStudy(root, jobCount, signal) {
  const article = root.querySelector("article");
  const sections = [...article.querySelectorAll("h2")];
  const sidebar = document.createElement("aside");
  const label = document.createElement("strong");
  label.textContent = "报告目录";
  sidebar.append(label);
  const links = sections.map((s, i) => {
    const b = document.createElement("button");
    b.textContent = s.textContent;
    b.onclick = () => s.scrollIntoView({ block: "start" });
    sidebar.append(b);
    return b;
  });
  const print = document.createElement("button");
  print.textContent = "打印 / 存为 PDF";
  print.onclick = () => window.print();
  sidebar.append(print);
  root.prepend(sidebar);
  const mark = () => {
    const current = Math.max(
      0,
      sections.findLastIndex((s) => s.getBoundingClientRect().top < 100)
    );
    links.forEach((b, i) => b.classList.toggle("on", i === current));
  };
  window.addEventListener("scroll", mark, { passive: true, signal });
  mark();
  const mobile = document.createElement("select");
  mobile.setAttribute("aria-label", "跳转到报告章节");
  mobile.add(new Option("跳转章节", ""));
  sections.forEach((s, i) => mobile.add(new Option(s.textContent, i)));
  mobile.onchange = () => {
    if (mobile.value !== "") links[Number(mobile.value)].click();
    mobile.value = "";
  };
  root.prepend(mobile);
  for (const t of article.querySelectorAll("table")) {
    const wrap = document.createElement("div");
    wrap.className = "study-table";
    wrap.tabIndex = 0;
    const headers = Array.from(t.rows[0].cells, (cell) => cell.textContent);
    if (headers.length < 6 && t.tHead) wrap.classList.add("study-stack");
    wrap.setAttribute("aria-label", t.rows[0].innerText);
    t.before(wrap);
    wrap.append(t);
    for (const row of t.querySelectorAll("tbody tr")) {
      for (const cell of row.cells) {
        cell.dataset.column = headers[cell.cellIndex];
        const match = cell.textContent
          .trim()
          .match(/^(\d+)\/(\d+)（[\d.]+%）$/);
        if (!match || Number(match[2]) === 0) continue;
        const bar = document.createElement("progress");
        bar.max = Number(match[2]);
        bar.value = Number(match[1]);
        bar.setAttribute(
          "aria-label",
          row.cells[0].textContent +
            " " +
            t.rows[0].cells[cell.cellIndex].textContent
        );
        cell.append(bar);
        cell.classList.add("frequency");
      }
    }
  }
  for (const cell of article.querySelectorAll(".study-stack td")) {
    const value = document.createElement("div");
    value.append(...cell.childNodes);
    cell.append(value);
  }
  if (!jobCount) return;
  const walker = document.createTreeWalker(article, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walker.nextNode())
    if (/#\d+/.test(walker.currentNode.data)) nodes.push(walker.currentNode);
  for (const node of nodes) {
    if (node.parentElement.closest("a,code,pre,button")) continue;
    const parts = node.data.split(/(#\d+)/g);
    node.replaceWith(
      ...parts.map((s) => {
        if (!/^#\d+$/.test(s) || +s.slice(1) < 1 || +s.slice(1) > jobCount)
          return s;
        const b = document.createElement("button");
        b.className = "study-ref";
        b.textContent = s;
        b.dataset.jd = s.slice(1);
        b.title = "查看岗位原文 " + s;
        return b;
      })
    );
  }
}
