import { Download } from "lucide-react";
import { useInstallApp } from "../install";

/** Menu entry to install the app, while Android's browser offers it */
export default function InstallAppButton() {
    const install = useInstallApp();
    if (!install) return null;

    return (
        <button type="button" className="nav-link" onClick={install}>
            <span className="nav-icon">
                <Download size={20} />
            </span>
            Instalar
        </button>
    );
}
