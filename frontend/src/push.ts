import apiService from "./api";

// What the notifications card shows for this browser
export type PushState =
    // The browser has no web push (on iPhone: until the app is installed)
    | "unsupported"
    // The server has no VAPID keys yet
    | "unavailable"
    // The user blocked notifications for the site
    | "denied"
    | "off"
    | "on";

function pushSupported(): boolean {
    return "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
}

async function currentSubscription(): Promise<PushSubscription | null> {
    const registration = await navigator.serviceWorker.ready;
    return registration.pushManager.getSubscription();
}

async function serverKey(): Promise<string | null> {
    const response = await apiService.getPushConfig();
    return (response.success && response.data?.public_key) || null;
}

export async function getPushState(): Promise<PushState> {
    if (!pushSupported()) return "unsupported";
    if (!(await serverKey())) return "unavailable";
    if (Notification.permission === "denied") return "denied";
    return Notification.permission === "granted" && (await currentSubscription()) ? "on" : "off";
}

/** Must run from a tap: browsers only show the permission prompt then */
export async function enablePush(): Promise<PushState> {
    const key = await serverKey();
    if (!key) return "unavailable";
    if ((await Notification.requestPermission()) !== "granted") return "denied";

    const registration = await navigator.serviceWorker.ready;
    const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(key),
    });
    const saved = await apiService.savePushSubscription(subscription.toJSON());
    if (!saved.success) {
        throw new Error(saved.error || "No se pudo guardar la suscripción");
    }
    return "on";
}

export async function disablePush(): Promise<void> {
    const subscription = await currentSubscription();
    if (!subscription) return;
    await apiService.deletePushSubscription(subscription.endpoint);
    await subscription.unsubscribe();
}

/** The VAPID public key comes base64url-encoded; PushManager wants the bytes */
export function urlBase64ToUint8Array(base64Url: string): Uint8Array<ArrayBuffer> {
    const padding = "=".repeat((4 - (base64Url.length % 4)) % 4);
    const base64 = (base64Url + padding).replace(/-/g, "+").replace(/_/g, "/");
    return Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
}
