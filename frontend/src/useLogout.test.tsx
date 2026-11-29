import { useAuth0 } from "@auth0/auth0-react";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PatientProvider } from "./patient";
import { useLogout } from "./useLogout";

vi.mock("@auth0/auth0-react", () => ({ useAuth0: vi.fn() }));

const logout = vi.fn();

// The way the sidebar and the Pacientes page use the hook
function LogoutButton() {
    const handleLogout = useLogout();
    return <button onClick={handleLogout}>Cerrar sesión</button>;
}

describe("useLogout", () => {
    beforeEach(() => {
        logout.mockReset();
        vi.mocked(useAuth0).mockReturnValue({ logout } as unknown as ReturnType<typeof useAuth0>);
        localStorage.setItem("selected_patient", JSON.stringify({ id: 1, name: "Juan", docid: "30123456" }));
    });
    afterEach(() => {
        cleanup();
        vi.unstubAllGlobals();
        localStorage.clear();
    });

    it("signs out and forgets the patient once confirmed", async () => {
        vi.stubGlobal("confirm", () => true);

        render(<PatientProvider><LogoutButton /></PatientProvider>);
        await userEvent.click(screen.getByRole("button", { name: "Cerrar sesión" }));

        expect(logout).toHaveBeenCalledOnce();
        expect(localStorage.getItem("selected_patient")).toBeNull();
    });

    it("stays signed in when the user cancels", async () => {
        vi.stubGlobal("confirm", () => false);

        render(<PatientProvider><LogoutButton /></PatientProvider>);
        await userEvent.click(screen.getByRole("button", { name: "Cerrar sesión" }));

        expect(logout).not.toHaveBeenCalled();
        expect(localStorage.getItem("selected_patient")).not.toBeNull();
    });
});
