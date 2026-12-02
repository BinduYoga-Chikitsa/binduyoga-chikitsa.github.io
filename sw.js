/* Service Worker：讓梵文測驗可以離線使用。
   - 網頁先連網取得最新版（5 秒沒回應或離線才用快取），網站更新後下次開啟就是新版。
   - 版本＝網站內容雜湊（由 tools/build.py 寫入），更新時舊快取會被清掉。
   - 學習紀錄存在 localStorage，與這裡的快取無關，更新或清除快取都不影響紀錄。 */
const VERSION = '1d7a64470a12';
const CACHE = 'yoga-chikitsa-' + VERSION;
const ASSETS = ['./', './index.html', './manifest.webmanifest', './icon-180.png', './icon-192.png', './icon-512.png', './marcellus.woff2', './tiro-devanagari.woff2'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('yoga-chikitsa-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;   // 只處理本站檔案
  e.respondWith(networkFirst(req));
});
function timeout(ms) { return new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), ms)); }
async function networkFirst(req) {
  const cache = await caches.open(CACHE);
  const key = req.mode === 'navigate' ? './index.html' : req;
  try {
    const res = await Promise.race([fetch(req), timeout(5000)]);
    if (res && res.ok && res.type === 'basic') cache.put(key, res.clone());
    return res;
  } catch (err) {
    const hit = await cache.match(key, { ignoreSearch: true });
    if (hit) return hit;
    throw err;
  }
}
