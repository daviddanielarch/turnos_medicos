import { useAuth0 } from "@auth0/auth0-react";
import { AlertCircle, LogIn, Stethoscope } from "lucide-react";
import { useState } from "react";
import { showAlert } from "../alert";
import Spinner from "../components/Spinner";
import { COLORS } from "../config";

export default function Login() {
    const { loginWithRedirect, error } = useAuth0();
    const [isLoading, setIsLoading] = useState(false);

    const handleLogin = async () => {
        setIsLoading(true);
        try {
            // The browser leaves for Auth0 and comes back signed in
            await loginWithRedirect();
        } catch {
            showAlert("Error de inicio de sesión", "No se pudo iniciar sesión. Por favor, inténtalo de nuevo.");
            setIsLoading(false);
        }
    };

    return (
        <div className="login">
            <div className="login-header">
                <div className="login-logo">
                    <Stethoscope size={72} color={COLORS.PRIMARY} />
                </div>
                <h1 className="login-title">Sanatorio Allende</h1>
                <div className="login-subtitle">Turnos Médicos</div>
            </div>
            <div className="login-form">
                <h2 className="login-welcome">Bienvenido a tu aplicación de turnos médicos</h2>
                <p className="login-description">
                    Inicia sesión para acceder a tus turnos activos y buscar nuevas citas médicas
                </p>
                <button className="btn btn-primary btn-large" onClick={handleLogin} disabled={isLoading}>
                    {isLoading ? <Spinner light /> : <LogIn size={20} />}
                    Iniciar Sesión
                </button>
                {error && (
                    <div className="error-box">
                        <AlertCircle size={16} />
                        {error.message || "Error al iniciar sesión"}
                    </div>
                )}
            </div>
        </div>
    );
}
