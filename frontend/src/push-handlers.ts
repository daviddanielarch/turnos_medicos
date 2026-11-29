// What the service worker does with a web push and a tap on its notification.
// Kept apart from sw.ts, with the worker APIs passed in, so it can be tested.
import { API_HOST } from "./config";

// What the backend sends (services/web_push.py PushMessage)
export interface PushPayload {
    title: string;
    body: string;
    // Opened when the notification itself is tapped
    url: string;
    // Called by the Reservar button; null when there is nothing to book
    booking_url: string | null;
}

// Kept on the notification, for when it is tapped
export interface NotificationData {
    url: string;
    booking_url: string | null;
}

export interface WorkerApis {
    showNotification(title: string, options: NotificationOptions & { actions?: NotificationAction[] }): Promise<void>;
    fetch(url: string, init: RequestInit): Promise<Response>;
    openWindow(url: string): Promise<unknown>;
    // Focuses an app window already open at the URL; false when there is none
    focusOpenWindow(url: string): Promise<boolean>;
}

interface NotificationAction {
    action: string;
    title: string;
}

const RESERVAR = "reservar";
const ICON = "/icon-192.png";
// Android draws only the badge's alpha in the status bar: an opaque image
// shows as a white square, so this is the logo in white on transparent
const BADGE = "/badge-96.png";

export function handlePush(worker: WorkerApis, payload: PushPayload): Promise<void> {
    // Only the backend can push, but trust its links no further than needed:
    // a tap opens only the app, and Reservar posts only to the API
    const data: NotificationData = {
        url: isOn(payload.url, location.origin) ? payload.url : "/",
        booking_url: payload.booking_url && isOn(payload.booking_url, API_HOST) ? payload.booking_url : null,
    };
    return worker.showNotification(payload.title, {
        body: payload.body,
        icon: ICON,
        badge: BADGE,
        data,
        actions: data.booking_url ? [{ action: RESERVAR, title: "Reservar" }] : [],
    });
}

// Whether the link, a relative one being on the app, has the same origin as base
function isOn(link: string, base: string): boolean {
    try {
        return new URL(link, location.origin).origin === new URL(base).origin;
    } catch {
        return false;
    }
}

export async function handleNotificationClick(worker: WorkerApis, action: string, data: NotificationData): Promise<void> {
    if (action === RESERVAR && data.booking_url) {
        await book(worker, data.booking_url);
        return;
    }
    if (!(await worker.focusOpenWindow(data.url))) {
        await worker.openWindow(data.url);
    }
}

// The link itself is the credential, so no login is needed; the outcome comes
// back as another notification since the app may not be open
async function book(worker: WorkerApis, bookingUrl: string): Promise<void> {
    let error: string;
    try {
        const response = await worker.fetch(bookingUrl, { method: "POST" });
        if (response.ok) {
            await worker.showNotification("Turno reservado", {
                body: "Lo vas a ver en Turnos, en Reservados.",
                icon: ICON,
                badge: BADGE,
                data: { url: "/", booking_url: null } satisfies NotificationData,
            });
            return;
        }
        const body = await response.json().catch(() => ({}));
        error = body.error || `Error ${response.status}`;
    } catch {
        error = "Sin conexión. Probá de nuevo desde la app.";
    }
    await worker.showNotification("No se pudo reservar el turno", {
        body: error,
        icon: ICON,
        badge: BADGE,
        data: { url: "/", booking_url: null } satisfies NotificationData,
    });
}
