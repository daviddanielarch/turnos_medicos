import { Bell, ChevronRight, CircleX, Search as SearchIcon, SearchX, Users, X } from "lucide-react";
import { ChangeEvent, useEffect, useRef, useState } from "react";
import { showAlert } from "../alert";
import apiService, { AppointmentType, Doctor, Specialty } from "../api";
import Avatar from "../components/Avatar";
import RadioOption from "../components/RadioOption";
import Spinner from "../components/Spinner";
import TimeframePicker from "../components/TimeframePicker";
import { DEFAULT_TIMEFRAME, timeframeDescription } from "../config";
import { prettify } from "../format";

// What the patient picks from the search: one doctor, or a whole specialty to
// be told about appointments with any of its doctors
type SearchSelection = Doctor | Specialty;

const isDoctor = (selection: SearchSelection): selection is Doctor => "IdRecurso" in selection;

// Case and accent insensitive, so "traumatologia" finds "TRAUMATOLOGÍA"
const normalize = (text: string) => text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

const specialtiesMatching = (specialties: Specialty[], searchTerm: string) =>
    specialties.filter((specialty) => normalize(specialty.Especialidad).includes(normalize(searchTerm)));

// The backend is only asked once the patient has typed this much, and has paused this long
const MIN_SEARCH_LENGTH = 4;
const SEARCH_DEBOUNCE_MS = 300;

const selectionName = (selection: SearchSelection) =>
    isDoctor(selection) ? prettify(selection.Nombre) : "Cualquier profesional";

/** The sentence that tells the patient what they will be told about */
function searchSummary(selection: SearchSelection, service: AppointmentType, timeframe: string): string {
    const who = isDoctor(selection)
        ? `con ${prettify(selection.Nombre)}`
        : `con cualquier profesional de ${prettify(selection.Especialidad)}`;
    return `Te avisamos apenas aparezca un turno de ${service.Nombre.toLowerCase()} ${who} ${timeframeDescription(timeframe)}.`;
}

interface Props {
    patientId: number;
    onClose: () => void;
    onCreated: () => void;
}

