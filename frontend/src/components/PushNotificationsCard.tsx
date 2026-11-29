import { Bell, BellOff, BellRing, Send } from "lucide-react";
import { useEffect, useState } from "react";
import { showAlert } from "../alert";
import apiService from "../api";
import { disablePush, enablePush, getPushState, PushState } from "../push";
import Spinner from "./Spinner";

/** Turns this device's native notifications for appointment alerts on and off */
export default function PushNotificationsCard() {
    const [state, setState] = useState<PushState | null>(null);
    const [busy, setBusy] = useState<"toggle" | "test" | null>(null);

    useEffect(() => {
        getPushState()
            .then(setState)
            .catch((error) => {
                console.error("Error reading push state:", error);
                setState("unavailable");
            });
    }, []);

    if (state === null || state === "unavailable") {
        return null;
    }

    const run = async (kind: "toggle" | "test", action: () => Promise<void>) => {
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

    return (
        <div className="card push-card">
            <div className="push-card-title">
                {state === "on" ? <BellRing size={18} /> : state === "denied" ? <BellOff size={18} /> : <Bell size={18} />}
                {state === "on" ? "Notificaciones activadas" : "Notificaciones"}
            </div>
            <p className="hint push-card-hint">{HINTS[state]}</p>
            {state === "off" && (
                <button type="button" className="btn btn-primary btn-block" onClick={turnOn} disabled={busy !== null}>
                    {busy === "toggle" ? <Spinner light /> : <Bell size={16} />}
                    Activar notificaciones
                </button>
            )}
            {state === "on" && (
                <div className="btn-stack">
                    <button type="button" className="btn btn-secondary" onClick={sendTest} disabled={busy !== null}>
                        {busy === "test" ? <Spinner /> : <Send size={16} color="var(--primary)" />}
                        Enviar prueba
                    </button>
                    <button type="button" className="btn btn-secondary" onClick={turnOff} disabled={busy !== null}>
                        {busy === "toggle" ? <Spinner /> : <BellOff size={16} />}
                        Desactivar
                    </button>
                </div>
            )}
        </div>
    );
}

const HINTS: Record<Exclude<PushState, "unavailable">, string> = {
    off: "Recibí en este dispositivo un aviso cuando aparezca un turno, con un botón para reservarlo, aunque la app esté cerrada.",
    on: "En este dispositivo vas a recibir un aviso cuando aparezca un turno, con un botón para reservarlo.",
    denied: "Bloqueaste las notificaciones para este sitio. Para recibirlas, permitilas desde la configuración del navegador.",
    unsupported:
        "Este navegador no puede recibir notificaciones. En iPhone, agregá la app a la pantalla de inicio (Compartir → Agregar a inicio) y abrila desde ahí.",
};
