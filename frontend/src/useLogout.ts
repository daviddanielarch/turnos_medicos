import { useAuth0 } from "@auth0/auth0-react";
import { showAlert } from "./alert";

/** Asks to confirm, then signs out; the selected patient stays in the backend */
export function useLogout() {
    const { logout } = useAuth0();

    return () =>
        showAlert("Cerrar sesión", "¿Querés cerrar sesión?", [
            { text: "Cancelar", style: "cancel" },
            {
                text: "Cerrar sesión",
                style: "destructive",
                onPress: () => logout({ logoutParams: { returnTo: window.location.origin } }),
            },
        ]);
}