/** Find a doctor or a specialty and start searching appointments with it */
export default function NewSearch({ patientId, onClose, onCreated }: Props) {
    const [searchText, setSearchText] = useState("");
    const [selected, setSelected] = useState<SearchSelection | null>(null);
    const [selectedService, setSelectedService] = useState<AppointmentType | null>(null);
    const [timeframe, setTimeframe] = useState(DEFAULT_TIMEFRAME);
    const [showResults, setShowResults] = useState(false);
    const [doctors, setDoctors] = useState<Doctor[]>([]);
    const [specialties, setSpecialties] = useState<Specialty[]>([]);
    const [serviceOptions, setServiceOptions] = useState<AppointmentType[]>([]);
    const [loading, setLoading] = useState(false);
    const [loadingServices, setLoadingServices] = useState(false);
    const [saving, setSaving] = useState(false);
    const debounceTimeoutRef = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
    // Only the latest search may show its results; older answers arriving late are dropped
    const latestSearchRef = useRef(0);

    const cancelPendingSearch = () => {
        clearTimeout(debounceTimeoutRef.current);
        latestSearchRef.current += 1;
        setLoading(false);
    };

    useEffect(
        () => () => {
            clearTimeout(debounceTimeoutRef.current);
            latestSearchRef.current += 1;
        },
        [],
    );

    const fetchAppointmentTypes = async (selection: SearchSelection) => {
        setLoadingServices(true);
        try {
            const response = await apiService.getAppointmentTypes(
                patientId,
                selection.IdEspecialidad.toString(),
                selection.IdServicio.toString(),
                selection.IdSucursal.toString(),
            );
            if (response.success && response.data) {
                setServiceOptions(response.data.appointment_types);
            } else {
                console.error("Failed to fetch appointment types:", response.error);
            }
        } catch (error) {
            console.error("Error fetching appointment types:", error);
        } finally {
            setLoadingServices(false);
        }
    };

    const clearResults = () => {
        setDoctors([]);
        setSpecialties([]);
        setShowResults(false);
    };

    const performSearch = async (searchTerm: string) => {
        const searchId = ++latestSearchRef.current;
        const isLatest = () => searchId === latestSearchRef.current;

        setLoading(true);
        try {
            const response = await apiService.getDoctors(patientId, searchTerm);
            if (!isLatest()) return;

            if (response.success && response.data) {
                const doctorsData = response.data.doctors;
                setSpecialties(specialtiesMatching(doctorsData?.Especialidades ?? [], searchTerm));
                setDoctors(doctorsData?.Profesionales ?? []);
                setShowResults(true);
            } else {
                console.error("Failed to search doctors:", response.error);
                clearResults();
            }
        } catch (error) {
            if (!isLatest()) return;
            console.error("Error searching doctors:", error);
            clearResults();
        } finally {
            if (isLatest()) setLoading(false);
        }
    };

    const handleSearch = (event: ChangeEvent<HTMLInputElement>) => {
        const text = event.target.value;
        setSearchText(text);
        cancelPendingSearch();

        if (text.trim().length < MIN_SEARCH_LENGTH) {
            clearResults();
            return;
        }

        debounceTimeoutRef.current = setTimeout(() => performSearch(text.trim()), SEARCH_DEBOUNCE_MS);
    };

    const select = (selection: SearchSelection) => {
        cancelPendingSearch();
        setSelected(selection);
        clearResults();
        setSelectedService(null);
        fetchAppointmentTypes(selection);
    };

    const clearSelection = () => {
        cancelPendingSearch();
        setSearchText("");
        setSelected(null);
        setSelectedService(null);
        setServiceOptions([]);
    };

    const handleAdd = async () => {
        if (!selected || !selectedService) return;

        setSaving(true);
        try {
            const response = await apiService.createFindAppointment({
                id_servicio: selected.IdServicio,
                id_sucursal: selected.IdSucursal,
                id_especialidad: selected.IdEspecialidad,
                id_prestacion: selectedService.Id,
                id_tipo_prestacion: selectedService.IdTipoPrestacion,
                nombre_tipo_prestacion: selectedService.Nombre,
                patient_id: patientId,
                servicio: selected.Servicio,
                sucursal: selected.Sucursal,
                especialidad: selected.Especialidad,
                desired_timeframe: timeframe,
                ...(isDoctor(selected) && {
                    id_recurso: selected.IdRecurso,
                    id_tipo_recurso: selected.IdTipoRecurso,
                    doctor_name: selected.Nombre,
                }),
            });

            if (response.success) {
                onCreated();
            } else {
                console.error("Failed to create appointment:", response.error);
                showAlert("No se pudo crear la búsqueda", response.error || "Error desconocido");
            }
        } catch (error) {
            console.error("Error creating appointment:", error);
            showAlert("No se pudo crear la búsqueda", "Error de red. Intentá de nuevo.");
        } finally {
            setSaving(false);
        }
    };

    const hasResults = specialties.length > 0 || doctors.length > 0;
    const searchedEnough = searchText.trim().length >= MIN_SEARCH_LENGTH;

    return (
        <section className="new-search" aria-labelledby="new-search-title">
            <div className="new-search-header">
                <h2 className="modal-title" id="new-search-title">
                    Nueva búsqueda
                </h2>
                <button type="button" className="icon-btn" onClick={onClose} aria-label="Cerrar">
                    <X size={20} />
                </button>
            </div>

            <div className="new-search-body">
                <h3 className="form-section-title">Médico o especialidad</h3>
                {selected ? (
                    <div className="card selected-choice">
                        {isDoctor(selected) ? (
                            <Avatar name={selectionName(selected)} square />
                        ) : (
                            <span className="avatar tile tone-primary" aria-hidden="true">
                                <Users size={20} />
                            </span>
                        )}
                        <div className="row-text">
                            <span className="row-title">{selectionName(selected)}</span>
                            <span className="row-meta">
                                {prettify(selected.Especialidad)} · {prettify(selected.Sucursal)}
                            </span>
                        </div>
                        <button type="button" className="btn btn-change" onClick={clearSelection}>
                            Cambiar
                        </button>
                    </div>
                ) : (
                    <>
                        <div className="search-field">
                            <SearchIcon size={18} color="var(--text-muted)" />
                            <input
                                className="search-input"
                                type="search"
                                enterKeyHint="search"
                                autoComplete="off"
                                autoFocus
                                placeholder="Apellido del médico o especialidad"
                                aria-label="Médico o especialidad"
                                value={searchText}
                                onChange={handleSearch}
                                onFocus={() => {
                                    if (searchedEnough) setShowResults(true);
                                }}
                            />
                            {loading ? (
                                <span className="search-field-end">
                                    <Spinner />
                                </span>
                            ) : (
                                searchText.length > 0 && (
                                    <button
                                        type="button"
                                        className="icon-btn"
                                        onClick={() => {
                                            cancelPendingSearch();
                                            setSearchText("");
                                            clearResults();
                                        }}
                                        aria-label="Borrar búsqueda"
                                    >
                                        <CircleX size={18} />
                                    </button>
                                )
                            )}
                        </div>
                        {!showResults && !searchedEnough && (
                            <p className="hint search-hint">Escribí al menos {MIN_SEARCH_LENGTH} letras.</p>
                        )}

                        {showResults && !loading && hasResults && (
                            <div className="list search-results" role="listbox" aria-label="Resultados">
                                {specialties.map((specialty) => (
                                    <SearchResult
                                        key={`especialidad-${specialty.IdEspecialidad}-${specialty.IdServicio}-${specialty.IdSucursal}`}
                                        title={prettify(specialty.Especialidad)}
                                        subtitle={`Cualquier profesional · ${prettify(specialty.Sucursal)}`}
                                        onSelect={() => select(specialty)}
                                    />
                                ))}
                                {doctors.map((doctor) => (
                                    <SearchResult
                                        key={`${doctor.IdRecurso}-${doctor.IdEspecialidad}-${doctor.IdServicio}-${doctor.IdSucursal}`}
                                        title={prettify(doctor.Nombre)}
                                        subtitle={`${prettify(doctor.Especialidad)} · ${prettify(doctor.Sucursal)}`}
                                        onSelect={() => select(doctor)}
                                    />
                                ))}
                            </div>
                        )}

                        {showResults && !loading && !hasResults && searchedEnough && (
                            <div className="search-empty">
                                <SearchX size={20} />
                                No encontramos resultados. Probá con otras palabras.
                            </div>
                        )}
                    </>
                )}

                {selected && (
                    <>
                        <h3 className="form-section-title">Tipo de turno</h3>
                        {loadingServices ? (
                            <div className="inline-loading">
                                <Spinner /> Cargando tipos de turno...
                            </div>
                        ) : serviceOptions.length === 0 ? (
                            <p className="hint">No hay tipos de turno disponibles para esta opción.</p>
                        ) : (
                            <div className="radio-list" role="radiogroup" aria-label="Tipo de turno">
                                {serviceOptions.map((service) => (
                                    <RadioOption
                                        key={service.Id}
                                        label={prettify(service.Nombre)}
                                        selected={service.Id === selectedService?.Id}
                                        onSelect={() => setSelectedService(service)}
                                    />
                                ))}
                            </div>
                        )}

                        <h3 className="form-section-title">Plazo</h3>
                        <TimeframePicker value={timeframe} onChange={setTimeframe} />

                        {selectedService && (
                            <div className="info-box new-search-summary">
                                <Bell size={16} />
                                <span>{searchSummary(selected, selectedService, timeframe)}</span>
                            </div>
                        )}
                    </>
                )}
            </div>

            <div className="new-search-footer">
                <button
                    type="button"
                    className="btn btn-primary btn-large btn-block"
                    onClick={handleAdd}
                    disabled={!selectedService || saving}
                >
                    {saving && <Spinner light />}
                    Crear búsqueda
                </button>
            </div>
        </section>
    );
}

interface SearchResultProps {
    title: string;
    subtitle: string;
    onSelect: () => void;
}

/** One doctor or specialty in the search results */
function SearchResult({ title, subtitle, onSelect }: SearchResultProps) {
    return (
        <button type="button" role="option" aria-selected={false} className="list-row search-result" onClick={onSelect}>
            <span className="row-text">
                <span className="row-title">{title}</span>
                <span className="row-meta">{subtitle}</span>
            </span>
            <ChevronRight size={16} color="var(--text-muted)" />
        </button>
    );
}
