// Service Worker for handling push notifications and caching

// Import Workbox for precaching
import { precacheAndRoute, cleanupOutdatedCaches } from 'workbox-precaching';

// Precache static assets
precacheAndRoute(self.__WB_MANIFEST);
cleanupOutdatedCaches();

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request)
      .then((response) => {
        // Cache hit - trả về response từ cache
        if (response) {
          return response;
        }
        // Không có trong cache - thực hiện fetch từ mạng
        return fetch(event.request);
      })
  );
});

self.addEventListener('activate', (event) => {
  self.clients.claim();
});

// ========== WEB PUSH NOTIFICATIONS ==========

// Handle push notification events
self.addEventListener('push', function(event) {
  if (!event.data) return;
  
  const data = event.data.json();
  
  event.waitUntil(
    // Check if any client (browser tab) is currently open
    clients.matchAll({ type: 'window', includeUncontrolled: true })
      .then(function(clientList) {
        
        // If app is open and focused, send message to app instead of showing notification
        if (clientList.length > 0 && clientList[0].focused) {
          return clientList[0].postMessage({
            type: 'PUSH_NOTIFICATION',
            data: data
          });
        }
        
        // If app is closed or not focused, show system notification
        const notificationOptions = {
          body: data.body,
          icon: '/icons/icon-192x192.png',
          badge: '/icons/badge-72x72.png',
          tag: data.data.type,  // Group similar notifications
          data: data.data,
          requireInteraction: data.data.type === 'streak_warning',  // Require action for important ones
          vibrate: [200, 100, 200],
          actions: [
            { action: 'open', title: 'Mở ngay' },
            { action: 'dismiss', title: 'Đóng' }
          ]
        };
        
        return self.registration.showNotification(data.title, notificationOptions);
      })
  );
});

// Handle notification click events
self.addEventListener('notificationclick', function(event) {
  event.notification.close();
  
  if (event.action === 'dismiss') {
    return;
  }
  
  // Navigate to relevant page based on notification type
  const urlToOpen = event.notification.data.url || '/';
  
  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true })
      .then(function(clientList) {
        // If app is already open, focus it and navigate
        for (let i = 0; i < clientList.length; i++) {
          const client = clientList[i];
          if (client.url.includes(self.location.origin)) {
            return client.focus().then(() => {
              return client.navigate(urlToOpen);
            });
          }
        }
        // If app is not open, open new window
        return clients.openWindow(urlToOpen);
      })
  );
});