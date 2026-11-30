import { useSyncExternalStore } from "react";

/**
 * Chrome's offer to install the app: fired only while the app is not
 * installed and can be, so it is also how we know it isn't installed yet.
 * Not in TypeScript's DOM types.
 */
interface BeforeInstallPromptEvent extends Event {
    prompt(): Promise<void>;
}

/** How the app can be installed here, if it can */
export type InstallOption =
    // Android: the browser's own install dialog
    | { kind: "prompt"; install: () => Promise<void> }
    // iPhone and iPad: no page can open that dialog, only explain the steps
    | { kind: "steps"; dismiss: () => void }
    | null;

// Set when the user says the app is installed, since a page in the browser can't tell
const STEPS_DISMISSED_KEY = "install-steps-dismissed";

function isAndroid(): boolean {
    return /Android/i.test(navigator.userAgent);
}

function isIOS(): boolean {
    const userAgent = navigator.userAgent;
    // iPadOS says it is a Mac; of those, only an iPad has a touch screen
    return /iPhone|iPad|iPod/.test(userAgent) || (/Macintosh/.test(userAgent) && navigator.maxTouchPoints > 1);
}

/** Whether this page is the app opened from the home screen */
function runsAsInstalledApp(): boolean {
    const { standalone } = navigator as Navigator & { standalone?: boolean };
    return standalone === true || Boolean(window.matchMedia?.("(display-mode: standalone)")?.matches);
}

let offer: BeforeInstallPromptEvent | null = null;
const listeners = new Set<() => void>();

function changed() {
    listeners.forEach((listener) => listener());
}

function setOffer(next: BeforeInstallPromptEvent | null) {
    offer = next;
    changed();
}

function stepsDismissed(): boolean {
    try {
        return localStorage.getItem(STEPS_DISMISSED_KEY) === "true";
    } catch {
        return false;
    }
}

function dismissSteps() {
    try {
        localStorage.setItem(STEPS_DISMISSED_KEY, "true");
    } catch {
        // Without storage it is offered again next time, which is harmless
    }
    changed();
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

/** How to install the app on this device; null when there is nothing to install */
export function useInstallApp(): InstallOption {
    const current = useSyncExternalStore(subscribe, () => offer);
    const dismissed = useSyncExternalStore(subscribe, stepsDismissed);

    if (current) {
        return {
            kind: "prompt",
            install: async () => {
                // An offer can only be shown once, whatever the user answers
                setOffer(null);
                await current.prompt();
            },
        };
    }
    if (isIOS() && !runsAsInstalledApp() && !dismissed) {
        return { kind: "steps", dismiss: dismissSteps };
    }
    return null;
}
