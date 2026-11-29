import { BellRing } from "lucide-react";
import { usePushNotifications } from "../usePushNotifications";
import Spinner from "./Spinner";

/** Asks to turn on notifications while they are off; the switch lives in Pacientes */
export default function NotificationsPrompt() {
    const { state, busy, turnOn } = usePushNotifications();

    if (state !== "off") {
        return null;
    }

    return (
        <div className="card notify-prompt">
            <span className="avatar tile tone-primary" aria-hidden="true">
                <BellRing size={20} />
            </span>
            <div className="row-text">
                <span className="row-title">Enterate al instante</span>
                <span className="row-meta">
                    Activá las notificaciones y reservá desde el aviso, aunque la app esté cerrada.
                </span>
            </div>
            <button type="button" className="btn btn-primary notify-prompt-action" onClick={turnOn} disabled={busy !== null}>
                {busy === "toggle" && <Spinner light />}
                Activar
            </button>
        </div>
    );
}
