import { useSyncExternalStore } from "react";

/**
 * Chrome's offer to install the app: fired only while the app is not
 * installed and can be, so it is also how we know it isn't installed yet.
 * Not in TypeScript's DOM types.
 */
interface BeforeInstallPromptEvent extends Event {
    prompt(): Promise<void>;
}

/** Installing is offered from the menu only on Android */
function isAndroid(): boolean {
    return /Android/i.test(navigator.userAgent);
}

let offer: BeforeInstallPromptEvent | null = null;
const listeners = new Set<() => void>();

function setOffer(next: BeforeInstallPromptEvent | null) {
    offer = next;
    listeners.forEach((listener) => listener());
}

// Chrome can fire the offer before React renders, so listen from the start
window.addEventListener("beforeinstallprompt", (event) => {
    if (!isAndroid()) return;
    // Our menu offers it instead of Chrome's own banner
    event.preventDefault();
    setOffer(event as BeforeInstallPromptEvent);
});
window.addEventListener("appinstalled", () => setOffer(null));

function subscribe(listener: () => void) {
    listeners.add(listener);
    return () => listeners.delete(listener);
}

/** Opens the browser's install dialog; null when there is nothing to install */
export function useInstallApp(): (() => Promise<void>) | null {
    const current = useSyncExternalStore(subscribe, () => offer);
    if (!current) return null;
    return async () => {
        // An offer can only be shown once, whatever the user answers
        setOffer(null);
        await current.prompt();
    };
}
