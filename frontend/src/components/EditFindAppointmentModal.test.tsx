import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import apiService, { FindAppointment } from "../api";
import EditFindAppointmentModal from "./EditFindAppointmentModal";

const SEARCH: FindAppointment = {
    id: 7,
    name: "PEREZ JUAN",
    location: "Cerro",
    especialidad: "CARDIOLOGIA",
    enabled: true,
    tipo_de_turno: "CONSULTA",
    desired_timeframe: "anytime",
    doctor_id: 5,
    tipo_de_turno_id: 10,
    id_prestacion: 10,
    id_especialidad: 1,
    id_servicio: 2,
    id_sucursal: 3,
};

function renderModal() {
    const onDeleted = vi.fn();
    render(
        <EditFindAppointmentModal
            appointment={SEARCH}
            patientId={1}
            onClose={vi.fn()}
            onSaved={vi.fn()}
            onDeleted={onDeleted}
        />,
    );
    return { onDeleted };
}

describe("EditFindAppointmentModal", () => {
    beforeEach(() => {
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

    it("deletes the search once the user confirms", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        const remove = vi.spyOn(apiService, "deleteFindAppointment").mockResolvedValue({ success: true, data: {} });
        const { onDeleted } = renderModal();

        await userEvent.click(screen.getByRole("button", { name: "Borrar búsqueda" }));

        expect(window.confirm).toHaveBeenCalled();
        expect(remove).toHaveBeenCalledWith(SEARCH.id);
        expect(onDeleted).toHaveBeenCalled();
    });

    it("keeps the search when the user does not confirm", async () => {
        vi.stubGlobal("confirm", vi.fn(() => false));
        const remove = vi.spyOn(apiService, "deleteFindAppointment");
        const { onDeleted } = renderModal();

        await userEvent.click(screen.getByRole("button", { name: "Borrar búsqueda" }));

        expect(remove).not.toHaveBeenCalled();
        expect(onDeleted).not.toHaveBeenCalled();
    });

    it("explains that a booked appointment has to be cancelled first", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        vi.spyOn(apiService, "deleteFindAppointment").mockResolvedValue({
            success: false,
            error: "Has a booked appointment",
        });
        const { onDeleted } = renderModal();

        await userEvent.click(screen.getByRole("button", { name: "Borrar búsqueda" }));

        expect(onDeleted).not.toHaveBeenCalled();
        expect(window.alert).toHaveBeenCalledWith(expect.stringContaining("cancelá el turno reservado"));
    });
});
