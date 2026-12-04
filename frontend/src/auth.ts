import { useAuth0 } from "@auth0/auth0-react";

// Auth0's answers when the saved session is over: only a new login gives a token
const SESSION_OVER_ERRORS = new Set([
    "login_required",
    "consent_required",
    "interaction_required",
    "invalid_grant",
    "missing_refresh_token",
]);

function isSessionOver(error: unknown): boolean {
    return error instanceof Error && "error" in error && SESSION_OVER_ERRORS.has(String(error.error));
}

/**
 * The API's access token. When the session is over the user goes to log in:
 * Auth0 still remembers them as signed in, so the app would never show Login.
 */
export function useAccessToken() {
    const { getAccessTokenSilently, loginWithRedirect } = useAuth0();

    return async () => {
        try {
            return { accessToken: await getAccessTokenSilently() };
        } catch (error) {
            if (isSessionOver(error)) {
                await loginWithRedirect();
            }
            throw error;
        }
    };
}
