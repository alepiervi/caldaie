/* Service worker: tiene in memoria l'interfaccia per aprirla anche senza rete.
   I dati non passano di qui: li gestisce shim.js (memoria locale + coda delle modifiche). */
const C = 'caldaie-v1';
const CORE = ['/', '/index.html', '/shim.js', 'https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js'];
self.addEventListener('install', e => { e.waitUntil(caches.open(C).then(c => Promise.all(CORE.map(u => c.add(u).catch(() => {}))))); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== C).map(x => caches.delete(x))))); self.clients.claim(); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.pathname.startsWith('/api/')) return;
  if (u.origin === location.origin) {
    // prima la rete (così gli aggiornamenti arrivano subito), poi la copia salvata
    e.respondWith(fetch(e.request).then(r => { const cp = r.clone(); caches.open(C).then(c => c.put(e.request, cp)); return r; })
      .catch(() => caches.match(e.request).then(r => r || caches.match('/index.html'))));
  } else if (/cdnjs|fonts\.(googleapis|gstatic)/.test(u.host)) {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(x => { const cp = x.clone(); caches.open(C).then(c => c.put(e.request, cp)); return x; })));
  }
});
