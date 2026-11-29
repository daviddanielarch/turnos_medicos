import { CalendarX, Check, MapPin, Pencil, Star, Timer, UserX } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import apiService, { FindAppointment } from "../api";
import EditFindAppointmentModal from "../components/EditFindAppointmentModal";
import EmptyState from "../components/EmptyState";
import Header from "../components/Header";
import Spinner from "../components/Spinner";
import { timeframeLabel } from "../config";
import { usePatientContext } from "../patient";
import { useRefreshOnFocus } from "../useRefreshOnFocus";

const TITLE = "Turnos activados";

/** The patient's appointment searches, each one switchable on and off */
export default function ActiveSearches() {
    const [items, setItems] = useState<FindAppointment[]>([]);
    const [editing, setEditing] = useState<FindAppointment | null>(null);
    const [loading, setLoading] = useState(false);
    const [refreshing, setRefreshing] = useState(false);
    const [updatingItems, setUpdatingItems] = useState<Set<number>>(new Set());
    const { selectedPatient } = usePatientContext();

    const fetchAppointments = useCallback(async () => {
        if (!selectedPatient) return;
        try {
            const response = await apiService.getFindAppointments(selectedPatient.id);
            if (response.success && response.data) {
                setItems(response.data.appointments);
            } else {
                console.error("Failed to fetch appointments:", response.error);
            }
        } catch (error) {
            console.error("Error fetching appointments:", error);
        }
    }, [selectedPatient]);

    useEffect(() => {
        setLoading(true);
        fetchAppointments().finally(() => setLoading(false));
    }, [fetchAppointments]);

    const refresh = async () => {
        setRefreshing(true);
        await fetchAppointments();
        setRefreshing(false);
    };
    useRefreshOnFocus(refresh);

    const toggleItem = async (item: FindAppointment) => {
        const newEnabled = !item.enabled;
        const setEnabled = (enabled: boolean) =>
            setItems((current) => current.map((other) => (other.id === item.id ? { ...other, enabled } : other)));

        // Show the change right away and undo it if the backend refuses it
        setEnabled(newEnabled);
        setUpdatingItems((prev) => new Set(prev).add(item.id));

        let success = false;
        try {
            const response = await apiService.updateFindAppointmentStatus(item.id, newEnabled);
            success = response.success;
            if (!success) console.error("Failed to update appointment status:", response.error);
        } catch (error) {
            console.error("Error updating appointment status:", error);
        }

        setUpdatingItems((prev) => {
            const next = new Set(prev);
            next.delete(item.id);
            return next;
        });
        if (!success) setEnabled(!newEnabled);
    };

    if (!selectedPatient) {
        return (
            <>
                <Header title={TITLE} />
                <div className="page-body">
                    <EmptyState
                        icon={UserX}
                        title="No hay paciente seleccionado"
                        hint='Ve a la pestaña "Pacientes" para seleccionar un paciente'
                    />
                </div>
            </>
        );
    }

    return (
        <>
            <Header title={TITLE} onRefresh={refresh} refreshing={refreshing} />
            <div className="page-body">
                {loading ? (
                    <div className="loading">
                        <Spinner large />
                        Cargando turnos...
                    </div>
                ) : items.length === 0 ? (
                    <EmptyState
                        icon={CalendarX}
                        title="No hay turnos configurados"
                        hint='Ve a la pestaña "Buscar" para agregar turnos'
                    />
                ) : (
                    items.map((item) => {
                        const isUpdating = updatingItems.has(item.id);
                        return (
                            <div
                                key={item.id}
                                className={`card card-accent card-row${item.enabled ? " card-accent-on" : ""}${isUpdating ? " card-busy" : ""}`}
                            >
                                <div className="card-main">
                                    <div className="card-title">{item.name || "Cualquier profesional"}</div>
                                    <div className="detail">
                                        <Star size={14} />
                                        {item.especialidad} ({item.tipo_de_turno})
                                    </div>
                                    <div className="detail">
                                        <MapPin size={14} />
                                        {item.location}
                                    </div>
                                    <div className="detail">
                                        <Timer size={14} />
                                        {timeframeLabel(item.desired_timeframe)}
                                    </div>
                                </div>
                                <button className="icon-btn" onClick={() => setEditing(item)} aria-label="Editar búsqueda">
                                    <Pencil size={20} />
                                </button>
                                {isUpdating ? (
                                    <Spinner />
                                ) : (
                                    <button
                                        className={`check-toggle${item.enabled ? " check-toggle-on" : ""}`}
                                        role="switch"
                                        aria-checked={item.enabled}
                                        aria-label={item.enabled ? "Desactivar búsqueda" : "Activar búsqueda"}
                                        onClick={() => toggleItem(item)}
                                    >
                                        {item.enabled && <Check size={16} strokeWidth={3} />}
                                    </button>
                                )}
                            </div>
                        );
                    })
                )}
            </div>
            <EditFindAppointmentModal
                appointment={editing}
                patientId={selectedPatient.id}
                onClose={() => setEditing(null)}
                onSaved={() => {
                    setEditing(null);
                    fetchAppointments();
                }}
            />
        </>
    );
}
