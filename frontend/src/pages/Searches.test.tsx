import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import apiService, { FindAppointment, Patient } from "../api";
import { usePatientContext } from "../patient";
import Searches from "./Searches";

vi.mock("../patient", () => ({ usePatientContext: vi.fn() }));

const PATIENT: Patient = {
    id: 1,
    name: "TORRES ANA",
    id_paciente: null,
    docid: "30123456",
    password_rejected: false,
    updated_at: null,
};

function search(id: number, name: string): FindAppointment {
    return {
        id,
        name,
        location: "Cerro",
        especialidad: "CARDIOLOGIA",
        enabled: true,
        tipo_de_turno: "CONSULTA",
        desired_timeframe: "anytime",
        doctor_id: id,
        tipo_de_turno_id: 10,
        id_prestacion: 10,
        id_especialidad: 1,
        id_servicio: 2,
        id_sucursal: 3,
    };
}

const PEREZ = search(7, "PEREZ JUAN");
const GOMEZ = search(8, "GOMEZ ANA");

async function renderSearches() {
    vi.mocked(usePatientContext).mockReturnValue({
        status: "ready",
        patients: [PATIENT],
        selectedPatient: PATIENT,
        selectPatient: vi.fn(),
        reloadPatients: vi.fn(async () => undefined),
    } as ReturnType<typeof usePatientContext>);
    render(
        <MemoryRouter initialEntries={["/searches"]}>
            <Searches />
        </MemoryRouter>,
    );
    await screen.findByText("Perez Juan");
}

function rowOf(title: string) {
    return screen.getAllByRole("listitem").find((row) => row.textContent?.includes(title))!;
}

async function deleteFromMenu(title: string) {
    await userEvent.click(within(rowOf(title)).getByRole("button", { name: `Más acciones para ${title}` }));
    await userEvent.click(screen.getByRole("menuitem", { name: "Borrar búsqueda" }));
}

describe("Searches", () => {
    beforeEach(() => {
        vi.spyOn(apiService, "getFindAppointments").mockResolvedValue({
            success: true,
            data: { appointments: [PEREZ, GOMEZ] },
        });
        vi.spyOn(apiService, "getAppointmentTypes").mockResolvedValue({
            success: true,
            data: { appointment_types: [] },
        });
        vi.stubGlobal("alert", vi.fn());
    });
    afterEach(() => {
        cleanup();
        vi.restoreAllMocks();
        vi.unstubAllGlobals();
    });

    it("deletes a search from its row's menu once the user confirms", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        const remove = vi.spyOn(apiService, "deleteFindAppointment").mockResolvedValue({ success: true, data: {} });
        await renderSearches();

        await deleteFromMenu("Perez Juan");

        expect(window.confirm).toHaveBeenCalledWith(expect.stringContaining("¿Querés borrar esta búsqueda?"));
        expect(remove).toHaveBeenCalledWith(PEREZ.id);
        await waitFor(() => expect(screen.queryByText("Perez Juan")).toBeNull());
        expect(screen.getByText("Gomez Ana")).toBeTruthy();
    });

    it("keeps the search when the user does not confirm", async () => {
        vi.stubGlobal("confirm", vi.fn(() => false));
        const remove = vi.spyOn(apiService, "deleteFindAppointment");
        await renderSearches();

        await deleteFromMenu("Perez Juan");

        expect(remove).not.toHaveBeenCalled();
        expect(screen.getByText("Perez Juan")).toBeTruthy();
    });

    it("explains that a booked appointment has to be cancelled first", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        vi.spyOn(apiService, "deleteFindAppointment").mockResolvedValue({
            success: false,
            error: "Has a booked appointment",
        });
        await renderSearches();

        await deleteFromMenu("Perez Juan");

        await waitFor(() =>
            expect(window.alert).toHaveBeenCalledWith(expect.stringContaining("cancelá el turno reservado")),
        );
        expect(screen.getByText("Perez Juan")).toBeTruthy();
    });

    it("says why the search could not be deleted", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        vi.spyOn(apiService, "deleteFindAppointment").mockResolvedValue({ success: false, error: "Not found" });
        await renderSearches();

        await deleteFromMenu("Perez Juan");

        await waitFor(() => expect(window.alert).toHaveBeenCalledWith(expect.stringContaining("Not found")));
        expect(screen.getByText("Perez Juan")).toBeTruthy();
    });

    it("says the network failed when the delete request throws", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        vi.spyOn(apiService, "deleteFindAppointment").mockRejectedValue(new TypeError("Failed to fetch"));
        vi.spyOn(console, "error").mockImplementation(() => undefined);
        await renderSearches();

        await deleteFromMenu("Perez Juan");

        await waitFor(() =>
            expect(window.alert).toHaveBeenCalledWith(expect.stringContaining("Error de red al borrar la búsqueda")),
        );
        expect(screen.getByText("Perez Juan")).toBeTruthy();
    });

    it("opens the search's edit sheet from its row's menu", async () => {
        await renderSearches();

        await userEvent.click(within(rowOf("Gomez Ana")).getByRole("button", { name: "Más acciones para Gomez Ana" }));
        await userEvent.click(screen.getByRole("menuitem", { name: "Editar" }));

        const sheet = screen.getByRole("dialog", { name: "Editar búsqueda" });
        expect(sheet.textContent).toContain("Gomez Ana");
    });

    it("deletes the search from its edit sheet and closes the sheet", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        const remove = vi.spyOn(apiService, "deleteFindAppointment").mockResolvedValue({ success: true, data: {} });
        await renderSearches();

        await userEvent.click(screen.getByRole("button", { name: "Editar búsqueda: Perez Juan" }));
        const sheet = screen.getByRole("dialog", { name: "Editar búsqueda" });
        await userEvent.click(within(sheet).getByRole("button", { name: "Borrar búsqueda" }));

        expect(remove).toHaveBeenCalledWith(PEREZ.id);
        await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
        expect(screen.queryByText("Perez Juan")).toBeNull();
    });
});
