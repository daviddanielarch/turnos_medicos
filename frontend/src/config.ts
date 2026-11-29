// VITE_* variables are inlined into the bundle at build time
export const API_HOST: string = import.meta.env.VITE_API_HOST || "http://localhost:8000";

export const AUTH0_CONFIG = {
    domain: "daviddanielarch.auth0.com",
    // Auth0 "Single Page Application" client
    clientId: import.meta.env.VITE_AUTH0_CLIENT_ID || "8IYHXBrV3fqEEfFsupCZNfXc8ikTS8CB",
    audience: "https://daviddanielarch.auth0.com/api/v2/",
    scope: "openid profile email",
} as const;

export const COLORS = {
    PRIMARY: "#959de1",
} as const;

export interface TimeframeOption {
    value: string;
    label: string;
}

// How far ahead an appointment may be for the search to report it
export const TIMEFRAME_OPTIONS: TimeframeOption[] = [
    { value: "anytime", label: "Cualquier momento" },
    { value: "1 week", label: "1 semana" },
    { value: "2 weeks", label: "2 semanas" },
    { value: "3 weeks", label: "3 semanas" },
];

export const timeframeLabel = (value: string) =>
    TIMEFRAME_OPTIONS.find((option) => option.value === value)?.label ?? value;
