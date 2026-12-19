(() => {
  const fields = ['job_name', 'city', 'district', 'business_district', 'salary',
    'experience', 'degree', 'industry', 'company_name', 'company_scale', 'company_stage',
    'description', 'address', 'boss_title', 'brand_introduce'];

  window.addEventListener('boss-assistant-detail', async event => {
    if (!chrome.runtime?.id || typeof event.detail !== 'string' || event.detail.length > 1000000) return;
    let data;
    try { data = JSON.parse(event.detail); } catch { return; }
    if (typeof data?.id !== 'string' || !data.id || !data.job_name) return;
    const record = {};
    for (const key of fields) record[key] = typeof data[key] === 'string' ? data[key] : '';
    for (const key of ['skills', 'welfare']) {
      record[key] = Array.isArray(data[key]) ? data[key].filter(s => typeof s === 'string') : [];
    }
    record.has_detail = Boolean(record.description.trim());
    record.captured_at = new Date().toISOString();
    const bytes = new TextEncoder().encode('analyze-job-market:v1:' + data.id);
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    record.job_hash = Array.from(digest.slice(0, 10), b => b.toString(16).padStart(2, '0')).join('');
    try {
      await chrome.runtime.sendMessage({ action: 'saveJob', record });
    } catch (error) { console.warn('岗位采集助手', error.message); }
  });
})();
