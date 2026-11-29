import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import apiService from "../api";
import * as push from "../push";
import NotificationsSettings from "./NotificationsSettings";

vi.mock("../push", () => ({
    getPushState: vi.fn(),
    enablePush: vi.fn(),
    disablePush: vi.fn(),
}));

describe("NotificationsSettings", () => {
    afterEach(() => {
        cleanup();
        vi.clearAllMocks();
    });

    it("turns notifications on from the switch", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("off");
        vi.mocked(push.enablePush).mockResolvedValue("on");
        render(<NotificationsSettings />);

        await userEvent.click(await screen.findByRole("switch", { name: /activar notificaciones/i }));

        expect(push.enablePush).toHaveBeenCalled();
        const toggle = await screen.findByRole("switch", { name: /desactivar notificaciones/i });
        expect(toggle.getAttribute("aria-checked")).toBe("true");
    });

    it("when on, sends a test and can turn them off", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("on");
        const sendTest = vi.spyOn(apiService, "sendPushTest").mockResolvedValue({ success: true, data: { sent: 1 } });
        render(<NotificationsSettings />);

        await userEvent.click(await screen.findByRole("button", { name: /enviar notificación de prueba/i }));
        expect(sendTest).toHaveBeenCalled();

        await userEvent.click(screen.getByRole("switch", { name: /desactivar notificaciones/i }));
        expect(push.disablePush).toHaveBeenCalled();
        expect(await screen.findByRole("switch", { name: /activar notificaciones/i })).toBeTruthy();
        expect(screen.queryByRole("button", { name: /enviar notificación de prueba/i })).toBeNull();
    });

    it("explains how to unblock them, with nothing to switch", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("denied");
        render(<NotificationsSettings />);

        expect(await screen.findByText(/bloqueaste las notificaciones/i)).toBeTruthy();
        expect(screen.queryByRole("switch")).toBeNull();
    });

    it("tells iPhone users to install the app first", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("unsupported");
        render(<NotificationsSettings />);

        expect(await screen.findByText(/pantalla de inicio/i)).toBeTruthy();
    });

    it("shows nothing while the server has push turned off", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("unavailable");
        const { container } = render(<NotificationsSettings />);

        await vi.waitFor(() => expect(push.getPushState).toHaveBeenCalled());
        expect(container.textContent).toBe("");
    });
});
