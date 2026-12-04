// How the service worker answers page loads (navigations), kept apart from
// src/sw.ts so it can be tested without a service worker

// Long enough for a slow mobile connection, short enough that a dead one
// still opens the app from the cache
export const NAVIGATION_TIMEOUT_MS = 3000;

/**
 * The page from the network, so a refresh right after a deploy already runs
 * it; the cached page when the network fails, is too slow or the server errs,
 * so the installed app still opens.
 */
export async function networkFirstPage(
    fetchPage: (signal: AbortSignal) => Promise<Response>,
    cachedPage: () => Promise<Response | undefined>,
    timeoutMs = NAVIGATION_TIMEOUT_MS,
): Promise<Response> {
    let response: Response | undefined;
    try {
        response = await fetchPage(AbortSignal.timeout(timeoutMs));
        if (response.ok) return response;
    } catch {
        // Offline or too slow: the cached page below
    }
    return (await cachedPage()) ?? response ?? Response.error();
}
