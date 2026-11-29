import { CalendarDays, List, Search as SearchIcon, Stethoscope, Users } from "lucide-react";
import { NavLink } from "react-router-dom";
import { AccountSummary, LogoutButton } from "./Account";

const TABS = [
    { to: "/", label: "Turnos activados", icon: List },
    { to: "/search", label: "Buscar", icon: SearchIcon },
    { to: "/best-appointments", label: "Mejores turnos", icon: CalendarDays },
    { to: "/patients", label: "Pacientes", icon: Users },
];

/** A tab bar at the bottom on phones, a sidebar with the account on desktop */
export default function Navigation() {
    return (
        <nav className="nav">
            <div className="nav-brand desktop-only">
                <span className="nav-logo">
                    <Stethoscope size={20} />
                </span>
                Turnos Médicos
            </div>
            <div className="nav-links">
                {TABS.map(({ to, label, icon: Icon }) => (
                    <NavLink key={to} to={to} end className={({ isActive }) => `tab${isActive ? " tab-active" : ""}`}>
                        <Icon size={22} />
                        <span>{label}</span>
                    </NavLink>
                ))}
            </div>
            <div className="nav-account desktop-only">
                <AccountSummary />
                <LogoutButton />
            </div>
        </nav>
    );
}
