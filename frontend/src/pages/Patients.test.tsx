import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Patient } from "../api";
import { usePatientContext } from "../patient";
import Patients from "./Patients";

vi.mock("../patient", () => ({ usePatientContext: vi.fn() }));
vi.mock("../useLogout", () => ({ useLogout: () => vi.fn() }));
vi.mock("../components/NotificationsSettings", () => ({ default: () => null }));

function patient(id: number, name: string, password_rejected = false): Patient {
    return { id, name, id_paciente: null, docid: `3000000${id}`, password_rejected, updated_at: null };
}

function renderWith(patients: Patient[]) {
    vi.mocked(usePatientContext).mockReturnValue({
        status: "ready",
        patients,
        selectedPatient: null,
        selectPatient: vi.fn(),
        reloadPatients: vi.fn(async () => undefined),
    } as ReturnType<typeof usePatientContext>);
    render(
        <MemoryRouter>
            <Patients />
        </MemoryRouter>,
    );
}

describe("Patients", () => {
    afterEach(() => {
        cleanup();
        vi.clearAllMocks();
    });

    it("warns about the patient whose Allende password was rejected", () => {
        renderWith([patient(1, "PEREZ JUAN"), patient(2, "GOMEZ ANA", true)]);

        const notice = screen.getByRole("alert");
        expect(notice.textContent).toContain("Contraseña incorrecta");
        expect(notice.textContent).toContain("Gomez Ana");
        expect(notice.textContent).not.toContain("Perez Juan");
    });

    it("marks the patient's row", () => {
        renderWith([patient(1, "PEREZ JUAN"), patient(2, "GOMEZ ANA", true)]);

        const rows = screen.getAllByRole("listitem");
        expect(within(rows[1]).getByText("Contraseña incorrecta")).toBeTruthy();
        expect(within(rows[0]).queryByText("Contraseña incorrecta")).toBeNull();
    });

    it("opens the patient's form to enter the new password", async () => {
        renderWith([patient(2, "GOMEZ ANA", true)]);

        await userEvent.click(screen.getByRole("button", { name: "Actualizar contraseña" }));

        const form = screen.getByRole("dialog", { name: "Gomez Ana" });
        expect(form.textContent).toContain("El Allende rechazó la contraseña guardada");
        expect(within(form).getByLabelText("Contraseña")).toBeTruthy();
    });

    it("says nothing while every password works", () => {
        renderWith([patient(1, "PEREZ JUAN")]);

        expect(screen.queryByRole("alert")).toBeNull();
        expect(screen.queryByText("Contraseña incorrecta")).toBeNull();
    });
});
