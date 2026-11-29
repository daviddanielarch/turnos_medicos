import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import apiService from "../api";
import * as push from "../push";
import PushNotificationsCard from "./PushNotificationsCard";

vi.mock("../push", () => ({
    getPushState: vi.fn(),
    enablePush: vi.fn(),
    disablePush: vi.fn(),
}));

describe("PushNotificationsCard", () => {
    afterEach(() => {
        cleanup();
        vi.clearAllMocks();
    });

    it("turns notifications on from a tap", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("off");
        vi.mocked(push.enablePush).mockResolvedValue("on");
        render(<PushNotificationsCard />);

        await userEvent.click(await screen.findByRole("button", { name: /activar notificaciones/i }));

        expect(push.enablePush).toHaveBeenCalled();
        expect(await screen.findByText(/notificaciones activadas/i)).toBeTruthy();
    });

    it("when on, sends a test and can turn them off", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("on");
        const sendTest = vi.spyOn(apiService, "sendPushTest").mockResolvedValue({ success: true, data: { sent: 1 } });
        render(<PushNotificationsCard />);

        await userEvent.click(await screen.findByRole("button", { name: /enviar prueba/i }));
        expect(sendTest).toHaveBeenCalled();

        await userEvent.click(screen.getByRole("button", { name: /desactivar/i }));
        expect(push.disablePush).toHaveBeenCalled();
        expect(await screen.findByRole("button", { name: /activar notificaciones/i })).toBeTruthy();
    });

    it("explains how to unblock them", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("denied");
        render(<PushNotificationsCard />);

        expect(await screen.findByText(/bloqueaste las notificaciones/i)).toBeTruthy();
        expect(screen.queryByRole("button")).toBeNull();
    });

    it("tells iPhone users to install the app first", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("unsupported");
        render(<PushNotificationsCard />);

        expect(await screen.findByText(/pantalla de inicio/i)).toBeTruthy();
    });

    it("shows nothing while the server has push turned off", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("unavailable");
        const { container } = render(<PushNotificationsCard />);

        await vi.waitFor(() => expect(push.getPushState).toHaveBeenCalled());
        expect(container.textContent).toBe("");
    });
});
