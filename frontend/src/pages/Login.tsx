import { useAuth0 } from "@auth0/auth0-react";
import { AlertCircle, Bell, Check, Users } from "lucide-react";
import { useState } from "react";
import { showAlert } from "../alert";
import { APP_NAME } from "../brand";
import LogoMark from "../components/LogoMark";
import Spinner from "../components/Spinner";
import "./Login.css";

const FEATURES = [
    { icon: Bell, text: "Búsquedas automáticas, sin refrescar la web" },
    { icon: Check, text: "Reservá o descartá con un toque" },
    { icon: Users, text: "Los turnos de toda la familia en un lugar" },
];

export default function Login() {
    const { loginWithRedirect, error } = useAuth0();
    const [isLoading, setIsLoading] = useState(false);

    const handleLogin = async () => {
        setIsLoading(true);
        try {
            // The browser leaves for Auth0 and comes back signed in
            await loginWithRedirect();
        } catch {
            showAlert("No se pudo iniciar sesión", "Intentá de nuevo.");
            setIsLoading(false);
        }
    };

    return (
        <div className="login">
            <div className="login-content">
                <div className="brand login-brand">
                    <span className="brand-mark login-mark">
                        <LogoMark size={28} />
                    </span>
                    {APP_NAME}
                </div>

                <div className="login-intro">
                    <h1 className="login-title">Enterate apenas se libera un turno</h1>
                    <p className="login-description">
                        Elegí médico o especialidad del Sanatorio Allende y te avisamos cuando aparezca un lugar que te
                        sirva.
                    </p>
                </div>

                <ul className="login-features">
                    {FEATURES.map(({ icon: Icon, text }) => (
                        <li key={text}>
                            <span className="login-feature-icon">
                                <Icon size={18} />
                            </span>
                            {text}
                        </li>
                    ))}
                </ul>
            </div>

            <div className="login-footer">
                {error && (
                    <div className="error-box">
                        <AlertCircle size={16} />
                        {error.message || "Error al iniciar sesión"}
                    </div>
                )}
                <button type="button" className="btn btn-primary btn-large btn-block" onClick={handleLogin} disabled={isLoading}>
                    {isLoading && <Spinner light />}
                    Iniciar sesión
                </button>
                <p className="login-disclaimer">App independiente. No es la app oficial del sanatorio.</p>
            </div>
        </div>
    );
}
