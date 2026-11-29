import { useAuth0 } from "@auth0/auth0-react";
import { showAlert } from "./alert";
import { clearStoredPatient } from "./patient";

/** Asks to confirm, then signs out and forgets the selected patient */
export function useLogout() {
    const { logout } = useAuth0();

    return () =>
        showAlert("Cerrar sesión", "¿Querés cerrar sesión?", [
            { text: "Cancelar", style: "cancel" },
            {
                text: "Cerrar sesión",
                style: "destructive",
                onPress: () => {
                    clearStoredPatient();
                    logout({ logoutParams: { returnTo: window.location.origin } });
                },
            },
        ]);
}
