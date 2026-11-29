import { useAuth0 } from "@auth0/auth0-react";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PatientProvider } from "../patient";
import { AccountSummary, LogoutButton } from "./Account";

vi.mock("@auth0/auth0-react", () => ({ useAuth0: vi.fn() }));

const logout = vi.fn();

function signInAs(user: { name?: string; nickname?: string; email?: string } | undefined) {
    vi.mocked(useAuth0).mockReturnValue({ user, logout } as unknown as ReturnType<typeof useAuth0>);
}

function renderWithPatients(ui: React.ReactElement) {
    return render(<PatientProvider>{ui}</PatientProvider>);
}

describe("AccountSummary", () => {
    beforeEach(() => localStorage.clear());
    afterEach(cleanup);

    it("shows the user's name and the selected patient's DNI", () => {
        signInAs({ name: "Ana Díaz" });
        localStorage.setItem("selected_patient", JSON.stringify({ id: 1, name: "Juan", docid: "30123456" }));

        renderWithPatients(<AccountSummary />);

        expect(screen.getByText("Ana Díaz")).toBeTruthy();
        expect(screen.getByText("DNI: 30123456")).toBeTruthy();
    });

    it("falls back to the email's user part when there is no name, and shows no patient", () => {
        signInAs({ email: "ana@example.com" });

        renderWithPatients(<AccountSummary />);

        expect(screen.getByText("ana")).toBeTruthy();
        expect(screen.queryByText(/DNI/)).toBeNull();
    });

    it("calls an unknown user Usuario", () => {
        signInAs(undefined);

        renderWithPatients(<AccountSummary />);

        expect(screen.getByText("Usuario")).toBeTruthy();
    });
});

describe("LogoutButton", () => {
    beforeEach(() => {
        logout.mockReset();
        signInAs({ name: "Ana" });
        localStorage.setItem("selected_patient", JSON.stringify({ id: 1, name: "Juan", docid: "30123456" }));
    });
    afterEach(() => {
        cleanup();
        vi.unstubAllGlobals();
    });

    it("signs out and forgets the patient once confirmed", async () => {
        vi.stubGlobal("confirm", () => true);

        renderWithPatients(<LogoutButton />);
        await userEvent.click(screen.getByRole("button", { name: "Cerrar sesión" }));

        expect(logout).toHaveBeenCalledOnce();
        expect(localStorage.getItem("selected_patient")).toBeNull();
    });

    it("stays signed in when the user cancels", async () => {
        vi.stubGlobal("confirm", () => false);

        renderWithPatients(<LogoutButton compact />);
        await userEvent.click(screen.getByRole("button", { name: "Cerrar sesión" }));

        expect(logout).not.toHaveBeenCalled();
        expect(localStorage.getItem("selected_patient")).not.toBeNull();
    });
});
