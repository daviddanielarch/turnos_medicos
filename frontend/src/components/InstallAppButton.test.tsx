import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import InstallAppButton from "./InstallAppButton";

const ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36";
const DESKTOP = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36";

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

function onPlatform(userAgent: string) {
    vi.spyOn(navigator, "userAgent", "get").mockReturnValue(userAgent);
}

describe("InstallAppButton", () => {
    afterEach(() => {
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
});
