importScripts('db.js');

async function configure() {
  await chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
}
chrome.runtime.onInstalled.addListener(configure);
configure();

const changes = new BroadcastChannel('boss-collector');
chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (sender.origin !== 'https://www.zhipin.com' || message.action !== 'saveJob') return;
  (async () => {
    try {
      const saved = await saveJob(message.record);
      if (saved) changes.postMessage('refresh');
      respond({ saved: Boolean(saved) });
    } catch (error) {
      changes.postMessage('保存失败，请检查本地存储空间。');
      console.error(error);
      respond({ saved: false });
    }
  })();
  return true;
});
