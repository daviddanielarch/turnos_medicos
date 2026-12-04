// VITE_* variables are inlined into the bundle at build time
export const API_HOST: string = import.meta.env.VITE_API_HOST || "http://localhost:8000";

export const AUTH0_CONFIG = {
    domain: "daviddanielarch.auth0.com",
    // Auth0 "Single Page Application" client
    clientId: import.meta.env.VITE_AUTH0_CLIENT_ID || "8IYHXBrV3fqEEfFsupCZNfXc8ikTS8CB",
    // The API the access token is for; must match the backend's AUTH0_AUDIENCE.
    // Our own Auth0 API: it allows offline access, so sessions renew with refresh tokens
    audience: import.meta.env.VITE_AUTH0_AUDIENCE || "https://api.secancelo.com.ar",
    scope: "openid profile email",
} as const;

export interface TimeframeOption {
    value: string;
    // Short, for the segmented picker
    label: string;
    // Reads after "un turno …", e.g. "en las próximas 2 semanas"
    description: string;
}

// How far ahead an appointment may be for the search to report it
export const TIMEFRAME_OPTIONS: TimeframeOption[] = [
    { value: "1 week", label: "1 sem", description: "en la próxima semana" },
    { value: "2 weeks", label: "2 sem", description: "en las próximas 2 semanas" },
    { value: "3 weeks", label: "3 sem", description: "en las próximas 3 semanas" },
    { value: "anytime", label: "Sin límite", description: "en cualquier fecha" },
];

export const DEFAULT_TIMEFRAME = "anytime";

export const timeframeDescription = (value: string) =>
    TIMEFRAME_OPTIONS.find((option) => option.value === value)?.description ?? value;
