const CACHE = "jarvis-v33";
const SHELL = ["./", "index.html", "manifest.json", "icon-192.png", "icon-512.png", "icon-180.png"];
const shellUrls = new Set(SHELL.map((path) => new URL(path, self.registration.scope).href));

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((key) => /^jarvis-v\d+$/.test(key) && key !== CACHE).map((key) => caches.delete(key))
  )).then(() => self.clients.claim()));
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET" || !shellUrls.has(request.url)
      || request.headers.has("Authorization") || request.headers.has("X-Jarvis-Key")) return;

  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      return await fetch(request, { cache: "no-store" });
    } catch (error) {
      const cached = await cache.match(request);
      if (cached) return cached;
      throw error;
    }
  })());
});

self.addEventListener("notificationclick", (event) => {
  if (event.notification.tag !== "jarvis-urgent") return;
  event.notification.close();
  event.waitUntil((async () => {
    const target = self.registration.scope;
    const windows = await self.clients.matchAll({type: "window", includeUncontrolled: true});
    const existing = windows.find((client) => shellUrls.has(client.url));
    if (existing) return existing.focus();
    return self.clients.openWindow(target);
  })());
});

self.addEventListener("push", (event) => {
  if (!event.data || event.data.text() !== "jarvis-urgent") return;
  event.waitUntil(self.registration.showNotification("JARVIS", {
    body: "Une alerte urgente est disponible. Ouvre le centre de commande.",
    tag: "jarvis-urgent", silent: true,
  }));
});
