import {
    ChevronDown,
    ChevronRight,
    ChevronUp,
    CircleCheck,
    CircleX,
    Clock,
    LucideIcon,
    MapPin,
    MousePointerClick,
    Plus,
    Search as SearchIcon,
    SearchX,
    Star,
    Stethoscope,
    Users,
} from "lucide-react";
import { ChangeEvent, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { showAlert } from "../alert";
import apiService, { AppointmentType, Doctor, Specialty } from "../api";
import EmptyState from "../components/EmptyState";
import Header from "../components/Header";
import Spinner from "../components/Spinner";
import { TIMEFRAME_OPTIONS, TimeframeOption } from "../config";
import { usePatientContext } from "../patient";
import "./Search.css";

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

const NO_PATIENT_MESSAGE = "No patient selected. Please select a patient first.";

/** Find a doctor or a specialty and start searching appointments with it */
export default function Search() {
    const [searchText, setSearchText] = useState("");
    const [selected, setSelected] = useState<SearchSelection | null>(null);
    const [selectedService, setSelectedService] = useState<AppointmentType | null>(null);
    const [selectedTimeframe, setSelectedTimeframe] = useState<TimeframeOption>(TIMEFRAME_OPTIONS[0]);
    const [showDropdown, setShowDropdown] = useState(false);
    const [filteredDoctors, setFilteredDoctors] = useState<Doctor[]>([]);
    const [filteredSpecialties, setFilteredSpecialties] = useState<Specialty[]>([]);
    const [serviceOptions, setServiceOptions] = useState<AppointmentType[]>([]);
    const [loading, setLoading] = useState(false);
    const [loadingServices, setLoadingServices] = useState(false);
    const [saving, setSaving] = useState(false);
    const debounceTimeoutRef = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
    // Only the latest search may show its results; older answers arriving late are dropped
    const latestSearchRef = useRef(0);
    const { selectedPatient } = usePatientContext();
    const navigate = useNavigate();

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
        if (!selectedPatient) {
            showAlert("Error", NO_PATIENT_MESSAGE);
            return;
        }

        setLoadingServices(true);
        try {
            const response = await apiService.getAppointmentTypes(
                selectedPatient.id,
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
        setFilteredDoctors([]);
        setFilteredSpecialties([]);
        setShowDropdown(false);
    };

    const performSearch = async (searchTerm: string) => {
        if (!selectedPatient) {
            showAlert("Error", NO_PATIENT_MESSAGE);
            return;
        }

        const searchId = ++latestSearchRef.current;
        const isLatest = () => searchId === latestSearchRef.current;

        setLoading(true);
        try {
            const response = await apiService.getDoctors(selectedPatient.id, searchTerm);
            if (!isLatest()) return;

            if (response.success && response.data) {
                const doctorsData = response.data.doctors;
                setFilteredSpecialties(specialtiesMatching(doctorsData?.Especialidades ?? [], searchTerm));
                setFilteredDoctors(doctorsData?.Profesionales ?? []);
                setShowDropdown(true);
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
        setSearchText(isDoctor(selection) ? selection.Nombre : selection.Especialidad);
        clearResults();
        setSelectedService(null);
        fetchAppointmentTypes(selection);
    };

    const clearSelection = () => {
        cancelPendingSearch();
        setSelected(null);
        setSelectedService(null);
        setSelectedTimeframe(TIMEFRAME_OPTIONS[0]);
        setSearchText("");
        clearResults();
        setServiceOptions([]);
    };

    const handleAdd = async () => {
        if (!selected || !selectedService) return;

        if (!selectedPatient) {
            showAlert("Error", NO_PATIENT_MESSAGE);
            return;
        }
        if (!selectedPatient.id) {
            showAlert("Error", "Selected patient has no valid ID.");
            return;
        }

        setSaving(true);
        try {
            const response = await apiService.createFindAppointment({
                id_servicio: selected.IdServicio,
                id_sucursal: selected.IdSucursal,
                id_especialidad: selected.IdEspecialidad,
                id_prestacion: selectedService.Id,
                id_tipo_prestacion: selectedService.IdTipoPrestacion,
                nombre_tipo_prestacion: selectedService.Nombre,
                patient_id: selectedPatient.id,
                servicio: selected.Servicio,
                sucursal: selected.Sucursal,
                especialidad: selected.Especialidad,
                desired_timeframe: selectedTimeframe.value,
                ...(isDoctor(selected) && {
                    id_recurso: selected.IdRecurso,
                    id_tipo_recurso: selected.IdTipoRecurso,
                    doctor_name: selected.Nombre,
                }),
            });

            if (response.success) {
                clearSelection();
                navigate("/");
            } else {
                console.error("Failed to create appointment:", response.error);
                showAlert("Error", response.error || "Failed to create appointment");
            }
        } catch (error) {
            console.error("Error creating appointment:", error);
            showAlert("Error", "Network error while creating appointment");
        } finally {
            setSaving(false);
        }
    };

    const hasResults = filteredSpecialties.length > 0 || filteredDoctors.length > 0;
    const searchedEnough = searchText.trim().length >= MIN_SEARCH_LENGTH;

    return (
        <>
            <Header title="Buscar" />
            <div className="page-body search-page">
                {/* Results on the left, the chosen one on the right on desktop */}
                <div className="search-column">
                    <div className="card search-box">
                        <SearchIcon size={22} color="var(--text-muted)" />
                        <input
                            className="search-input"
                            type="search"
                            enterKeyHint="search"
                            autoComplete="off"
                            placeholder="Medico o especialidad"
                            aria-label="Medico o especialidad"
                            value={searchText}
                            onChange={handleSearch}
                            onFocus={() => {
                                if (searchedEnough) setShowDropdown(true);
                            }}
                        />
                        {searchText.length > 0 && (
                            <button className="icon-btn search-clear" onClick={clearSelection} aria-label="Borrar búsqueda">
                                <CircleX size={20} />
                            </button>
                        )}
                    </div>

                    {loading && (
                        <div className="card loading">
                            <Spinner large />
                            Cargando médicos...
                        </div>
                    )}

                    {showDropdown && !loading && hasResults && (
                        <div className="options search-results">
                            {filteredSpecialties.map((specialty) => (
                                <SearchResult
                                    key={`especialidad-${specialty.IdEspecialidad}-${specialty.IdServicio}-${specialty.IdSucursal}`}
                                    title={specialty.Especialidad}
                                    subtitleIcon={Users}
                                    subtitle="Especialidad · cualquier profesional"
                                    location={specialty.Sucursal}
                                    onSelect={() => select(specialty)}
                                />
                            ))}
                            {filteredDoctors.map((doctor) => (
                                <SearchResult
                                    key={`${doctor.IdRecurso}-${doctor.IdEspecialidad}-${doctor.IdServicio}-${doctor.IdSucursal}`}
                                    title={doctor.Nombre}
                                    subtitleIcon={Star}
                                    subtitle={doctor.Especialidad}
                                    location={doctor.Sucursal}
                                    onSelect={() => select(doctor)}
                                />
                            ))}
                        </div>
                    )}

                    {showDropdown && !loading && !hasResults && searchedEnough && (
                        <EmptyState
                            icon={SearchX}
                            title="No se encontraron resultados"
                            hint="Intenta con diferentes palabras clave"
                        />
                    )}
                </div>

                {selected ? (
                    <div className="card search-selected">
                        <h2 className="search-selected-heading">
                            <CircleCheck size={24} color="var(--primary)" />
                            {isDoctor(selected) ? "Medico seleccionado" : "Especialidad seleccionada"}
                        </h2>
                        <div className="search-selected-summary">
                            <div className="search-selected-name">
                                {isDoctor(selected) ? selected.Nombre : "Cualquier profesional"}
                            </div>
                            <div className="detail">
                                <Star size={14} />
                                {selected.Especialidad}
                            </div>
                            <div className="detail">
                                <Stethoscope size={14} />
                                {selected.Servicio}
                            </div>
                            <div className="detail">
                                <MapPin size={16} />
                                {selected.Sucursal}
                            </div>
                        </div>

                        <h3 className="form-section-title">Tipo de turno</h3>
                        {loadingServices ? (
                            <div className="search-trigger">
                                <span className="search-trigger-value">
                                    <Spinner />
                                    Cargando tipos de turno...
                                </span>
                            </div>
                        ) : (
                            <Dropdown
                                label="Tipo de turno"
                                icon={Stethoscope}
                                placeholder="Choose service type..."
                                options={serviceOptions}
                                selected={selectedService}
                                optionKey={(service) => service.Id}
                                optionLabel={(service) => service.Nombre}
                                onSelect={setSelectedService}
                            />
                        )}

                        <h3 className="form-section-title form-section-gap">Buscar turnos dentro de</h3>
                        <Dropdown
                            label="Buscar turnos dentro de"
                            icon={Clock}
                            options={TIMEFRAME_OPTIONS}
                            selected={selectedTimeframe}
                            optionKey={(timeframe) => timeframe.value}
                            optionLabel={(timeframe) => timeframe.label}
                            onSelect={setSelectedTimeframe}
                        />

                        <button
                            className="btn btn-primary btn-block search-add"
                            onClick={handleAdd}
                            disabled={!selectedService || saving}
                        >
                            {saving ? <Spinner light /> : <Plus size={20} />}
                            {selectedService ? "Agregar" : "Seleccionar tipo de turno"}
                        </button>
                    </div>
                ) : (
                    <div className="desktop-only">
                        <EmptyState
                            icon={MousePointerClick}
                            title="Elige un médico o especialidad"
                            hint="Búscalo a la izquierda para configurar qué turno quieres"
                        />
                    </div>
                )}
            </div>
        </>
    );
}

interface SearchResultProps {
    title: string;
    subtitleIcon: LucideIcon;
    subtitle: string;
    location: string;
    onSelect: () => void;
}

/** One doctor or specialty in the search results */
function SearchResult({ title, subtitleIcon: SubtitleIcon, subtitle, location, onSelect }: SearchResultProps) {
    return (
        <button type="button" className="option search-result" onClick={onSelect}>
            <div className="card-main">
                <div className="card-title">{title}</div>
                <div className="detail">
                    <SubtitleIcon size={14} />
                    {subtitle}
                </div>
                <div className="detail">
                    <MapPin size={14} />
                    {location}
                </div>
            </div>
            <ChevronRight size={16} color="var(--text-muted)" />
        </button>
    );
}

interface DropdownProps<T> {
    label: string;
    icon: LucideIcon;
    placeholder?: string;
    options: T[];
    selected: T | null;
    optionKey: (option: T) => string | number;
    optionLabel: (option: T) => string;
    onSelect: (option: T) => void;
}

/** A button showing the current choice that opens the list of choices below it */
function Dropdown<T>({ label, icon: Icon, placeholder, options, selected, optionKey, optionLabel, onSelect }: DropdownProps<T>) {
    const [open, setOpen] = useState(false);

    return (
        <>
            <button
                type="button"
                className={`search-trigger${selected ? " search-trigger-chosen" : ""}`}
                aria-haspopup="listbox"
                aria-expanded={open}
                aria-label={label}
                onClick={() => setOpen(!open)}
            >
                <span className="search-trigger-value">
                    <Icon size={18} color="var(--text-muted)" />
                    {selected ? optionLabel(selected) : placeholder}
                </span>
                {open ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
            </button>

            {open && options.length > 0 && (
                <div className="options search-dropdown" role="listbox" aria-label={label}>
                    {options.map((option) => {
                        const isSelected = option === selected;
                        return (
                            <button
                                key={optionKey(option)}
                                type="button"
                                role="option"
                                aria-selected={isSelected}
                                className={`option${isSelected ? " option-selected" : ""}`}
                                onClick={() => {
                                    onSelect(option);
                                    setOpen(false);
                                }}
                            >
                                <span className="option-title">{optionLabel(option)}</span>
                            </button>
                        );
                    })}
                </div>
            )}
        </>
    );
}
