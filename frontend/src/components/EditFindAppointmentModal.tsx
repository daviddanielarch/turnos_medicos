import { useEffect, useState } from "react";
import { showAlert } from "../alert";
import apiService, { AppointmentType, FindAppointment, FindAppointmentChanges } from "../api";
import { TIMEFRAME_OPTIONS } from "../config";
import Modal from "./Modal";
import RadioOption from "./RadioOption";
import Spinner from "./Spinner";

interface Props {
    // The search being edited, or null when the modal is closed
    appointment: FindAppointment | null;
    patientId: number;
    onClose: () => void;
    onSaved: () => void;
}

/** Change the appointment type and timeframe of an existing search */
export default function EditFindAppointmentModal({ appointment, patientId, onClose, onSaved }: Props) {
    const [appointmentTypes, setAppointmentTypes] = useState<AppointmentType[]>([]);
    const [loadingTypes, setLoadingTypes] = useState(false);
    const [selectedTypeId, setSelectedTypeId] = useState<number | null>(null);
    const [selectedTimeframe, setSelectedTimeframe] = useState<string>("anytime");
    const [saving, setSaving] = useState(false);

    useEffect(() => {
        if (!appointment) {
            return;
        }
        setSelectedTypeId(appointment.id_prestacion);
        setSelectedTimeframe(appointment.desired_timeframe);
        setAppointmentTypes([]);
        setLoadingTypes(true);
        apiService
            .getAppointmentTypes(
                patientId,
                appointment.id_especialidad.toString(),
                appointment.id_servicio.toString(),
                appointment.id_sucursal.toString(),
            )
            .then((response) => {
                if (response.success && response.data) {
                    setAppointmentTypes(response.data.appointment_types);
                } else {
                    console.error("Failed to fetch appointment types:", response.error);
                }
            })
            .catch((error) => console.error("Error fetching appointment types:", error))
            .finally(() => setLoadingTypes(false));
    }, [appointment, patientId]);

    if (!appointment) {
        return null;
    }

    const selectedType = appointmentTypes.find((type) => type.Id === selectedTypeId);
    const typeChanged = selectedTypeId !== appointment.id_prestacion;
    const timeframeChanged = selectedTimeframe !== appointment.desired_timeframe;
    const canSave = (typeChanged || timeframeChanged) && !saving;

    const save = async () => {
        const changes: FindAppointmentChanges = {};
        if (timeframeChanged) {
            changes.desired_timeframe = selectedTimeframe;
        }
        if (typeChanged && selectedType) {
            changes.id_prestacion = selectedType.Id;
            changes.id_tipo_prestacion = selectedType.IdTipoPrestacion;
            changes.nombre_tipo_prestacion = selectedType.Nombre;
        }

        setSaving(true);
        try {
            const response = await apiService.updateFindAppointment(appointment.id, changes);
            if (response.success) {
                onSaved();
            } else {
                showAlert("Error", response.error || "No se pudo guardar el cambio");
            }
        } catch (error) {
            console.error("Error updating find appointment:", error);
            showAlert("Error", "Error de red al guardar el cambio");
        } finally {
            setSaving(false);
        }
    };

    return (
        <Modal
            open
            title="Editar búsqueda"
            onClose={onClose}
            footer={
                <button className="btn btn-primary" onClick={save} disabled={!canSave}>
                    {saving ? <Spinner light /> : "Guardar"}
                </button>
            }
        >
            <p className="modal-subtitle">
                {appointment.name || "Cualquier profesional"} · {appointment.especialidad} · {appointment.location}
            </p>

            <h3 className="form-section-title">Tipo de turno</h3>
            <div role="radiogroup" aria-label="Tipo de turno">
                {loadingTypes ? (
                    <div className="inline-loading">
                        <Spinner /> Cargando tipos de turno...
                    </div>
                ) : (
                    appointmentTypes.map((type) => (
                        <RadioOption
                            key={type.Id}
                            label={type.Nombre}
                            selected={type.Id === selectedTypeId}
                            onSelect={() => setSelectedTypeId(type.Id)}
                        />
                    ))
                )}
            </div>
            {typeChanged && (
                <p className="warning-text">Los turnos ya encontrados para el tipo anterior se van a descartar.</p>
            )}

            <h3 className="form-section-title form-section-gap">Buscar turnos dentro de</h3>
            <div role="radiogroup" aria-label="Buscar turnos dentro de">
                {TIMEFRAME_OPTIONS.map((option) => (
                    <RadioOption
                        key={option.value}
                        label={option.label}
                        selected={option.value === selectedTimeframe}
                        onSelect={() => setSelectedTimeframe(option.value)}
                    />
                ))}
            </div>
        </Modal>
    );
}
