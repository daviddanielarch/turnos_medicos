import { BellRing, Download, Share, SquarePlus } from "lucide-react";
import { useState } from "react";
import { createPortal } from "react-dom";
import { APP_NAME } from "../brand";
import { useInstallApp } from "../install";
import Modal from "./Modal";

/** Menu entry to install the app: Android's install dialog, or the steps on iPhone and iPad */
export default function InstallAppButton() {
    const option = useInstallApp();
    const [showingSteps, setShowingSteps] = useState(false);
    if (!option) return null;

    const onClick = option.kind === "prompt" ? option.install : () => setShowingSteps(true);

    return (
        <>
            <button type="button" className="nav-link" onClick={onClick}>
                <span className="nav-icon">
                    <Download size={20} />
                </span>
                Instalar
            </button>
            {option.kind === "steps" &&
                // Out of the nav, whose own stacking would keep the sheet under the page
                createPortal(
                    <InstallSteps
                        open={showingSteps}
                        onClose={() => setShowingSteps(false)}
                        onInstalled={() => {
                            setShowingSteps(false);
                            option.dismiss();
                        }}
                    />,
                    document.body,
                )}
        </>
    );
}

interface InstallStepsProps {
    open: boolean;
    onClose: () => void;
    onInstalled: () => void;
}

/** iOS only installs from the browser's Share menu */
function InstallSteps({ open, onClose, onInstalled }: InstallStepsProps) {
    return (
        <Modal
            open={open}
            title="Instalar la app"
            onClose={onClose}
            footer={
                <button type="button" className="btn btn-soft" onClick={onInstalled}>
                    Ya la instalé
                </button>
            }
        >
            <p className="info-box">
                <BellRing size={18} />
                En iPhone las notificaciones de turnos solo llegan con la app instalada.
            </p>
            <ol className="install-steps">
                <li>
                    <span className="install-step-icon" aria-hidden="true">
                        <Share size={18} />
                    </span>
                    <span>
                        Tocá <strong>Compartir</strong>, el cuadrado con la flecha. En Safari puede estar dentro del
                        menú <strong>⋯</strong>.
                    </span>
                </li>
                <li>
                    <span className="install-step-icon" aria-hidden="true">
                        <SquarePlus size={18} />
                    </span>
                    <span>
                        Elegí <strong>Agregar a pantalla de inicio</strong>. Si no la ves, deslizá hacia abajo.
                    </span>
                </li>
                <li>
                    <span className="install-step-icon" aria-hidden="true">
                        <Download size={18} />
                    </span>
                    <span>
                        Tocá <strong>Agregar</strong> y abrí {APP_NAME} desde el ícono nuevo.
                    </span>
                </li>
            </ol>
        </Modal>
    );
}
