import { Bell, Download, KeyRound, LucideIcon, Send, Shuffle } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { showAlert } from "../alert";
import apiService, { Patient, PatientChanges } from "../api";
import { prettify } from "../format";
import Modal from "./Modal";
import Spinner from "./Spinner";

const FORM_ID = "edit-patient-form";
const NTFY_PLAY_STORE_URL = "https://play.google.com/store/apps/details?id=io.heckel.ntfy";

interface Props {
    // The patient being edited, or null when the modal is closed
    patient: Patient | null;
    onClose: () => void;
    onSaved: () => void;
}

/** Change a patient's Allende DNI and password, and their ntfy topic */
export default function EditPatientModal({ patient, onClose, onSaved }: Props) {
    const [docid, setDocid] = useState("");
    const [password, setPassword] = useState("");
    const [ntfyTopic, setNtfyTopic] = useState("");
    const [busy, setBusy] = useState<"save" | "test" | null>(null);

    useEffect(() => {
        if (patient) {
            setDocid(patient.docid);
            setPassword("");
            setNtfyTopic(patient.ntfy_topic);
        }
    }, [patient]);

    if (!patient) {
        return null;
    }

    const changes: PatientChanges = {};
    if (docid.trim() && docid.trim() !== patient.docid) {
        changes.docid = docid.trim();
    }
    if (password) {
        changes.password = password;
    }
    if (ntfyTopic.trim() !== patient.ntfy_topic) {
        changes.ntfy_topic = ntfyTopic.trim();
    }
    const hasChanges = Object.keys(changes).length > 0;
    const checksWithAllende = changes.docid !== undefined || changes.password !== undefined;

    const save = async (event: FormEvent) => {
        event.preventDefault();
        if (!hasChanges || busy !== null) return;
        setBusy("save");
        try {
            const response = await apiService.updatePatient(patient.id, changes);
            if (response.success) {
                onSaved();
            } else {
                showAlert(
                    "No se pudo guardar",
                    response.error === "Invalid credentials"
                        ? "Allende rechazó el DNI o la contraseña."
                        : response.error || "Error desconocido",
                );
            }
        } catch (error) {
            console.error("Error updating patient:", error);
            showAlert("No se pudo guardar", "Error desconocido");
        } finally {
            setBusy(null);
        }
    };

    const sendTest = async () => {
        setBusy("test");
        try {
            const response = await apiService.sendPatientNtfyTest(patient.id);
            if (response.success) {
                showAlert("Enviada", `Revisá el canal "${patient.ntfy_topic}" en ntfy.`);
            } else {
                showAlert("No se pudo enviar", response.error || "Error desconocido");
            }
        } catch (error) {
            console.error("Error sending ntfy test:", error);
            showAlert("No se pudo enviar", "Error desconocido");
        } finally {
            setBusy(null);
        }
    };

    return (
        <Modal
            open
            title={prettify(patient.name)}
            onClose={onClose}
            footer={
                <>
                    <button type="button" className="btn btn-secondary" onClick={onClose}>
                        Cancelar
                    </button>
                    <button type="submit" form={FORM_ID} className="btn btn-primary" disabled={!hasChanges || busy !== null}>
                        {busy === "save" && <Spinner light />}
                        Guardar
                    </button>
                </>
            }
        >
            <form id={FORM_ID} onSubmit={save}>
                <SectionTitle icon={KeyRound} title="Acceso a Allende" />
                <label className="field">
                    <span className="label">DNI</span>
                    <input
                        className="input"
                        value={docid}
                        onChange={(event) => setDocid(event.target.value)}
                        inputMode="numeric"
                        autoCapitalize="none"
                        autoCorrect="off"
                    />
                </label>
                <label className="field">
                    <span className="label">Contraseña</span>
                    <input
                        className="input"
                        type="password"
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        placeholder="Dejala vacía para no cambiarla"
                        autoComplete="new-password"
                    />
                    {checksWithAllende && <span className="hint">Al guardar se verifican con Allende.</span>}
                </label>

                <SectionTitle icon={Bell} title="Avisos por ntfy" />
                <label className="field">
                    <span className="label">Canal de ntfy.sh</span>
                    <input
                        className="input"
                        value={ntfyTopic}
                        onChange={(event) => setNtfyTopic(event.target.value)}
                        placeholder="Vacío para no usar ntfy"
                        autoCapitalize="none"
                        autoCorrect="off"
                    />
                    <span className="hint">
                        Los avisos de turnos de este paciente también llegan a este canal. Suscribite a él en la app de
                        ntfy. Usá un canal difícil de adivinar: quien lo conozca ve los avisos y puede reservar.
                    </span>
                </label>
                <div className="btn-stack">
                    {/* Web Crypto's randomUUID is a secure random generator, so the channel cannot be guessed */}
                    <button
                        type="button"
                        className="btn btn-secondary btn-block"
                        onClick={() => setNtfyTopic(crypto.randomUUID())}
                        disabled={busy !== null}
                    >
                        <Shuffle size={16} color="var(--primary)" />
                        Generar canal aleatorio
                    </button>
                    <a className="btn btn-secondary btn-block" href={NTFY_PLAY_STORE_URL} target="_blank" rel="noopener noreferrer">
                        <Download size={16} color="var(--primary)" />
                        Descargar ntfy en Google Play
                    </a>
                    {patient.ntfy_topic !== "" && (
                        <button type="button" className="btn btn-secondary btn-block" onClick={sendTest} disabled={busy !== null}>
                            {busy === "test" ? <Spinner /> : <Send size={16} color="var(--primary)" />}
                            Enviar notificación de prueba
                        </button>
                    )}
                </div>
            </form>
        </Modal>
    );
}

function SectionTitle({ icon: Icon, title }: { icon: LucideIcon; title: string }) {
    return (
        <h3 className="form-section-title">
            <Icon size={16} color="var(--primary)" />
            {title}
        </h3>
    );
}
