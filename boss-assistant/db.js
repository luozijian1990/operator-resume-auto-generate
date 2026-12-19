// State and jobs share a transaction so switching batches and concurrent saves serialize.
async function database() {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open('boss-collector', 1);
    open.onupgradeneeded = () => {
      const db = open.result;
      const state = db.createObjectStore('state');
      const batch = newBatch('默认批次');
      state.put({ batches: [batch], active: batch.id, recording: false }, 'current');
      db.createObjectStore('jobs', { keyPath: ['batch_id', 'job_hash'] })
        .createIndex('batch', 'batch_id');
    };
    open.onsuccess = () => resolve(open.result);
    open.onerror = () => reject(open.error);
  });
}

function newBatch(name) {
  return { id: crypto.randomUUID(), name, created_at: new Date().toISOString() };
}

async function transact(mode, run) {
  const db = await database();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(['state', 'jobs'], mode);
      const state = tx.objectStore('state');
      const read = state.get('current');
      let result;
      read.onsuccess = () => run(read.result, tx.objectStore('jobs'), state, value => { result = value; });
      tx.oncomplete = () => resolve(result);
      tx.onabort = () => reject(tx.error || new Error('存储操作失败'));
    });
  } finally { db.close(); }
}

function snapshot() {
  return transact('readonly', (state, jobs, store, done) => {
    const query = jobs.index('batch').getAll(state.active);
    query.onsuccess = () => done({ ...state, jobs: query.result });
  });
}

function saveJob(record) {
  return transact('readwrite', (state, jobs, store, done) => {
    if (!state.recording) return;
    const query = jobs.get([state.active, record.job_hash]);
    query.onsuccess = () => {
      const old = query.result;
      const row = { ...old, batch_id: state.active };
      for (const [key, value] of Object.entries(record)) {
        if (!old || value?.length) row[key] = value;
      }
      row.has_detail = Boolean(row.description.trim());
      row.captured_at = old?.captured_at || record.captured_at;
      row.last_viewed_at = record.captured_at;
      row.view_count = (old?.view_count || 0) + 1;
      jobs.put(row);
      done(true);
    };
  });
}
