const CACHE_NAME = 'coastflow-offline-v3'
const APP_SHELL = ['/', '/index.html', '/manifest.json']

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)))
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key)))))
  self.clients.claim()
})

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url)
  if (url.pathname === '/api/contacts' || url.pathname === '/api/alerts') {
    event.respondWith(networkFirstWithCache(event.request))
    return
  }
  // Never cache other API responses. A transient backend error must not become
  // a permanent offline response for cargo, uploads, or other live features.
  if (url.pathname.startsWith('/api/')) return
  if (event.request.method === 'GET' && url.origin === self.location.origin) {
    event.respondWith(caches.match(event.request).then((cached) => cached || fetch(event.request).then((response) => {
      const copy = response.clone()
      caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy))
      return response
    })))
  }
})

async function networkFirstWithCache(request) {
  try {
    const response = await fetch(request)
    const payload = await response.clone().json()
    const trimmed = request.url.endsWith('/api/alerts') ? payload.slice(0, 20) : payload
    const cachedResponse = new Response(JSON.stringify(trimmed), { headers: { 'Content-Type': 'application/json' } })
    await caches.open(CACHE_NAME).then((cache) => cache.put(request, cachedResponse))
    return response
  } catch (_) {
    return (await caches.match(request)) || new Response(JSON.stringify([]), { headers: { 'Content-Type': 'application/json' } })
  }
}
