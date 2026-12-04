import { BellOff, Pencil, Plus, Trash2, Users } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useMatch, useNavigate } from "react-router-dom";
import apiService, { FindAppointment } from "../api";
import Avatar from "../components/Avatar";
import EditFindAppointmentModal from "../components/EditFindAppointmentModal";
import EmptyState from "../components/EmptyState";
import Menu from "../components/Menu";
import NoPatientState from "../components/NoPatientState";
import PageHeader from "../components/PageHeader";
import PatientChip from "../components/PatientChip";
import RefreshButton from "../components/RefreshButton";
import Spinner from "../components/Spinner";
import Switch from "../components/Switch";
import { timeframeDescription } from "../config";
import { prettify } from "../format";
import { withId, withoutId } from "../idSet";
import { usePatientContext } from "../patient";
import { useDeleteSearch } from "../useDeleteSearch";
import { useRefreshOnFocus } from "../useRefreshOnFocus";
import NewSearch from "./NewSearch";
import "./Searches.css";

const TITLE = "Búsquedas";

function countSummary(items: FindAppointment[]): string {
    const active = items.filter((item) => item.enabled).length;
    const paused = items.length - active;
    const parts = [active === 1 ? "1 activa" : `${active} activas`];
    if (paused > 0) parts.push(`${paused} en pausa`);
    return parts.join(" · ");
}

/** The patient's appointment searches, each one switchable on and off and deletable; /searches/new adds one */
export default function Searches() {
    const [items, setItems] = useState<FindAppointment[]>([]);
    const [editing, setEditing] = useState<FindAppointment | null>(null);
    const [loading, setLoading] = useState(false);
    const [refreshing, setRefreshing] = useState(false);
    const [updatingItems, setUpdatingItems] = useState<Set<number>>(new Set());
    const { selectedPatient } = usePatientContext();
    const creating = useMatch("/searches/new") !== null;
    const navigate = useNavigate();
    const { confirmDelete, isDeleting } = useDeleteSearch((id) => {
        setItems((current) => current.filter((item) => item.id !== id));
        setEditing((current) => (current?.id === id ? null : current));
    });

    const fetchSearches = useCallback(async () => {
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
        fetchSearches().finally(() => setLoading(false));
    }, [fetchSearches]);

    const refresh = async () => {
        setRefreshing(true);
        await fetchSearches();
        setRefreshing(false);
    };
    useRefreshOnFocus(refresh);

    const toggleItem = async (item: FindAppointment) => {
        const newEnabled = !item.enabled;
        const setEnabled = (enabled: boolean) =>
            setItems((current) => current.map((other) => (other.id === item.id ? { ...other, enabled } : other)));

        // Show the change right away and undo it if the backend refuses it
        setEnabled(newEnabled);
        setUpdatingItems((prev) => withId(prev, item.id));

        let success = false;
        try {
            const response = await apiService.updateFindAppointmentStatus(item.id, newEnabled);
            success = response.success;
            if (!success) console.error("Failed to update appointment status:", response.error);
        } catch (error) {
            console.error("Error updating appointment status:", error);
        }

        setUpdatingItems((prev) => withoutId(prev, item.id));
        if (!success) setEnabled(!newEnabled);
    };

    if (!selectedPatient) {
        return (
            <div className="page">
                <PageHeader title={TITLE} />
                <NoPatientState purpose="ver sus búsquedas" />
            </div>
        );
    }

    const closePanel = () => navigate("/searches");

    return (
        <div className="page">
            <PageHeader title={TITLE} subtitle={loading || items.length === 0 ? undefined : countSummary(items)}>
                <RefreshButton onRefresh={refresh} refreshing={refreshing} />
                <Link to="/searches/new" className="btn btn-primary desktop-only">
                    <Plus size={16} strokeWidth={2.5} />
                    Nueva búsqueda
                </Link>
                <PatientChip />
            </PageHeader>

            <Link to="/searches/new" className="btn btn-primary btn-block mobile-only">
                <Plus size={18} strokeWidth={2.5} />
                Nueva búsqueda
            </Link>

            <div className={`searches-body${creating ? " searches-body-with-panel" : ""}`}>
                <div className="searches-list">
                    {loading ? (
                        <div className="loading">
                            <Spinner large />
                            Cargando búsquedas...
                        </div>
                    ) : items.length === 0 ? (
                        <EmptyState
                            icon={BellOff}
                            title="Todavía no hay búsquedas"
                            hint="Creá una búsqueda y te avisamos cuando aparezca un turno."
                        />
                    ) : (
                        <>
                            <ul className="list">
                                {items.map((item) => (
                                    <SearchRow
                                        key={item.id}
                                        item={item}
                                        updating={updatingItems.has(item.id)}
                                        deleting={isDeleting(item.id)}
                                        onEdit={() => setEditing(item)}
                                        onToggle={() => toggleItem(item)}
                                        onDelete={() => confirmDelete(item)}
                                    />
                                ))}
                            </ul>
                            <p className="hint searches-hint">Tocá una búsqueda para cambiar el tipo de turno o el plazo.</p>
                        </>
                    )}
                </div>

                {creating && (
                    <NewSearch
                        patientId={selectedPatient.id}
                        onClose={closePanel}
                        onCreated={() => {
                            closePanel();
                            fetchSearches();
                        }}
                    />
                )}
            </div>

            <EditFindAppointmentModal
                appointment={editing}
                patientId={selectedPatient.id}
                onClose={() => setEditing(null)}
                onSaved={() => {
                    setEditing(null);
                    fetchSearches();
                }}
                onDelete={() => editing && confirmDelete(editing)}
                deleting={editing !== null && isDeleting(editing.id)}
            />
        </div>
    );
}

