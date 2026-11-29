import { AlertCircle, CircleCheck, KeyRound, LogOut, Pencil, Plus, Trash2, Users } from "lucide-react";
import { FormEvent, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { showAlert } from "../alert";
import apiService, { Patient } from "../api";
import Avatar, { AvatarTone } from "../components/Avatar";
import EditPatientModal from "../components/EditPatientModal";
import EmptyState from "../components/EmptyState";
import Menu from "../components/Menu";
import Modal from "../components/Modal";
import NotificationsSettings from "../components/NotificationsSettings";
import PageHeader from "../components/PageHeader";
import Spinner from "../components/Spinner";
import { formatDocId, prettify } from "../format";
import { usePatientContext } from "../patient";
import { patientErrorMessage } from "../patient-errors";
import { useLogout } from "../useLogout";
import { useRefreshOnFocus } from "../useRefreshOnFocus";
import "./Patients.css";

const ADD_FORM_ID = "add-patient-form";
const EMPTY_FORM = { name: "", id_paciente: "", docid: "", password: "" };
const AVATAR_TONES: AvatarTone[] = ["primary", "success", "warning"];

/** The user's patients: pick the one the app works on, add, edit and delete them */
export default function Patients() {
    // ?agregar opens the add form, e.g. from the first-patient prompt of a new account
    const [searchParams, setSearchParams] = useSearchParams();
    const [showAddModal, setShowAddModal] = useState(searchParams.has("agregar"));
    const [deletingPatientId, setDeletingPatientId] = useState<number | null>(null);
    const [editingPatient, setEditingPatient] = useState<Patient | null>(null);
    const [formData, setFormData] = useState(EMPTY_FORM);
    const [submitting, setSubmitting] = useState(false);
    const { patients, selectedPatient, selectPatient, reloadPatients } = usePatientContext();
    const navigate = useNavigate();
    const logout = useLogout();

    useRefreshOnFocus(reloadPatients);

    const closeAddModal = () => {
        setShowAddModal(false);
        setFormData(EMPTY_FORM);
        if (searchParams.has("agregar")) setSearchParams({}, { replace: true });
    };

    const handleAddPatient = async (event: FormEvent) => {
        event.preventDefault();
        if (!formData.name || !formData.docid || !formData.password) {
            showAlert("Error", "Completá el nombre, el DNI y la contraseña.");
            return;
        }

        setSubmitting(true);
        try {
            const response = await apiService.createPatient(formData);
            if (response.success) {
                const isFirstPatient = patients.length === 0;
                closeAddModal();
                await reloadPatients();
                // The backend selects a new account's first patient; its next step is a search
                if (isFirstPatient) {
                    navigate("/searches/new");
                } else {
                    showAlert("Listo", "Paciente agregado.");
                }
            } else if (response.error === "Invalid credentials") {
                showAlert("Credenciales inválidas", "Revisá el DNI y la contraseña.");
            } else {
                showAlert("Error", patientErrorMessage(response.error, "Error al agregar paciente"));
            }
        } catch (error) {
            console.error("Error adding patient:", error);
            showAlert("Error", "Error al agregar paciente");
        } finally {
            setSubmitting(false);
        }
    };

    const deletePatient = async (patient: Patient) => {
        setDeletingPatientId(patient.id);
        try {
            const response = await apiService.deletePatient(patient.id);
            if (response.success) {
                // The backend also drops the selection if it was this patient
                await reloadPatients();
            } else {
                showAlert("Error", response.error || "Error al eliminar paciente");
            }
        } catch (error) {
            console.error("Error deleting patient:", error);
            showAlert("Error", "Error al eliminar paciente");
        } finally {
            setDeletingPatientId(null);
        }
    };

    const handleDeletePatient = (patient: Patient) => {
        showAlert("Eliminar paciente", `¿Querés eliminar a ${prettify(patient.name)}? También se borran sus búsquedas.`, [
            { text: "Cancelar", style: "cancel" },
            { text: "Eliminar", style: "destructive", onPress: () => deletePatient(patient) },
        ]);
    };

    const handleSelectPatient = (patient: Patient) => {
        selectPatient(selectedPatient?.id === patient.id ? null : patient);
    };

    return (
        <div className="page">
            <PageHeader title="Pacientes" subtitle="Elegí de quién ver turnos y búsquedas">
                <button type="button" className="btn btn-soft" onClick={() => setShowAddModal(true)}>
                    <Plus size={18} strokeWidth={2.5} />
                    Agregar
                </button>
            </PageHeader>

            {patients
                .filter((patient) => patient.password_rejected)
                .map((patient) => (
                    <RejectedPasswordNotice
                        key={patient.id}
                        patient={patient}
                        onUpdate={() => setEditingPatient(patient)}
                    />
                ))}

            {patients.length === 0 ? (
                <EmptyState
                    icon={Users}
                    title="Todavía no hay pacientes"
                    hint="Agregá un paciente con su DNI y su contraseña de Allende para empezar a buscar turnos."
                >
                    <button type="button" className="btn btn-primary" onClick={() => setShowAddModal(true)}>
                        <Plus size={18} strokeWidth={2.5} />
                        Agregar paciente
                    </button>
                </EmptyState>
            ) : (
                <ul className="list">
                    {patients.map((patient, index) => (
                        <PatientRow
                            key={patient.id}
                            patient={patient}
                            tone={AVATAR_TONES[index % AVATAR_TONES.length]}
                            selected={selectedPatient?.id === patient.id}
                            deleting={deletingPatientId === patient.id}
                            onSelect={() => handleSelectPatient(patient)}
                            onEdit={() => setEditingPatient(patient)}
                            onDelete={() => handleDeletePatient(patient)}
                        />
                    ))}
                </ul>
            )}

            <NotificationsSettings />

            <section className="mobile-only" aria-labelledby="account-title">
                <h2 className="section-label" id="account-title">
                    Cuenta
                </h2>
                <div className="list account">
                    <button type="button" className="account-logout" onClick={logout}>
                        <LogOut size={20} />
                        Cerrar sesión
                    </button>
                </div>
            </section>

            <Modal
                open={showAddModal}
                title="Agregar paciente"
                onClose={closeAddModal}
                footer={
                    <>
                        <button type="button" className="btn btn-secondary" onClick={closeAddModal}>
                            Cancelar
                        </button>
                        <button type="submit" form={ADD_FORM_ID} className="btn btn-primary" disabled={submitting}>
                            {submitting && <Spinner light />}
                            Guardar
                        </button>
                    </>
                }
            >
                <form id={ADD_FORM_ID} onSubmit={handleAddPatient} noValidate>
                    <label className="field">
                        <span className="label">Nombre *</span>
                        <input
                            className="input"
                            value={formData.name}
                            onChange={(event) => setFormData({ ...formData, name: event.target.value })}
                            placeholder="Nombre completo del paciente"
                            autoCapitalize="words"
                        />
                    </label>
                    <label className="field">
                        <span className="label">DNI *</span>
                        <input
                            className="input"
                            value={formData.docid}
                            onChange={(event) => setFormData({ ...formData, docid: event.target.value })}
                            placeholder="Número de documento"
                            inputMode="numeric"
                            autoCapitalize="none"
                            autoCorrect="off"
                        />
                    </label>
                    <label className="field">
                        <span className="label">Contraseña *</span>
                        <input
                            className="input"
                            type="password"
                            value={formData.password}
                            onChange={(event) => setFormData({ ...formData, password: event.target.value })}
                            placeholder="Contraseña"
                            autoComplete="new-password"
                        />
                    </label>
                </form>
            </Modal>

            <EditPatientModal
                patient={editingPatient}
                onClose={() => setEditingPatient(null)}
                onSaved={() => {
                    setEditingPatient(null);
                    reloadPatients();
                }}
            />
        </div>
    );
}

interface RowProps {
    patient: Patient;
    tone: AvatarTone;
    selected: boolean;
    deleting: boolean;
    onSelect: () => void;
    onEdit: () => void;
    onDelete: () => void;
}

function PatientRow({ patient, tone, selected, deleting, onSelect, onEdit, onDelete }: RowProps) {
    const name = prettify(patient.name);
    return (
        <li className={`list-row patient-row${selected ? " patient-row-selected" : ""}`}>
            <button type="button" className="row-button" aria-pressed={selected} onClick={onSelect}>
                <Avatar name={name} tone={selected ? "solid" : tone} />
                <span className="row-text">
                    <span className="row-title patient-name">
                        {name}
                        {selected && <CircleCheck size={16} color="var(--primary)" aria-label="Seleccionado" />}
                    </span>
                    <span className="row-meta">DNI {formatDocId(patient.docid)}</span>
                    {patient.password_rejected && (
                        <span className="row-meta password-rejected">
                            <AlertCircle size={14} aria-hidden="true" />
                            Contraseña incorrecta
                        </span>
                    )}
                </span>
            </button>
            {deleting ? (
                <span className="icon-btn">
                    <Spinner />
                </span>
            ) : (
                <Menu
                    label={`Más acciones para ${name}`}
                    items={[
                        { label: "Editar", icon: Pencil, onSelect: onEdit },
                        { label: "Eliminar paciente", icon: Trash2, onSelect: onDelete, danger: true },
                    ]}
                />
            )}
        </li>
    );
}

/** Allende kept rejecting the patient's password, so their searches are on hold */
function RejectedPasswordNotice({ patient, onUpdate }: { patient: Patient; onUpdate: () => void }) {
    return (
        <div className="card password-notice" role="alert">
            <span className="avatar tile tone-danger" aria-hidden="true">
                <KeyRound size={20} />
            </span>
            <div className="row-text">
                <span className="row-title">Contraseña incorrecta</span>
                <span className="row-meta">
                    El Allende rechazó la contraseña de {prettify(patient.name)}. Hasta que la actualices no buscamos
                    sus turnos.
                </span>
            </div>
            <button type="button" className="btn btn-primary password-notice-action" onClick={onUpdate}>
                Actualizar contraseña
            </button>
        </div>
    );
}
