// DPGS HQ /v2/ service worker (scope /v2/). Opens instantly and works offline: the app shell (index + built files) is
// kept, and the app shows the last data it saved on the device. Pushes and notification taps as in today's app.
const C = 'dpgs-hq-v2-1';
const SHELL = '/v2/';
self.addEventListener('install', e => { e.waitUntil(caches.open(C).then(c => c.add(SHELL)).catch(() => {})); self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('dpgs-hq-v2') && k !== C).map(k => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin) return;
  if (r.mode === 'navigate' && u.pathname.startsWith('/v2')) {
    // network first; keep the newest shell; offline or bot restarting (5xx) -> the saved shell
    e.respondWith(fetch(r).then(res => {
      if (res.ok && res.headers.get('content-type')?.includes('text/html') && !res.redirected) {
        const copy = res.clone(); caches.open(C).then(c => c.put(SHELL, copy));
      }
      return res.status >= 500 ? caches.match(SHELL).then(s => s || res) : res;
    }).catch(() => caches.match(SHELL)));
    return;
  }
  if (u.pathname.startsWith('/v2/assets/') || u.pathname.startsWith('/static/')) {
    // built files have their hash in the name: keep them for good
    e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(C).then(c => c.put(r, copy)); }
      return res;
    })));
  }
});
// Old-app paths in pushes (/ranks, /me, /u/123, ...) open the same page in /v2/.
const v2 = p => p.startsWith('/v2') ? p : '/v2' + (p === '/' ? '/' : p);
self.addEventListener('push', e => {
  let d = {}; try { d = e.data.json(); } catch (x) {}
  e.waitUntil(self.registration.showNotification(d.title || 'DPGS HQ', { body: d.body || '', icon: '/static/icon-192.png',
    badge: '/static/icon-192.png', tag: d.tag, data: { url: v2(d.url || '/') } }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL(e.notification.data.url || '/v2/', self.location.origin).href;
  e.waitUntil((async () => {
    const ws = await clients.matchAll({ type: 'window', includeUncontrolled: true });
    const w = ws.find(x => x.url.startsWith(self.location.origin + '/v2'));
    if (w) {
      let f = w; try { f = (await w.focus()) || w; } catch (x) {}
      try { if (f.navigate && await f.navigate(url)) return; } catch (x) {}
      try { f.postMessage({ go: url }); return; } catch (x) {}
    }
    return clients.openWindow(url);
  })());
});
