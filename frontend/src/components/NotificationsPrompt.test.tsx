import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as push from "../push";
import NotificationsPrompt from "./NotificationsPrompt";

vi.mock("../push", () => ({
    getPushState: vi.fn(),
    enablePush: vi.fn(),
    disablePush: vi.fn(),
}));

describe("NotificationsPrompt", () => {
    afterEach(() => {
        cleanup();
        vi.clearAllMocks();
    });

    it("asks to turn notifications on, and goes away once they are", async () => {
        vi.mocked(push.getPushState).mockResolvedValue("off");
        vi.mocked(push.enablePush).mockResolvedValue("on");
        const { container } = render(<NotificationsPrompt />);

        await userEvent.click(await screen.findByRole("button", { name: /activar/i }));

        expect(push.enablePush).toHaveBeenCalled();
        await vi.waitFor(() => expect(container.textContent).toBe(""));
    });

    it.each(["on", "denied", "unsupported", "unavailable"] as const)("stays out of the way when %s", async (state) => {
        vi.mocked(push.getPushState).mockResolvedValue(state);
        const { container } = render(<NotificationsPrompt />);

        await vi.waitFor(() => expect(push.getPushState).toHaveBeenCalled());
        expect(container.textContent).toBe("");
    });
});
