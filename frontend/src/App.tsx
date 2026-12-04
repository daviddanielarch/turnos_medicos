import { useAuth0 } from "@auth0/auth0-react";
import { Bell, CalendarCheck, ChevronsUpDown, CloudOff, LogOut, Users } from "lucide-react";
import { Link, Navigate, NavLink, Route, Routes } from "react-router-dom";
import apiService from "./api";
import { useAccessToken } from "./auth";
import { APP_NAME } from "./brand";
import Avatar from "./components/Avatar";
import LogoMark from "./components/LogoMark";
import EmptyState from "./components/EmptyState";
import InstallAppButton from "./components/InstallAppButton";
import Spinner from "./components/Spinner";
import { formatDocId, prettify } from "./format";
import Appointments from "./pages/Appointments";
import Login from "./pages/Login";
import Patients from "./pages/Patients";
import Searches from "./pages/Searches";
import { PatientProvider, usePatientContext } from "./patient";
import { useLogout } from "./useLogout";

const SECTIONS = [
    { to: "/", label: "Turnos", icon: CalendarCheck },
    { to: "/searches", label: "Búsquedas", icon: Bell },
    { to: "/patients", label: "Pacientes", icon: Users },
];

export default function App() {
    const { isLoading, isAuthenticated } = useAuth0();
    const getAccessToken = useAccessToken();

    // Set while rendering, not in an effect: PatientProvider's first request
    // runs in its own effect, which React runs before this component's effects
    apiService.setCredentialsGetter(getAccessToken);

    if (isLoading) {
        return <FullScreenSpinner />;
    }

    if (!isAuthenticated) {
        return <Login />;
    }

    return (
        <PatientProvider>
            <SignedInApp />
        </PatientProvider>
    );
}

function FullScreenSpinner() {
    return (
        <div className="center-screen">
            <Spinner large />
        </div>
    );
}

/** Waits for the patients and the saved selection, so pages never start without them */
function SignedInApp() {
    const { status, reloadPatients } = usePatientContext();

    if (status === "loading") {
        return <FullScreenSpinner />;
    }

    if (status === "failed") {
        return (
            <div className="center-screen load-error">
                <EmptyState
                    icon={CloudOff}
                    title="No pudimos cargar tus pacientes"
                    hint="Revisá la conexión e intentá de nuevo."
                >
                    <button type="button" className="btn btn-primary" onClick={() => reloadPatients()}>
                        Reintentar
                    </button>
                </EmptyState>
            </div>
        );
    }

    return (
        <div className="shell">
            <Navigation />
            <main className="shell-main">
                <Routes>
                    <Route path="/" element={<Appointments />} />
                    <Route path="/searches" element={<Searches />} />
                    <Route path="/searches/new" element={<Searches />} />
                    <Route path="/patients" element={<Patients />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </main>
        </div>
    );
}

/** Bottom tab bar on phones; on desktop a sidebar that also holds the patient and sign out */
function Navigation() {
    const { selectedPatient } = usePatientContext();
    const logout = useLogout();

    return (
        <nav className="nav" aria-label="Secciones">
            <div className="brand desktop-only">
                <span className="brand-mark">
                    <LogoMark size={20} />
                </span>
                {APP_NAME}
            </div>

            {selectedPatient && (
                <Link to="/patients" className="nav-patient desktop-only" aria-label="Cambiar paciente">
                    <Avatar name={prettify(selectedPatient.name)} tone="solid" size="medium" />
                    <span className="nav-patient-text">
                        <span className="row-title">{prettify(selectedPatient.name)}</span>
                        <span className="row-meta">DNI {formatDocId(selectedPatient.docid)}</span>
                    </span>
                    <ChevronsUpDown size={16} color="var(--text-muted)" />
                </Link>
            )}

            <div className="nav-links">
                {SECTIONS.map(({ to, label, icon: Icon }) => (
                    <NavLink
                        key={to}
                        to={to}
                        end={to === "/"}
                        className={({ isActive }) => `nav-link${isActive ? " nav-link-active" : ""}`}
                    >
                        <span className="nav-icon">
                            <Icon size={20} />
                        </span>
                        {label}
                    </NavLink>
                ))}
                <InstallAppButton />
            </div>

            <div className="nav-spacer desktop-only" />
            <button type="button" className="nav-logout desktop-only" onClick={logout}>
                <LogOut size={18} />
                Cerrar sesión
            </button>
        </nav>
    );
}
