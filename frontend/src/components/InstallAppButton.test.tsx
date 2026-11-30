import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import InstallAppButton from "./InstallAppButton";

const ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36";
const DESKTOP = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36";
const IPHONE_SAFARI =
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1";
const MAC_SAFARI =
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Safari/605.1.15";

/** What Chrome fires when the app can be installed and isn't yet */
function offerInstall(outcome: "accepted" | "dismissed" = "accepted") {
    const event = Object.assign(new Event("beforeinstallprompt", { cancelable: true }), {
        prompt: vi.fn(async () => undefined),
        userChoice: Promise.resolve({ outcome }),
    });
    act(() => {
        window.dispatchEvent(event);
    });
    return event;
}

function onPlatform(userAgent: string, { touchPoints = 0, installedAppOpen = false } = {}) {
    vi.spyOn(navigator, "userAgent", "get").mockReturnValue(userAgent);
    Object.defineProperty(navigator, "maxTouchPoints", { value: touchPoints, configurable: true });
    // Safari on iOS says whether the page runs as the app added to the home screen
    Object.defineProperty(navigator, "standalone", { value: installedAppOpen, configurable: true });
}

describe("InstallAppButton", () => {
    afterEach(() => {
        localStorage.clear();
        // The app ends installed, so no offer carries over to the next test
        act(() => {
            window.dispatchEvent(new Event("appinstalled"));
        });
        cleanup();
        vi.restoreAllMocks();
    });

    it("offers to install the app on Android and opens the browser's install dialog", async () => {
        onPlatform(ANDROID);
        render(<InstallAppButton />);
        const offer = offerInstall();

        await userEvent.click(screen.getByRole("button", { name: "Instalar" }));

        expect(offer.prompt).toHaveBeenCalled();
        expect(screen.queryByRole("button", { name: "Instalar" })).toBeNull();
    });

    it("keeps Chrome's own install banner from showing on Android", () => {
        onPlatform(ANDROID);
        render(<InstallAppButton />);

        expect(offerInstall().defaultPrevented).toBe(true);
    });

    it("shows nothing while the browser has not offered to install", () => {
        onPlatform(ANDROID);
        render(<InstallAppButton />);

        expect(screen.queryByRole("button", { name: "Instalar" })).toBeNull();
    });

    it("shows nothing on other platforms, and leaves their browser's offer alone", () => {
        onPlatform(DESKTOP);
        render(<InstallAppButton />);

        const offer = offerInstall();

        expect(screen.queryByRole("button", { name: "Instalar" })).toBeNull();
        expect(offer.defaultPrevented).toBe(false);
    });

    it("goes away once the app is installed from the browser's menu", () => {
        onPlatform(ANDROID);
        render(<InstallAppButton />);
        offerInstall();

        act(() => {
            window.dispatchEvent(new Event("appinstalled"));
        });

        expect(screen.queryByRole("button", { name: "Instalar" })).toBeNull();
    });

    describe("on iPhone and iPad", () => {
        it("explains how to add the app to the home screen", async () => {
            onPlatform(IPHONE_SAFARI, { touchPoints: 5 });
            render(<InstallAppButton />);

            await userEvent.click(screen.getByRole("button", { name: "Instalar" }));

            const steps = screen.getByRole("dialog", { name: "Instalar la app" });
            expect(steps.textContent).toContain("Compartir");
            expect(steps.textContent).toContain("Agregar a pantalla de inicio");
            expect(steps.textContent).toContain("notificaciones");
        });

        it("is offered on an iPad, which says it is a Mac", () => {
            onPlatform(MAC_SAFARI, { touchPoints: 5 });
            render(<InstallAppButton />);

            expect(screen.getByRole("button", { name: "Instalar" })).toBeTruthy();
        });

        it("stops offering it once the user says the app is installed", async () => {
            onPlatform(IPHONE_SAFARI, { touchPoints: 5 });
            render(<InstallAppButton />);
            await userEvent.click(screen.getByRole("button", { name: "Instalar" }));

            await userEvent.click(screen.getByRole("button", { name: "Ya la instalé" }));
            cleanup();
            render(<InstallAppButton />);

            expect(screen.queryByRole("button", { name: "Instalar" })).toBeNull();
        });

        it("is not offered inside the installed app", () => {
            onPlatform(IPHONE_SAFARI, { touchPoints: 5, installedAppOpen: true });
            render(<InstallAppButton />);

            expect(screen.queryByRole("button", { name: "Instalar" })).toBeNull();
        });

        it("is not offered on a Mac", () => {
            onPlatform(MAC_SAFARI);
            render(<InstallAppButton />);

            expect(screen.queryByRole("button", { name: "Instalar" })).toBeNull();
        });
    });
});
