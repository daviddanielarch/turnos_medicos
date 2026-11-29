/**
 * Keeps the installed app on the latest deploy.
 *
 * A new service worker takes over as soon as it is installed (skipWaiting and
 * clientsClaim in vite.config.ts), and the page reloads onto it instead of
 * showing the new version only on the next cold start.
 *
 * The browser only looks for a new service worker when the app is opened from
 * scratch, and iOS can keep an installed PWA suspended for a long time, so
 * also look whenever the app comes back to the foreground.
 */
export function keepAppUpdated() {
    if (!("serviceWorker" in navigator)) return;

    // Without a controller this is the first install, not an update: the
    // page already runs the current version, so there is nothing to reload
    const isUpdate = Boolean(navigator.serviceWorker.controller);
    let reloading = false;
    navigator.serviceWorker.addEventListener("controllerchange", () => {
        if (!isUpdate || reloading) return;
        reloading = true;
        window.location.reload();
    });

    navigator.serviceWorker
        .register("/sw.js", { scope: "/" })
        .then((registration) => {
            document.addEventListener("visibilitychange", () => {
                if (document.visibilityState !== "visible") return;
                // Offline: keep the current version and look again next time
                registration.update().catch(() => undefined);
            });
        })
        .catch((error) => console.error("Service worker registration failed:", error));
}
