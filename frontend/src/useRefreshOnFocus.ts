import { useEffect, useRef } from "react";

/**
 * Calls `refresh` when the app comes back to the foreground, e.g. when the
 * installed PWA is reopened, like the native app did on focus.
 */
export function useRefreshOnFocus(refresh: () => void) {
    const latest = useRef(refresh);
    latest.current = refresh;

    useEffect(() => {
        const onVisibilityChange = () => {
            if (document.visibilityState === "visible") latest.current();
        };
        document.addEventListener("visibilitychange", onVisibilityChange);
        return () => document.removeEventListener("visibilitychange", onVisibilityChange);
    }, []);
}
