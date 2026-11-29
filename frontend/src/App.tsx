import { useAuth0 } from "@auth0/auth0-react";
import { CalendarDays, List, Search as SearchIcon, Users } from "lucide-react";
import { useEffect } from "react";
import { Navigate, NavLink, Route, Routes } from "react-router-dom";
import apiService from "./api";
import Spinner from "./components/Spinner";
import ActiveSearches from "./pages/ActiveSearches";
import BestAppointments from "./pages/BestAppointments";
import Login from "./pages/Login";
import Patients from "./pages/Patients";
import Search from "./pages/Search";

const TABS = [
    { to: "/", label: "Turnos activados", icon: List },
    { to: "/search", label: "Buscar", icon: SearchIcon },
    { to: "/best-appointments", label: "Mejores turnos", icon: CalendarDays },
    { to: "/patients", label: "Pacientes", icon: Users },
];

export default function App() {
    const { isLoading, isAuthenticated, getAccessTokenSilently } = useAuth0();

    useEffect(() => {
        apiService.setCredentialsGetter(async () => ({ accessToken: await getAccessTokenSilently() }));
    }, [getAccessTokenSilently]);

    if (isLoading) {
        return (
            <div className="center-screen">
                <Spinner large />
            </div>
        );
    }

    if (!isAuthenticated) {
        return <Login />;
    }

    return (
        <div className="app">
            <main className="app-content">
                <Routes>
                    <Route path="/" element={<ActiveSearches />} />
                    <Route path="/search" element={<Search />} />
                    <Route path="/best-appointments" element={<BestAppointments />} />
                    <Route path="/patients" element={<Patients />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </main>
            <nav className="tab-bar">
                {TABS.map(({ to, label, icon: Icon }) => (
                    <NavLink key={to} to={to} end className={({ isActive }) => `tab${isActive ? " tab-active" : ""}`}>
                        <Icon size={22} />
                        <span>{label}</span>
                    </NavLink>
                ))}
            </nav>
        </div>
    );
}