interface RowProps {
    item: FindAppointment;
    updating: boolean;
    deleting: boolean;
    onEdit: () => void;
    onToggle: () => void;
    onDelete: () => void;
}

function SearchRow({ item, updating, deleting, onEdit, onToggle, onDelete }: RowProps) {
    const title = item.name ? prettify(item.name) : "Cualquier profesional";
    const tone = item.enabled ? "primary" : "neutral";

    return (
        <li className="list-row search-row">
            <button type="button" className="row-button" onClick={onEdit} aria-label={`Editar búsqueda: ${title}`}>
                {item.name ? (
                    <Avatar name={title} tone={tone} square />
                ) : (
                    <span className={`avatar tile tone-${tone}`} aria-hidden="true">
                        <Users size={20} />
                    </span>
                )}
                <span className="row-text">
                    <span className="row-title">{title}</span>
                    <span className="row-meta">
                        {prettify(item.especialidad)} · {prettify(item.tipo_de_turno)}
                    </span>
                    <span className="row-meta">
                        {prettify(item.location)} · {timeframeDescription(item.desired_timeframe)}
                    </span>
                    <span className={`status ${item.enabled ? "status-on" : "status-off"}`}>
                        <span className="status-dot" />
                        {item.enabled ? "Buscando" : "En pausa"}
                    </span>
                </span>
            </button>
            {updating ? (
                <span className="switch">
                    <Spinner />
                </span>
            ) : (
                <Switch
                    checked={item.enabled}
                    label={item.enabled ? `Pausar búsqueda: ${title}` : `Reanudar búsqueda: ${title}`}
                    onChange={onToggle}
                />
            )}
            {deleting ? (
                <span className="icon-btn">
                    <Spinner />
                </span>
            ) : (
                <Menu
                    label={`Más acciones para ${title}`}
                    items={[
                        { label: "Editar", icon: Pencil, onSelect: onEdit },
                        { label: "Borrar búsqueda", icon: Trash2, onSelect: onDelete, danger: true },
                    ]}
                />
            )}
        </li>
    );
}
