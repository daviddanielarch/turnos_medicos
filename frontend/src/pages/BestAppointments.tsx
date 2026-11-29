import { CalendarX, CircleCheck, CircleX, Clock, MapPin, Star, UserX } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { showAlert } from "../alert";
import apiService, { ApiResponse } from "../api";
import EmptyState from "../components/EmptyState";
import Header from "../components/Header";
import PushNotificationsCard from "../components/PushNotificationsCard";
import Spinner from "../components/Spinner";
import { usePatientContext } from "../patient";
import { useRefreshOnFocus } from "../useRefreshOnFocus";
import "./BestAppointments.css";

const TITLE = "Mejores turnos";
const CONNECTION_ERROR = "Hubo un problema con la conexión. Intenta nuevamente.";

/** The earliest slot found for one of the patient's searches */
interface BestAppointment {
    id: number;
    doctor_name: string;
    especialidad: string;
    location: string;
    tipo_de_turno: string;
    best_datetime: string;
    confirmed: boolean;
    confirmed_at: string | null;
}

interface BestAppointmentsResponse {
    best_appointments: BestAppointment[];
}

type Action = "confirm" | "cancel" | "notInterested";

const REQUESTS: Record<Action, (appointmentId: number) => Promise<ApiResponse<unknown>>> = {
    confirm: (id) => apiService.confirmAppointment(id),
    cancel: (id) => apiService.cancelAppointment(id),
    notInterested: (id) => apiService.markAppointmentNotInterested(id),
};

const formatDate = (dateString: string) =>
    new Date(dateString).toLocaleDateString("es-AR", {
        weekday: "long",
        year: "numeric",
        month: "long",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
    });

/** The best appointments found for the patient, to book, cancel or dismiss */
export default function BestAppointments() {
    const [appointments, setAppointments] = useState<BestAppointment[]>([]);
    const [loading, setLoading] = useState(false);
    const [refreshing, setRefreshing] = useState(false);
    // The action running on each appointment, so its button shows a spinner
    const [busy, setBusy] = useState<Record<number, Action>>({});
    const { selectedPatient } = usePatientContext();

    const fetchAppointments = useCallback(async () => {
        if (!selectedPatient) return;
        try {
            const response = await apiService.getBestAppointments(selectedPatient.id);
            if (response.success && response.data) {
                setAppointments((response.data as BestAppointmentsResponse).best_appointments);
            } else {
                console.error("Failed to fetch best appointments:", response.error);
                showAlert("Error", CONNECTION_ERROR);
            }
        } catch (error) {
            console.error("Error fetching best appointments:", error);
            showAlert("Error", CONNECTION_ERROR);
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

    const applySuccess = (action: Action, id: number) => {
        if (action === "confirm") {
            setAppointments((current) =>
                current.map((appointment) =>
                    appointment.id === id
                        ? { ...appointment, confirmed: true, confirmed_at: new Date().toISOString() }
                        : appointment,
                ),
            );
        } else {
            setAppointments((current) => current.filter((appointment) => appointment.id !== id));
        }
    };

    const perform = async (action: Action, id: number) => {
        setBusy((current) => ({ ...current, [id]: action }));

        let success = false;
        try {
            const response = await REQUESTS[action](id);
            success = response.success;
            if (!success) console.error(`Failed to ${action} appointment:`, response.error);
        } catch (error) {
            console.error(`Error on ${action} appointment:`, error);
        }

        setBusy(({ [id]: _done, ...rest }) => rest);
        if (success) {
            applySuccess(action, id);
        } else if (action !== "notInterested") {
            // Dismissing fails silently, as it did in the native app
            showAlert("Error", CONNECTION_ERROR);
        }
    };

    if (!selectedPatient) {
        return (
            <>
                <Header title={TITLE} />
                <div className="page-body">
                    <EmptyState
                        icon={UserX}
                        title="Selecciona un paciente"
                        hint="Necesitas seleccionar un paciente para ver sus mejores turnos"
                    />
                </div>
            </>
        );
    }

    return (
        <>
            <Header title={TITLE} onRefresh={refresh} refreshing={refreshing} />
            <div className="page-body">
                <PushNotificationsCard />
                {loading ? (
                    <div className="loading">
                        <Spinner large />
                        Cargando mejores turnos...
                    </div>
                ) : appointments.length === 0 ? (
                    <EmptyState
                        icon={CalendarX}
                        title="No se encontraron mejores turnos"
                        hint="Los mejores turnos encontrados aparecerán aquí cuando estén disponibles"
                    />
                ) : (
                    appointments.map((appointment) => {
                        const running = busy[appointment.id];
                        const isBusy = running !== undefined;
                        return (
                            <div key={appointment.id} className="card best-card">
                                <div className="best-card-header">
                                    <div className="card-main">
                                        <div className="card-title">{appointment.doctor_name}</div>
                                        <div className="detail">
                                            <Star size={14} />
                                            {appointment.especialidad}
                                        </div>
                                        <div className="detail">
                                            <MapPin size={14} />
                                            {appointment.location}
                                        </div>
                                    </div>
                                    <span className="badge">{appointment.tipo_de_turno}</span>
                                </div>

                                <div className="best-datetime">
                                    <Clock size={20} />
                                    {formatDate(appointment.best_datetime)}
                                </div>

                                <div className="btn-row">
                                    {appointment.confirmed ? (
                                        <>
                                            <span className="badge badge-success best-status">
                                                <CircleCheck size={16} />
                                                Confirmado
                                            </span>
                                            <button
                                                className="btn btn-outline-danger"
                                                onClick={() => perform("cancel", appointment.id)}
                                                disabled={isBusy}
                                            >
                                                {running === "cancel" ? <Spinner /> : <CircleX size={16} />}
                                                Cancelar
                                            </button>
                                        </>
                                    ) : (
                                        <>
                                            <button
                                                className="btn btn-primary"
                                                onClick={() => perform("confirm", appointment.id)}
                                                disabled={isBusy}
                                            >
                                                {running === "confirm" ? <Spinner light /> : <CircleCheck size={16} />}
                                                Confirmar
                                            </button>
                                            <button
                                                className="btn btn-outline-danger"
                                                onClick={() => perform("notInterested", appointment.id)}
                                                disabled={isBusy}
                                            >
                                                {running === "notInterested" ? <Spinner /> : <CircleX size={16} />}
                                                No me interesa
                                            </button>
                                        </>
                                    )}
                                </div>
                            </div>
                        );
                    })
                )}
            </div>
        </>
    );
}
