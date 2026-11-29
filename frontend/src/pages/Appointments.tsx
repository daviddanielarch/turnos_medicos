import { Bell, CalendarX, Check, MapPin, UserX } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { showAlert } from "../alert";
import apiService, { ApiResponse } from "../api";
import EmptyState from "../components/EmptyState";
import PageHeader from "../components/PageHeader";
import PatientChip from "../components/PatientChip";
import PushNotificationsCard from "../components/PushNotificationsCard";
import RefreshButton from "../components/RefreshButton";
import Spinner from "../components/Spinner";
import { appointmentDate, prettify } from "../format";
import { usePatientContext } from "../patient";
import { useRefreshOnFocus } from "../useRefreshOnFocus";
import "./Appointments.css";

const TITLE = "Turnos";
const CONNECTION_ERROR = "Hubo un problema con la conexión. Intentá de nuevo.";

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

const availableCount = (count: number) => (count === 1 ? "1 turno disponible" : `${count} turnos disponibles`);

/** The appointments found for the patient's searches, to book, cancel or dismiss */
export default function Appointments() {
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
            <div className="page">
                <PageHeader title={TITLE} />
                <EmptyState icon={UserX} title="Elegí un paciente" hint="Para ver sus turnos, elegí un paciente.">
                    <Link to="/patients" className="btn btn-soft">
                        Ir a Pacientes
                    </Link>
                </EmptyState>
            </div>
        );
    }

    const available = appointments.filter((appointment) => !appointment.confirmed);
    const booked = appointments.filter((appointment) => appointment.confirmed);

    const renderCard = (appointment: BestAppointment) => (
        <AppointmentCard
            key={appointment.id}
            appointment={appointment}
            running={busy[appointment.id]}
            onAction={(action) => perform(action, appointment.id)}
        />
    );

    return (
        <div className="page">
            <PageHeader title={TITLE} subtitle={loading ? undefined : availableCount(available.length)}>
                <RefreshButton onRefresh={refresh} refreshing={refreshing} />
                <PatientChip />
            </PageHeader>

            <PushNotificationsCard />

            {loading ? (
                <div className="loading">
                    <Spinner large />
                    Cargando turnos...
                </div>
            ) : appointments.length === 0 ? (
                <EmptyState
                    icon={CalendarX}
                    title="Todavía no hay turnos"
                    hint="Cuando una búsqueda encuentre un turno, va a aparecer acá."
                >
                    <Link to="/searches" className="btn btn-soft">
                        <Bell size={16} />
                        Ver búsquedas
                    </Link>
                </EmptyState>
            ) : (
                <>
                    {available.length > 0 && (
                        <section className="appointment-group" aria-labelledby="available-title">
                            <h2 className="section-label" id="available-title">
                                Disponibles
                            </h2>
                            {available.map(renderCard)}
                        </section>
                    )}
                    {booked.length > 0 && (
                        <section className="appointment-group" aria-labelledby="booked-title">
                            <h2 className="section-label" id="booked-title">
                                Reservados
                            </h2>
                            {booked.map(renderCard)}
                        </section>
                    )}
                </>
            )}
        </div>
    );
}

interface CardProps {
    appointment: BestAppointment;
    running: Action | undefined;
    onAction: (action: Action) => void;
}

/** One appointment: a card on phones, a row on desktop */
function AppointmentCard({ appointment, running, onAction }: CardProps) {
    const date = appointmentDate(appointment.best_datetime);
    const isBusy = running !== undefined;
    const tone = appointment.confirmed ? "tone-success" : "tone-primary";

    return (
        <article className="card appointment">
            <div className={`date-badge ${tone}`} aria-hidden="true">
                <span className="date-badge-month">{date.month}</span>
                <span className="date-badge-day">{date.day}</span>
                <span className="date-badge-weekday">{date.weekday}</span>
            </div>

            <div className="appointment-when">
                <span className="appointment-time">{date.time} hs</span>
                <span className="appointment-relative">{date.relative}</span>
            </div>

            <div className="appointment-who">
                <span className="row-title">{prettify(appointment.doctor_name)}</span>
                <span className="appointment-meta">
                    {prettify(appointment.especialidad)} · {prettify(appointment.tipo_de_turno)}
                </span>
                <span className="appointment-location">
                    <MapPin size={14} />
                    {prettify(appointment.location)}
                </span>
            </div>

            <div className="appointment-actions">
                {appointment.confirmed ? (
                    <>
                        <span className="chip tone-success">
                            <Check size={13} strokeWidth={3} />
                            Reservado
                        </span>
                        <button
                            type="button"
                            className="btn btn-danger-text"
                            onClick={() => onAction("cancel")}
                            disabled={isBusy}
                        >
                            {running === "cancel" && <Spinner />}
                            Cancelar reserva
                        </button>
                    </>
                ) : (
                    <>
                        <button
                            type="button"
                            className="btn btn-secondary"
                            onClick={() => onAction("notInterested")}
                            disabled={isBusy}
                        >
                            {running === "notInterested" && <Spinner />}
                            Descartar
                        </button>
                        <button
                            type="button"
                            className="btn btn-primary appointment-book"
                            onClick={() => onAction("confirm")}
                            disabled={isBusy}
                        >
                            {running === "confirm" && <Spinner light />}
                            Reservar
                        </button>
                    </>
                )}
            </div>
        </article>
    );
}
