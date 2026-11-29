import { Bell, BellOff, Send } from "lucide-react";
import { PushState } from "../push";
import { usePushNotifications } from "../usePushNotifications";
import Spinner from "./Spinner";
import Switch from "./Switch";

const HINTS: Record<Exclude<PushState, "unavailable">, string> = {
    off: "Recibí un aviso cuando aparezca un turno, con un botón para reservarlo, aunque la app esté cerrada.",
    on: "Te avisamos en este dispositivo cuando aparezca un turno, con un botón para reservarlo.",
    denied: "Bloqueaste las notificaciones para este sitio. Para recibirlas, permitilas desde la configuración del navegador.",
    unsupported:
        "Este navegador no puede recibir notificaciones. En iPhone, agregá la app a la pantalla de inicio (Compartir → Agregar a inicio) y abrila desde ahí.",
};

/** This device's appointment notifications: a switch, and a test once they are on */
export default function NotificationsSettings() {
    const { state, busy, turnOn, turnOff, sendTest } = usePushNotifications();

    if (state === null || state === "unavailable") {
        return null;
    }

    const canSwitch = state === "on" || state === "off";
    const blocked = state === "denied" || state === "unsupported";

    return (
        <section aria-labelledby="notifications-title">
            <h2 className="section-label" id="notifications-title">
                Notificaciones
            </h2>
            <div className="list settings">
                <div className="list-row settings-row">
                    <span className={`avatar tile ${blocked ? "tone-neutral" : "tone-primary"}`} aria-hidden="true">
                        {blocked ? <BellOff size={20} /> : <Bell size={20} />}
                    </span>
                    <div className="row-text">
                        <span className="row-title">Avisos en este dispositivo</span>
                        <span className="row-meta">{HINTS[state]}</span>
                    </div>
                    {canSwitch &&
                        (busy === "toggle" ? (
                            <span className="switch">
                                <Spinner />
                            </span>
                        ) : (
                            <Switch
                                checked={state === "on"}
                                label={state === "on" ? "Desactivar notificaciones" : "Activar notificaciones"}
                                onChange={state === "on" ? turnOff : turnOn}
                                disabled={busy !== null}
                            />
                        ))}
                </div>
                {state === "on" && (
                    <button type="button" className="list-row settings-action" onClick={sendTest} disabled={busy !== null}>
                        {busy === "test" ? <Spinner /> : <Send size={18} />}
                        Enviar notificación de prueba
                    </button>
                )}
            </div>
        </section>
    );
}
