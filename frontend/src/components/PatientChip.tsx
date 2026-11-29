import { ChevronDown } from "lucide-react";
import { Link } from "react-router-dom";
import { prettify } from "../format";
import { usePatientContext } from "../patient";
import Avatar from "./Avatar";

/** The selected patient in the page header on phones; desktop shows it in the sidebar */
export default function PatientChip() {
    const { selectedPatient } = usePatientContext();
    if (!selectedPatient) return null;

    const name = prettify(selectedPatient.name);
    return (
        <Link to="/patients" className="patient-chip mobile-only" aria-label={`Cambiar paciente: ${name}`}>
            <Avatar name={name} size="small" />
            {name.split(" ")[0]}
            <ChevronDown size={16} color="var(--text-muted)" />
        </Link>
    );
}
