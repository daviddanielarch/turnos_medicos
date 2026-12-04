// The app's service worker: offline app shell (what vite-plugin-pwa generated
// before) plus web push notifications
import { clientsClaim } from "workbox-core";
import { cleanupOutdatedCaches, matchPrecache, precacheAndRoute } from "workbox-precaching";
import { NavigationRoute, registerRoute } from "workbox-routing";
import { networkFirstPage } from "./navigation";
import { handleNotificationClick, handlePush, NotificationData, PushPayload, WorkerApis } from "./push-handlers";

declare const self: ServiceWorkerGlobalScope & {
    __WB_MANIFEST: Array<{ url: string; revision: string | null }>;
};

// registerType "autoUpdate": a new version takes over without waiting
self.skipWaiting();
clientsClaim();

// Pages come from the network first, so a refresh right after a deploy shows
// it instead of the cached version; the precached index.html keeps the app
// working offline. Registered before the precache route, which would
// otherwise answer "/" from the cache. The API and Auth0 are not navigations.
registerRoute(
    new NavigationRoute(
        ({ request }) =>
            networkFirstPage(
                (signal) => fetch(request, { signal }),
                () => matchPrecache("index.html"),
            ),
        { denylist: [/^\/api\//] },
    ),
);

cleanupOutdatedCaches();
precacheAndRoute(self.__WB_MANIFEST);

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
