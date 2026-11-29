import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { showAlert } from "./alert";
import apiService, { Patient } from "./api";

// "loading" only until the first answer; reloads keep the current list on screen
export type PatientsStatus = "loading" | "ready" | "failed";

interface PatientContextType {
    status: PatientsStatus;
    patients: Patient[];
    selectedPatient: Patient | null;
    // Shown at once, saved in the backend, undone if the backend refuses it
    selectPatient: (patient: Patient | null) => Promise<void>;
    reloadPatients: () => Promise<void>;
}

const PatientContext = createContext<PatientContextType | undefined>(undefined);

/**
 * The user's patients and the one the app works on. The selection is kept in
 * the backend, so it is back after a login on any device.
 */
export function PatientProvider({ children }: { children: ReactNode }) {
    const [status, setStatus] = useState<PatientsStatus>("loading");
    const [patients, setPatients] = useState<Patient[]>([]);
    const [selectedId, setSelectedId] = useState<number | null>(null);

    const reloadPatients = useCallback(async () => {
        const response = await apiService.getPatients();
        if (response.success && response.data) {
            setPatients(response.data.patients);
            setSelectedId(response.data.selected_patient_id);
            setStatus("ready");
        } else {
            console.error("Failed to load patients:", response.error);
            setStatus((current) => (current === "ready" ? current : "failed"));
        }
    }, []);

    useEffect(() => {
        reloadPatients();
    }, [reloadPatients]);

    const selectPatient = async (patient: Patient | null) => {
        const previous = selectedId;
        const next = patient?.id ?? null;
        setSelectedId(next);

        const response = await apiService.selectPatient(next);
        if (!response.success) {
            console.error("Failed to save the selected patient:", response.error);
            setSelectedId(previous);
            showAlert("No se pudo elegir el paciente", "Hubo un problema con la conexión. Intentá de nuevo.");
        }
    };

    const selectedPatient = patients.find((patient) => patient.id === selectedId) ?? null;

    return (
        <PatientContext.Provider value={{ status, patients, selectedPatient, selectPatient, reloadPatients }}>
            {children}
        </PatientContext.Provider>
    );
}

export function usePatientContext(): PatientContextType {
    const context = useContext(PatientContext);
    if (context === undefined) {
        throw new Error("usePatientContext must be used within a PatientProvider");
    }
    return context;
}
