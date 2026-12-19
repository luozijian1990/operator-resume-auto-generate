const $ = id => document.getElementById(id);
const changes = new BroadcastChannel('boss-collector');
const selected = new Set();
const expanded = new Set();
const limit = 1000;
let state;
let filtered = [];
let generation = 0;

function report(error) {
  $('error').textContent = error.message || String(error);
}

async function refresh() {
  const request = ++generation;
  const next = await snapshot();
  if (request !== generation) return;
  if (state?.active !== next.active) {
    selected.clear();
    expanded.clear();
    $('search').value = '';
  }
  state = next;
  state.jobs.sort((a,b) => b.last_viewed_at.localeCompare(a.last_viewed_at));
  const ids = new Set(state.jobs.map(job => job.job_hash));
  for (const id of selected) if (!ids.has(id)) selected.delete(id);
  $('batch').replaceChildren(...state.batches.map(b => new Option(b.name, b.id)));
  $('batch').value = state.active;
  $('status').textContent = state.recording ? '● 记录中' : '已暂停';
  $('toggle').textContent = state.recording ? '暂停记录' : '开始记录';
  for (const id of ['status','toggle']) $(id).classList.toggle('live', state.recording);
  $('toggle').disabled = false;
  $('hint').textContent = state.recording ? '所有 BOSS 标签页共享此批次，关闭侧栏仍会记录。' : '开始后，在 BOSS 直聘打开岗位详情即可记录。';
  $('count').textContent = ids.size;
  const repeats = state.jobs.reduce((sum,j) => sum + j.view_count - 1, 0);
  $('stats').textContent = '重复 ' + repeats + ' 次 · 缺正文 ' + state.jobs.filter(j => !j.has_detail).length + ' 个';
  render();
}

function updateActions() {
  const n = filtered.filter(j => selected.has(j.job_hash)).length;
  $('all').disabled = !filtered.length;
  $('all').checked = n > 0 && n === filtered.length;
  $('all').indeterminate = n > 0 && n < filtered.length;
  $('results').textContent = '当前结果 (' + filtered.length + ')';
  $('remove').disabled = $('selected').disabled = !selected.size;
  $('download').disabled = !state.jobs.length;
  $('selected').textContent = '导出选中 ' + selected.size;
  $('download').textContent = '导出全部 ' + state.jobs.length;
}

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function render() {
  if (!state) return;
  const search = $('search').value.trim().toLowerCase();
  filtered = state.jobs.filter(j => !search || [j.job_name, j.company_name, j.city, j.salary, j.description]
    .some(s => s.toLowerCase().includes(search)));
  const main = document.querySelector('main');
  const rows = filtered.map(job => {
    const id = job.job_hash;
    const row = element('div','');
    row.className = 'row';
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.setAttribute('aria-label', job.job_name);
    box.checked = selected.has(id);
    box.onchange = () => {
      box.checked ? selected.add(id) : selected.delete(id);
      updateActions();
    };
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    summary.append(element('b',job.salary), job.job_name,
      element('small',[job.company_name,job.city,job.experience,job.degree,job.has_detail ? '' : '缺正文'].filter(Boolean).join(' · ')));
    details.append(summary);
    details.open = expanded.has(id);
    details.ontoggle = () => {
      if (!details.isConnected) return;
      if (details.open) {
        expanded.add(id);
        if (!details.querySelector('p')) details.append(element('p',job.description || '未获取到岗位正文'));
      } else expanded.delete(id);
    };
    row.append(box,details);
    return row;
  });
  if (!rows.length) {
    const empty = element('p', search ? '没有匹配的岗位' : '本批次暂无记录');
    empty.className = 'empty';
    rows.push(empty);
  }
  main.replaceChildren(...rows);
  updateActions();
}

async function change(edit) {
  try {
    const active = state.active;
    await transact('readwrite', (current, jobs, store) => {
      if (current.active !== active) return;
      edit(current,jobs);
      store.put(current,'current');
    });
    changes.postMessage('refresh');
    await refresh();
  } catch (error) { report(error); }
}

$('toggle').onclick = () => change(s => { s.recording = !s.recording; });
$('batch').onchange = () => {
  const id = $('batch').value;
  change(s => { s.active = id; s.recording = false; });
};
$('create').onclick = () => $('createDialog').showModal();
$('cancel').onclick = () => $('createDialog').close();
$('newBatch').onsubmit = event => {
  event.preventDefault();
  const name = $('name').value.trim();
  if (!name || state.batches.some(b => b.name === name)) return report('请填写不重复的批次名');
  $('createDialog').close();
  $('name').value = '';
  change(s => {
    const batch = newBatch(name);
    s.batches.unshift(batch);
    s.active = batch.id;
    s.recording = false;
  });
};
$('search').oninput = render;
$('all').onchange = () => {
  for (const job of filtered) $('all').checked ? selected.add(job.job_hash) : selected.delete(job.job_hash);
  render();
};
$('remove').onclick = () => {
  const ids = [...selected];
  if (confirm('永久删除选中的 ' + ids.length + ' 个岗位（含搜索隐藏项）？')) {
    change((s,jobs) => { for (const id of ids) jobs.delete([s.active,id]); });
  }
};

function exportJobs(jobs) {
  const batch = state.batches.find(b => b.id === state.active);
  const exported_at = new Date().toISOString();
  const parts = Math.ceil(jobs.length / limit);
  function download(index) {
    const rows = jobs.slice(index * limit, (index + 1) * limit);
    const data = { schema_version: 1, source: 'boss', batch_id: batch.id, batch_name: batch.name,
      started_at: batch.created_at, exported_at, part: index + 1, parts, count: rows.length, jobs: rows };
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}));
    link.download = 'boss-jds-' + exported_at.replace(/[:.]/g,'-') + '-' + (index+1) + '.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  }
  if (parts === 1) return download(0);
  const list = document.querySelector('article');
  list.replaceChildren();
  for (let i = 0; i < parts; i++) {
    const button = element('button', '下载第 ' + (i*limit+1) + ' – ' + Math.min((i+1)*limit,jobs.length) + ' 条');
    button.onclick = () => download(i);
    list.append(button);
  }
  $('parts').showModal();
}

$('download').onclick = () => exportJobs(state.jobs);
$('selected').onclick = () => exportJobs(state.jobs.filter(j => selected.has(j.job_hash)));
changes.onmessage = event => {
  if (event.data === 'refresh') refresh().catch(report);
  else report(event.data);
};
refresh().catch(report);
