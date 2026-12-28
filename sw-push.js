/* Pitch Comedians Pavilion: phone notifications (1.32.1-ah45). Loaded by sw.js.
   Only shows a notice and opens the right page when it is tapped. No caching, no page loading: that belongs in sw.js.
   The sender (tools/push/worker.mjs) puts everything in data: {t: title, b: words, u: page, g: group}. */
self.addEventListener('push', e => {
  let d = {};
  try { const j = e.data.json(); d = j.data || {}; } catch (x) {}
  // iPhones stop notifications for good if a push shows nothing, so something is always shown
  e.waitUntil(self.registration.showNotification(d.t || 'Pitch Comedians Pavilion', {
    body: d.b || 'Open the app to see what is new.', icon: 'icon-192.png', badge: 'icon-192.png',
    tag: d.g || 'pavilion', renotify: true, data: { u: /^#[\w-]*$/.test(d.u || '') ? d.u : '#home' }
  }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const to = new URL((e.notification.data && e.notification.data.u) || '#home', self.registration.scope).href;
  e.waitUntil((async () => {
    const all = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    // an open copy of the app, but never the stream overlay or the supporters' page
    const c = all.find(w => w.url.startsWith(self.registration.scope) && !/[?&](ov|watch|tour)=/.test(w.url) && !/\/p\/[a-z]+\//.test(w.url.slice(self.registration.scope.length - 1)));
    if (c) { try { await c.focus(); c.postMessage({ pn: new URL(to).hash }); return; } catch (x) {} }
    await self.clients.openWindow(to);
  })());
});
