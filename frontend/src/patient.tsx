import { createContext, ReactNode, useContext, useState } from "react";
import { Patient } from "./api";

const STORAGE_KEY = "selected_patient";

interface PatientContextType {
    selectedPatient: Patient | null;
    setSelectedPatient: (patient: Patient | null) => void;
}

const PatientContext = createContext<PatientContextType | undefined>(undefined);

function loadSelectedPatient(): Patient | null {
    try {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (!stored) return null;
        const patient = JSON.parse(stored) as Patient;
        return patient?.id && patient.name && patient.docid ? patient : null;
    } catch {
        return null;
    }
}

export function clearStoredPatient() {
    try {
        localStorage.removeItem(STORAGE_KEY);
    } catch {
        // Storage may be unavailable (private mode); nothing to clear then
    }
}

/** The patient the app works on, remembered across visits */
export function PatientProvider({ children }: { children: ReactNode }) {
    const [selectedPatient, setSelectedPatientState] = useState<Patient | null>(loadSelectedPatient);

    const setSelectedPatient = (patient: Patient | null) => {
        setSelectedPatientState(patient);
        try {
            if (patient) {
                localStorage.setItem(STORAGE_KEY, JSON.stringify(patient));
            } else {
                localStorage.removeItem(STORAGE_KEY);
            }
        } catch {
            // Keep working with the in-memory selection
        }
    };

    return (
        <PatientContext.Provider value={{ selectedPatient, setSelectedPatient }}>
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
