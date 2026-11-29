// What the backend answers when adding or editing a patient fails, as the user reads it
const MESSAGES: Record<string, string> = {
    "Too many credential checks": "Probaste demasiadas veces el DNI y la contraseña. Volvé a intentar en una hora.",
    "Patient limit reached": "Llegaste al máximo de 10 pacientes. Borrá uno para agregar otro.",
    "Patient already exists with this document ID": "Ya hay un paciente con ese DNI.",
};

export function patientErrorMessage(error: string | undefined, fallback: string): string {
    return (error && MESSAGES[error]) || error || fallback;
}
