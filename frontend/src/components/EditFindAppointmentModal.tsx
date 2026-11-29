import { Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { showAlert } from "../alert";
import apiService, { AppointmentType, FindAppointment, FindAppointmentChanges } from "../api";
import { prettify } from "../format";
import Modal from "./Modal";
import RadioOption from "./RadioOption";
import Spinner from "./Spinner";
import TimeframePicker from "./TimeframePicker";

interface Props {
    // The search being edited, or null when the modal is closed
    appointment: FindAppointment | null;
    patientId: number;
    onClose: () => void;
    onSaved: () => void;
    onDeleted: () => void;
}

/** Change the appointment type and timeframe of an existing search, or delete it */
export default function EditFindAppointmentModal({ appointment, patientId, onClose, onSaved, onDeleted }: Props) {
    const [appointmentTypes, setAppointmentTypes] = useState<AppointmentType[]>([]);
    const [loadingTypes, setLoadingTypes] = useState(false);
    const [selectedTypeId, setSelectedTypeId] = useState<number | null>(null);
    const [selectedTimeframe, setSelectedTimeframe] = useState<string>("anytime");
    const [saving, setSaving] = useState(false);
    const [deleting, setDeleting] = useState(false);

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

    const deleteSearch = async () => {
        setDeleting(true);
        try {
            const response = await apiService.deleteFindAppointment(appointment.id);
            if (response.success) {
                onDeleted();
            } else if (response.error === "Has a booked appointment") {
                showAlert(
                    "No se puede borrar",
                    "Esta búsqueda tiene un turno reservado. Primero cancelá el turno reservado desde Turnos.",
                );
            } else {
                showAlert("Error", response.error || "No se pudo borrar la búsqueda");
            }
        } catch (error) {
            console.error("Error deleting find appointment:", error);
            showAlert("Error", "Error de red al borrar la búsqueda");
        } finally {
            setDeleting(false);
        }
    };

    const confirmDelete = () => {
        showAlert("Borrar búsqueda", "¿Querés borrar esta búsqueda? También se descartan los turnos que encontró.", [
            { text: "Cancelar", style: "cancel" },
            { text: "Borrar", style: "destructive", onPress: deleteSearch },
        ]);
    };

    return (
        <Modal
            open
            title="Editar búsqueda"
            onClose={onClose}
            footer={
                <>
                    <button type="button" className="btn btn-secondary" onClick={onClose}>
                        Cancelar
                    </button>
                    <button type="button" className="btn btn-primary" onClick={save} disabled={!canSave}>
                        {saving && <Spinner light />}
                        Guardar
                    </button>
                </>
            }
        >
            <p className="modal-subtitle">
                {appointment.name ? prettify(appointment.name) : "Cualquier profesional"} ·{" "}
                {prettify(appointment.especialidad)} · {prettify(appointment.location)}
            </p>

            <h3 className="form-section-title">Tipo de turno</h3>
            {loadingTypes ? (
                <div className="inline-loading">
                    <Spinner /> Cargando tipos de turno...
                </div>
            ) : (
                <div className="radio-list" role="radiogroup" aria-label="Tipo de turno">
                    {appointmentTypes.map((type) => (
                        <RadioOption
                            key={type.Id}
                            label={prettify(type.Nombre)}
                            selected={type.Id === selectedTypeId}
                            onSelect={() => setSelectedTypeId(type.Id)}
                        />
                    ))}
                </div>
            )}
            {typeChanged && (
                <p className="warning-text">Los turnos ya encontrados para el tipo anterior se van a descartar.</p>
            )}

            <h3 className="form-section-title">Plazo</h3>
            <TimeframePicker value={selectedTimeframe} onChange={setSelectedTimeframe} />

            <div className="modal-danger-zone">
                <button type="button" className="btn btn-danger-text" onClick={confirmDelete} disabled={deleting || saving}>
                    {deleting ? <Spinner /> : <Trash2 size={16} />}
                    Borrar búsqueda
                </button>
            </div>
        </Modal>
    );
}
