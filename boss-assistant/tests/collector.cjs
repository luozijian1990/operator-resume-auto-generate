const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const root = path.resolve(__dirname, '..');

async function run() {
  const context = await chromium.launchPersistentContext('', {
    channel: 'chromium', executablePath: process.env.CHROMIUM_PATH,
    args: ['--disable-extensions-except=' + root, '--load-extension=' + root],
  });
  try {
    const worker = context.serviceWorkers()[0] || await context.waitForEvent('serviceworker', {timeout:8000});
    const panel = await context.newPage();
    panel.setDefaultTimeout(6000);
    panel.on('pageerror', console.error);
    await panel.setViewportSize({width:360,height:720});
    await panel.goto(new URL('sidepanel.html',worker.url()).href);
    let requests = 0;
    await context.route('https://www.zhipin.com/**', route => {
      const url = new URL(route.request().url());
      if (url.pathname !== '/detail.json') return route.fulfill({contentType:'text/html',body:'<title>Fixture</title>'});
      requests++;
      const id = url.searchParams.get('id');
      return route.fulfill({ json:{zpData:{ jobInfo:{encryptId:'id'+id,jobName:'SRE '+id,
        salaryDesc:'20-35K',cityName:'广州',postDescription:'原始 JD '+id}, brandComInfo:{brandName:'测试公司'}}} });
    });
    async function tab() {
      const p = await context.newPage();
      await p.goto('https://www.zhipin.com/');
      return p;
    }
    const first = await tab(), second = await tab();
    const fetchJob = (p,id) => p.evaluate(async id => (await fetch('/detail.json?id='+id)).json(),id);
    await panel.click('#create');
    await panel.fill('#name','广州 SRE');
    await panel.click('#newBatch .primary');
    await panel.waitForFunction(() => document.querySelector('#batch').options.length === 2);
    await panel.click('#toggle');
    await panel.waitForSelector('#status.live');
    await Promise.all([fetchJob(first,1),fetchJob(second,2)]);
    await first.evaluate(() => {
      const xhr = new XMLHttpRequest();
      xhr.open('GET','/detail.json?id=1');
      xhr.send();
    });
    await panel.waitForFunction(() => document.querySelector('#stats').textContent.includes('重复 1 次') && document.querySelector('#count').textContent === '2');
    assert.equal(requests,3);
    await first.close();
    await second.close();
    await panel.reload();
    await panel.waitForSelector('#status.live');
    await panel.click('summary');
    await panel.waitForSelector('details p');
    if (process.env.PREVIEW) await panel.screenshot({path:process.env.PREVIEW});
    async function download(selector) {
      const waiting = panel.waitForEvent('download');
      await panel.click(selector);
      const result = await waiting;
      return JSON.parse(fs.readFileSync(await result.path(),'utf8'));
    }
    await panel.fill('#search','SRE 1');
    await panel.click('#all');
    const single = await download('#selected');
    assert.equal(single.count,1);
    assert.equal(single.jobs[0].view_count,2);
    assert.equal(single.jobs[0].description,'原始 JD 1');
    await panel.fill('#search','');
    async function seed(n) {
      await panel.evaluate(async n => {
        await transact('readwrite',(s,jobs) => {
          for (let i = state.jobs.length; i < n; i++) jobs.put({...state.jobs[0],job_hash:String(i),description:'岗位'.repeat(1500)});
        });
        await refresh();
      },n);
    }
    await seed(200);
    const data = await download('#download');
    assert.equal(data.jobs.length,200);
    assert.equal(data.batch_name,'广州 SRE');
    await seed(1001);
    await panel.click('#download');
    const a = await download('article button:first-child'), b = await download('article button:last-child');
    assert.deepEqual([a.count,b.count],[1000,1]);
    assert.equal(new Set([...a.jobs,...b.jobs].map(j => j.job_hash)).size,1001);
    await panel.click('#parts form button');
    await panel.selectOption('#batch',{index:1});
    await panel.waitForFunction(() => document.querySelector('#count').textContent === '0');
    await panel.selectOption('#batch',{index:0});
    await panel.waitForFunction(() => document.querySelector('#count').textContent === '1001');
    const paused = await tab();
    await fetchJob(paused, 'ignored');
    await panel.click('#toggle');
    await panel.waitForSelector('#status.live');
    await fetchJob(paused, 'new');
    await panel.waitForFunction(() => document.querySelector('#count').textContent === '1002');
    await panel.fill('#search','SRE new');
    await panel.click('#all');
    panel.once('dialog', dialog => dialog.accept());
    await panel.click('#remove');
    await panel.waitForFunction(() => document.querySelector('#count').textContent === '1001');
    await panel.fill('#search','SRE ignored');
    assert.equal(await panel.locator('details').count(),0);
    assert.equal(await panel.textContent('#error'),'');
    console.log('PASS fetch/XHR, two tabs, repeat, reload, search, selected, 200, 1000+1, batches');
  } finally { await context.close(); }
}
run().catch(error => {console.error(error); process.exitCode = 1;});
