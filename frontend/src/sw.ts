// The app's service worker: offline app shell (what vite-plugin-pwa generated
// before) plus web push notifications
import { clientsClaim } from "workbox-core";
import { cleanupOutdatedCaches, createHandlerBoundToURL, precacheAndRoute } from "workbox-precaching";
import { NavigationRoute, registerRoute } from "workbox-routing";
import { handleNotificationClick, handlePush, NotificationData, PushPayload, WorkerApis } from "./push-handlers";

declare const self: ServiceWorkerGlobalScope & {
    __WB_MANIFEST: Array<{ url: string; revision: string | null }>;
};

// registerType "autoUpdate": a new version takes over without waiting
self.skipWaiting();
clientsClaim();

cleanupOutdatedCaches();
precacheAndRoute(self.__WB_MANIFEST);
// The API and Auth0 are always fetched from the network
registerRoute(new NavigationRoute(createHandlerBoundToURL("index.html"), { denylist: [/^\/api\//] }));

const worker: WorkerApis = {
    showNotification: (title, options) => self.registration.showNotification(title, options),
    fetch: (url, init) => fetch(url, init),
    openWindow: (url) => self.clients.openWindow(url),
    focusOpenWindow: async (url) => {
        const [open] = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
        if (!open) return false;
        await open.focus();
        await open.navigate(url);
        return true;
    },
};

self.addEventListener("push", (event) => {
    if (!event.data) return;
    event.waitUntil(handlePush(worker, event.data.json() as PushPayload));
});

self.addEventListener("notificationclick", (event) => {
    event.notification.close();
    event.waitUntil(handleNotificationClick(worker, event.action, event.notification.data as NotificationData));
});
