import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import apiService from "./api";
import { disablePush, enablePush, getPushState, urlBase64ToUint8Array } from "./push";

const PUBLIC_KEY = "BK45Fh50r8bos79CDg_H0i1E7VB1CT9fJO0xbFgGjE5NrAIFgGwZKPcFbwMTLjn52SKeDAM8yh-k2wR3hbAXf3E";
const SUBSCRIPTION_JSON = {
    endpoint: "https://fcm.googleapis.com/fcm/send/abc",
    keys: { p256dh: "BKey", auth: "secret" },
};

function fakeBrowser({ permission = "default" as NotificationPermission, subscribed = false } = {}) {
    const subscription = {
        endpoint: SUBSCRIPTION_JSON.endpoint,
        toJSON: () => SUBSCRIPTION_JSON,
        unsubscribe: vi.fn().mockResolvedValue(true),
    };
    const pushManager = {
        getSubscription: vi.fn().mockResolvedValue(subscribed ? subscription : null),
        subscribe: vi.fn().mockResolvedValue(subscription),
    };
    const notification = { permission, requestPermission: vi.fn().mockResolvedValue("granted") };
    vi.stubGlobal("Notification", notification);
    vi.stubGlobal("PushManager", function PushManager() {});
    Object.defineProperty(navigator, "serviceWorker", {
        configurable: true,
        value: { ready: Promise.resolve({ pushManager }) },
    });
    return { pushManager, notification, subscription };
}

describe("web push in the browser", () => {
    beforeEach(() => {
        vi.spyOn(apiService, "getPushConfig").mockResolvedValue({
            success: true,
            data: { public_key: PUBLIC_KEY },
        });
        vi.spyOn(apiService, "savePushSubscription").mockResolvedValue({ success: true });
        vi.spyOn(apiService, "deletePushSubscription").mockResolvedValue({ success: true });
    });

    afterEach(() => {
        vi.restoreAllMocks();
        vi.unstubAllGlobals();
        Reflect.deleteProperty(navigator, "serviceWorker");
    });

    it("turning on asks permission, subscribes with the server key and saves the subscription", async () => {
        const { pushManager, notification } = fakeBrowser();

        const state = await enablePush();

        expect(state).toBe("on");
        expect(notification.requestPermission).toHaveBeenCalled();
        const options = pushManager.subscribe.mock.calls[0][0];
        expect(options.userVisibleOnly).toBe(true);
        expect(options.applicationServerKey).toEqual(urlBase64ToUint8Array(PUBLIC_KEY));
        expect(apiService.savePushSubscription).toHaveBeenCalledWith(SUBSCRIPTION_JSON);
    });

    it("a refused permission subscribes nothing", async () => {
        const { pushManager, notification } = fakeBrowser();
        notification.requestPermission.mockResolvedValue("denied");

        expect(await enablePush()).toBe("denied");
        expect(pushManager.subscribe).not.toHaveBeenCalled();
    });

    it("turning off unsubscribes the browser and forgets it on the server", async () => {
        const { subscription } = fakeBrowser({ permission: "granted", subscribed: true });

        await disablePush();

        expect(subscription.unsubscribe).toHaveBeenCalled();
        expect(apiService.deletePushSubscription).toHaveBeenCalledWith(SUBSCRIPTION_JSON.endpoint);
    });

    it("reports each state the card has to show", async () => {
        fakeBrowser({ permission: "granted", subscribed: true });
        expect(await getPushState()).toBe("on");

        fakeBrowser({ permission: "default" });
        expect(await getPushState()).toBe("off");

        fakeBrowser({ permission: "denied" });
        expect(await getPushState()).toBe("denied");

        vi.mocked(apiService.getPushConfig).mockResolvedValue({ success: true, data: { public_key: null } });
        expect(await getPushState()).toBe("unavailable");
    });

    it("a browser without push support says so", async () => {
        Reflect.deleteProperty(navigator, "serviceWorker");

        expect(await getPushState()).toBe("unsupported");
    });

    it("decodes the base64url VAPID key into the 65 bytes of the public point", () => {
        const bytes = urlBase64ToUint8Array(PUBLIC_KEY);

        expect(bytes).toHaveLength(65);
        expect(bytes[0]).toBe(0x04);
    });
});
