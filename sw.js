// Portföyüm: önce ağ, ağ yoksa son kayıtlı kopya.
const KAP = 'portfoyum-v1';
const KABUK = ['./', './index.html', './manifest.webmanifest', './ikon-192.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(KAP).then(c => c.addAll(KABUK)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== KAP).map(x => caches.delete(x)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const anahtar = u.origin + u.pathname;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok) { const k = r.clone(); caches.open(KAP).then(c => c.put(anahtar, k)); }
    return r;
  }).catch(() => caches.match(anahtar).then(r => r || caches.match('./index.html'))));
});
