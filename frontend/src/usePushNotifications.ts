import { useEffect, useState } from "react";
import { showAlert } from "./alert";
import apiService from "./api";
import { disablePush, enablePush, getPushState, PushState } from "./push";

type Busy = "toggle" | "test" | null;

/** This device's web push state, and the actions that change it */
export function usePushNotifications() {
    // null until the browser and the server have been asked
    const [state, setState] = useState<PushState | null>(null);
    const [busy, setBusy] = useState<Busy>(null);

    useEffect(() => {
        getPushState()
            .then(setState)
            .catch((error) => {
                console.error("Error reading push state:", error);
                setState("unavailable");
            });
    }, []);

    const run = async (kind: Exclude<Busy, null>, action: () => Promise<void>) => {
        setBusy(kind);
        try {
            await action();
        } catch (error) {
            console.error("Push notifications error:", error);
            showAlert("Error", error instanceof Error ? error.message : "Error desconocido");
        } finally {
            setBusy(null);
        }
    };

    // Must run from a tap: browsers only show the permission prompt then
    const turnOn = () => run("toggle", async () => setState(await enablePush()));

    const turnOff = () =>
        run("toggle", async () => {
            await disablePush();
            setState("off");
        });

    const sendTest = () =>
        run("test", async () => {
            const response = await apiService.sendPushTest();
            if (!response.success) {
                showAlert("No se pudo enviar", response.error || "Error desconocido");
            }
        });

    return { state, busy, turnOn, turnOff, sendTest };
}
