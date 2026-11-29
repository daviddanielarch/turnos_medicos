import { Pencil, Plus, Trash2, Users } from "lucide-react";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { showAlert } from "../alert";
import apiService, { Patient } from "../api";
import EditPatientModal from "../components/EditPatientModal";
import EmptyState from "../components/EmptyState";
import Header from "../components/Header";
import Modal from "../components/Modal";
import Spinner from "../components/Spinner";
import { usePatientContext } from "../patient";
import { useRefreshOnFocus } from "../useRefreshOnFocus";
import "./Patients.css";

const ADD_FORM_ID = "add-patient-form";
const EMPTY_FORM = { name: "", id_paciente: "", docid: "", password: "" };

/** The user's patients: pick the one the app works on, add, edit and delete them */
export default function Patients() {
    const [patients, setPatients] = useState<Patient[]>([]);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [showAddModal, setShowAddModal] = useState(false);
    const [deletingPatientId, setDeletingPatientId] = useState<number | null>(null);
    const [editingPatient, setEditingPatient] = useState<Patient | null>(null);
    const [formData, setFormData] = useState(EMPTY_FORM);
    const [submitting, setSubmitting] = useState(false);
    const { selectedPatient, setSelectedPatient } = usePatientContext();

    const loadPatients = useCallback(async () => {
        try {
            const response = await apiService.getPatients();
            if (response.success && response.data?.patients) {
                setPatients(response.data.patients);
            } else {
                console.error("Failed to load patients:", response.error);
                showAlert("Error", "No se pudieron cargar los pacientes");
            }
        } catch (error) {
            console.error("Error loading patients:", error);
            showAlert("Error", "Error al cargar los pacientes");
        }
    }, []);

    useEffect(() => {
        loadPatients().finally(() => setLoading(false));
    }, [loadPatients]);

    const refresh = async () => {
        setRefreshing(true);
        await loadPatients();
        setRefreshing(false);
    };
    useRefreshOnFocus(refresh);

    const closeAddModal = () => {
        setShowAddModal(false);
        setFormData(EMPTY_FORM);
    };

    const handleAddPatient = async (event: FormEvent) => {
        event.preventDefault();
        if (!formData.name || !formData.docid || !formData.password) {
            showAlert("Error", "Por favor completa todos los campos requeridos");
            return;
        }

        setSubmitting(true);
        try {
            const response = await apiService.createPatient(formData);
            if (response.success) {
                showAlert("Éxito", "Paciente agregado correctamente");
                closeAddModal();
                loadPatients();
            } else if (response.error === "Invalid credentials") {
                showAlert("Credenciales invalidas", "Revisa la contraseña y el DNI");
            } else {
                showAlert("Error", response.error || "Error al agregar paciente");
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
                showAlert("Éxito", "Paciente eliminado correctamente");
                // The deleted patient can no longer be the one the app works on
                if (selectedPatient?.id === patient.id) {
                    setSelectedPatient(null);
                }
                loadPatients();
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
        showAlert("Eliminar Paciente", `¿Estás seguro de que quieres eliminar a ${patient.name}?`, [
            { text: "Cancelar", style: "cancel" },
            { text: "Eliminar", style: "destructive", onPress: () => deletePatient(patient) },
        ]);
    };

    const handleSelectPatient = (patient: Patient) => {
        setSelectedPatient(selectedPatient?.id === patient.id ? null : patient);
    };

    return (
        <>
            <Header
                title="Pacientes"
                onRefresh={refresh}
                refreshing={refreshing}
                actions={
                    <button type="button" className="btn btn-primary desktop-only" onClick={() => setShowAddModal(true)}>
                        <Plus size={18} />
                        Agregar paciente
                    </button>
                }
            />
            <div className="page-body patients-body">
                {loading ? (
                    <div className="loading">
                        <Spinner large />
                        Cargando pacientes...
                    </div>
                ) : patients.length === 0 ? (
                    <EmptyState
                        icon={Users}
                        title="No hay pacientes"
                        hint="Agrega tu primer paciente para comenzar"
                    />
                ) : (
                    patients.map((patient) => {
                        const isSelected = selectedPatient?.id === patient.id;
                        const isDeleting = deletingPatientId === patient.id;
                        return (
                            <div key={patient.id} className={`card card-row${isSelected ? " patient-card-selected" : ""}`}>
                                <button
                                    type="button"
                                    className="card-main patient-select"
                                    aria-pressed={isSelected}
                                    onClick={() => handleSelectPatient(patient)}
                                >
                                    <span className="card-title">{patient.name}</span>
                                    <span className="detail">DNI: {patient.docid}</span>
                                    {patient.ntfy_topic !== "" && (
                                        <span className="detail">ntfy: {patient.ntfy_topic}</span>
                                    )}
                                    <span className="patient-date">
                                        Actualizado:{" "}
                                        {patient.updated_at
                                            ? new Date(patient.updated_at).toLocaleDateString("es-AR")
                                            : "N/A"}
                                    </span>
                                </button>
                                <button
                                    type="button"
                                    className="icon-btn patient-action patient-edit"
                                    onClick={() => setEditingPatient(patient)}
                                    aria-label="Editar paciente"
                                >
                                    <Pencil size={20} />
                                </button>
                                <button
                                    type="button"
                                    className="icon-btn patient-action icon-btn-danger"
                                    onClick={() => handleDeletePatient(patient)}
                                    disabled={isDeleting}
                                    aria-label="Eliminar paciente"
                                >
                                    {isDeleting ? <Spinner light /> : <Trash2 size={20} />}
                                </button>
                            </div>
                        );
                    })
                )}
            </div>

            <button type="button" className="patients-fab mobile-only" onClick={() => setShowAddModal(true)} aria-label="Agregar paciente">
                <Plus size={24} />
            </button>

            <Modal
                open={showAddModal}
                title="Agregar Paciente"
                onClose={closeAddModal}
                footer={
                    <>
                        <button type="button" className="btn" onClick={closeAddModal}>
                            Cancelar
                        </button>
                        <button type="submit" form={ADD_FORM_ID} className="btn btn-primary" disabled={submitting}>
                            {submitting ? <Spinner light /> : "Guardar"}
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
                    loadPatients();
                }}
            />
        </>
    );
}
