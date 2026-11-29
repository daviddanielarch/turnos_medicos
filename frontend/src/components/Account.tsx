import { useAuth0 } from "@auth0/auth0-react";
import { LogOut, User } from "lucide-react";
import { showAlert } from "../alert";
import { clearStoredPatient, usePatientContext } from "../patient";

/** Who is signed in, and the patient the app works on */
export function AccountSummary() {
    const { user } = useAuth0();
    const { selectedPatient } = usePatientContext();

    const displayName = user?.name || user?.nickname || user?.email?.split("@")[0] || "Usuario";

    return (
        <div className="account-summary">
            <div className="account-user">{displayName}</div>
            {selectedPatient && (
                <div className="account-patient">
                    <User size={12} />
                    DNI: {selectedPatient.docid}
                </div>
            )}
        </div>
    );
}

/** Signs out after asking; compact shows only the icon */
export function LogoutButton({ compact = false }: { compact?: boolean }) {
    const { logout } = useAuth0();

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

    if (compact) {
        return (
            <button className="icon-btn icon-btn-danger" onClick={handleLogout} aria-label="Cerrar sesión">
                <LogOut size={20} />
            </button>
        );
    }

    return (
        <button className="btn btn-ghost btn-block logout-btn" onClick={handleLogout}>
            <LogOut size={18} />
            Cerrar sesión
        </button>
    );
}
