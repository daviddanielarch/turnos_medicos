import { useAuth0 } from "@auth0/auth0-react";
import { LogOut, RefreshCw, User } from "lucide-react";
import { showAlert } from "../alert";
import { clearStoredPatient, usePatientContext } from "../patient";

interface HeaderProps {
    title: string;
    // Shows a reload button; installed PWAs have no pull-to-refresh
    onRefresh?: () => void;
    refreshing?: boolean;
}

export default function Header({ title, onRefresh, refreshing = false }: HeaderProps) {
    const { user, logout } = useAuth0();
    const { selectedPatient } = usePatientContext();

    const displayName = user?.name || user?.nickname || user?.email?.split("@")[0] || "Usuario";

    const handleLogout = () => {
        showAlert("Cerrar Sesión", "¿Estás seguro de que quieres cerrar sesión?", [
            { text: "Cancelar", style: "cancel" },
            {
                text: "Cerrar Sesión",
                style: "destructive",
                onPress: () => {
                    clearStoredPatient();
                    logout({ logoutParams: { returnTo: window.location.origin } });
                },
            },
        ]);
    };

    return (
        <header className="header">
            <div className="header-titles">
                <h1 className="header-title">{title}</h1>
                <div className="header-user">{displayName}</div>
                {selectedPatient && (
                    <div className="header-patient">
                        <User size={12} />
                        DNI: {selectedPatient.docid}
                    </div>
                )}
            </div>
            {onRefresh && (
                <button className="icon-btn" onClick={onRefresh} disabled={refreshing} aria-label="Actualizar">
                    <RefreshCw size={20} className={refreshing ? "spin" : undefined} />
                </button>
            )}
            <button className="icon-btn icon-btn-danger" onClick={handleLogout} aria-label="Cerrar sesión">
                <LogOut size={20} />
            </button>
        </header>
    );
}
