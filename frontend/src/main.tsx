// Shared styles first, so page stylesheets can override them
import "./styles.css";
import { Auth0Provider } from "@auth0/auth0-react";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { AUTH0_CONFIG } from "./config";
import { PatientProvider } from "./patient";
import { keepAppUpdated } from "./pwa";

keepAppUpdated();

createRoot(document.getElementById("root")!).render(
    <StrictMode>
        <Auth0Provider
            domain={AUTH0_CONFIG.domain}
            clientId={AUTH0_CONFIG.clientId}
            authorizationParams={{
                redirect_uri: window.location.origin,
                audience: AUTH0_CONFIG.audience,
                scope: AUTH0_CONFIG.scope,
            }}
            // Keep the session across reloads (Safari blocks the iframe-based silent auth)
            cacheLocation="localstorage"
            useRefreshTokens
            useRefreshTokensFallback
        >
            <BrowserRouter>
                <PatientProvider>
                    <App />
                </PatientProvider>
            </BrowserRouter>
        </Auth0Provider>
    </StrictMode>,
);
