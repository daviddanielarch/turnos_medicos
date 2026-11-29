import { UserPlus, UserX } from "lucide-react";
import { Link } from "react-router-dom";
import { usePatientContext } from "../patient";
import EmptyState from "./EmptyState";

/**
 * What Turnos and Búsquedas show without a selected patient: a new account is
 * asked to add its first one, an existing one to pick one.
 */
export default function NoPatientState({ purpose }: { purpose: string }) {
    const { patients } = usePatientContext();

    if (patients.length === 0) {
        return (
            <EmptyState
                icon={UserPlus}
                title="Agregá tu primer paciente"
                hint="Con su DNI y su contraseña de Allende buscamos turnos por vos y te avisamos cuando aparezcan."
            >
                <Link to="/patients?agregar" className="btn btn-primary">
                    Agregar paciente
                </Link>
            </EmptyState>
        );
    }

    return (
        <EmptyState icon={UserX} title="Elegí un paciente" hint={`Para ${purpose}, elegí un paciente.`}>
            <Link to="/patients" className="btn btn-soft">
                Ir a Pacientes
            </Link>
        </EmptyState>
    );
}
