import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import apiService, { Patient } from "./api";
import { PatientProvider, usePatientContext } from "./patient";

const MARIA: Patient = { id: 1, name: "María", id_paciente: "1", docid: "30123456", password_rejected: false, updated_at: null };
const JUAN: Patient = { id: 2, name: "Juan", id_paciente: "2", docid: "28456789", password_rejected: false, updated_at: null };

function respondWithPatients(patients: Patient[], selectedId: number | null) {
    return vi
        .spyOn(apiService, "getPatients")
        .mockResolvedValue({ success: true, data: { patients, selected_patient_id: selectedId } });
}

// Shows the context the way the pages read it, with buttons to change it
function Consumer() {
    const { status, patients, selectedPatient, selectPatient, reloadPatients } = usePatientContext();
    return (
        <div>
            <p>estado: {status}</p>
            <p>pacientes: {patients.map((patient) => patient.name).join(", ") || "ninguno"}</p>
            <p>seleccionado: {selectedPatient?.name ?? "ninguno"}</p>
            <button onClick={() => selectPatient(JUAN)}>Elegir Juan</button>
            <button onClick={() => selectPatient(null)}>Elegir ninguno</button>
            <button onClick={() => reloadPatients()}>Recargar</button>
        </div>
    );
}

function renderProvider() {
    render(
        <PatientProvider>
            <Consumer />
        </PatientProvider>,
    );
}

describe("PatientProvider", () => {
    beforeEach(() => {
        vi.stubGlobal("alert", vi.fn());
    });
    afterEach(() => {
        cleanup();
        vi.restoreAllMocks();
        vi.unstubAllGlobals();
    });

    it("loads the patients and the selection kept in the backend", async () => {
        respondWithPatients([MARIA, JUAN], MARIA.id);

        renderProvider();

        expect(await screen.findByText("estado: ready")).toBeTruthy();
        expect(screen.getByText("pacientes: María, Juan")).toBeTruthy();
        expect(screen.getByText("seleccionado: María")).toBeTruthy();
    });

    it("is ready with nothing selected for a new account with no patients", async () => {
        respondWithPatients([], null);

        renderProvider();

        expect(await screen.findByText("estado: ready")).toBeTruthy();
        expect(screen.getByText("pacientes: ninguno")).toBeTruthy();
        expect(screen.getByText("seleccionado: ninguno")).toBeTruthy();
    });

    it("saves a new selection in the backend and shows it right away", async () => {
        respondWithPatients([MARIA, JUAN], MARIA.id);
        const save = vi
            .spyOn(apiService, "selectPatient")
            .mockResolvedValue({ success: true, data: { selected_patient_id: JUAN.id } });
        renderProvider();
        await screen.findByText("seleccionado: María");

        await userEvent.click(screen.getByRole("button", { name: "Elegir Juan" }));

        expect(save).toHaveBeenCalledWith(JUAN.id);
        expect(screen.getByText("seleccionado: Juan")).toBeTruthy();
    });

    it("can select nobody", async () => {
        respondWithPatients([MARIA], MARIA.id);
        const save = vi
            .spyOn(apiService, "selectPatient")
            .mockResolvedValue({ success: true, data: { selected_patient_id: null } });
        renderProvider();
        await screen.findByText("seleccionado: María");

        await userEvent.click(screen.getByRole("button", { name: "Elegir ninguno" }));

        expect(save).toHaveBeenCalledWith(null);
        expect(screen.getByText("seleccionado: ninguno")).toBeTruthy();
    });

    it("goes back to the previous selection when the backend refuses it", async () => {
        respondWithPatients([MARIA, JUAN], MARIA.id);
        vi.spyOn(apiService, "selectPatient").mockResolvedValue({ success: false, error: "boom" });
        renderProvider();
        await screen.findByText("seleccionado: María");

        await userEvent.click(screen.getByRole("button", { name: "Elegir Juan" }));

        expect(await screen.findByText("seleccionado: María")).toBeTruthy();
        expect(window.alert).toHaveBeenCalled();
    });

    it("reports a failed load and recovers on reload", async () => {
        const load = vi.spyOn(apiService, "getPatients").mockResolvedValueOnce({ success: false, error: "boom" });
        renderProvider();
        expect(await screen.findByText("estado: failed")).toBeTruthy();

        load.mockResolvedValueOnce({ success: true, data: { patients: [MARIA], selected_patient_id: MARIA.id } });
        await userEvent.click(screen.getByRole("button", { name: "Recargar" }));

        expect(await screen.findByText("estado: ready")).toBeTruthy();
        expect(screen.getByText("seleccionado: María")).toBeTruthy();
    });
});
