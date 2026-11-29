import { KeyRound } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { showAlert } from "../alert";
import apiService, { Patient, PatientChanges } from "../api";
import { prettify } from "../format";
import { patientErrorMessage } from "../patient-errors";
import Modal from "./Modal";
import Spinner from "./Spinner";

const FORM_ID = "edit-patient-form";

interface Props {
    // The patient being edited, or null when the modal is closed
    patient: Patient | null;
    onClose: () => void;
    onSaved: () => void;
}

/** Change a patient's Allende DNI and password */
export default function EditPatientModal({ patient, onClose, onSaved }: Props) {
    const [docid, setDocid] = useState("");
    const [password, setPassword] = useState("");
    const [saving, setSaving] = useState(false);

    useEffect(() => {
        if (patient) {
            setDocid(patient.docid);
            setPassword("");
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
    const hasChanges = Object.keys(changes).length > 0;

    const save = async (event: FormEvent) => {
        event.preventDefault();
        if (!hasChanges || saving) return;
        setSaving(true);
        try {
            const response = await apiService.updatePatient(patient.id, changes);
            if (response.success) {
                onSaved();
            } else {
                showAlert(
                    "No se pudo guardar",
                    response.error === "Invalid credentials"
                        ? "Allende rechazó el DNI o la contraseña."
                        : patientErrorMessage(response.error, "Error desconocido"),
                );
            }
        } catch (error) {
            console.error("Error updating patient:", error);
            showAlert("No se pudo guardar", "Error desconocido");
        } finally {
            setSaving(false);
        }
    };

    return (
        <Modal
            open
            title={prettify(patient.name)}
            onClose={onClose}
            footer={
                <>
                    <button type="submit" form={FORM_ID} className="btn btn-primary" disabled={!hasChanges || saving}>
                        {saving && <Spinner light />}
                        Guardar
                    </button>
                </>
            }
        >
            <form id={FORM_ID} onSubmit={save}>
                {patient.password_rejected && (
                    <p className="error-box">
                        El Allende rechazó la contraseña guardada. Ingresá la que usás hoy en su portal.
                    </p>
                )}
                <h3 className="form-section-title">
                    <KeyRound size={16} color="var(--primary)" />
                    Acceso a Allende
                </h3>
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
                        placeholder={patient.password_rejected ? "La que usás hoy en el portal" : "Dejala vacía para no cambiarla"}
                        autoComplete="new-password"
                    />
                    {hasChanges && <span className="hint">Al guardar se verifican con Allende.</span>}
                </label>
            </form>
        </Modal>
    );
}
