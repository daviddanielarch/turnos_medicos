import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Patient } from "../api";
import EditPatientModal from "./EditPatientModal";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

const patient: Patient = {
    id: 1,
    name: "Juan",
    id_paciente: "123",
    docid: "12345678",
    ntfy_topic: "turnos-juan",
    updated_at: null,
};

function renderModal() {
    render(<EditPatientModal patient={patient} onClose={vi.fn()} onSaved={vi.fn()} />);
    return screen.getByLabelText(/canal de ntfy\.sh/i) as HTMLInputElement;
}

describe("EditPatientModal ntfy channel", () => {
    afterEach(cleanup);

    it("fills in a random UUID channel, a different one each time", async () => {
        const channel = renderModal();
        const generate = screen.getByRole("button", { name: /generar canal aleatorio/i });

        await userEvent.click(generate);
        const first = channel.value;
        await userEvent.click(generate);

        expect(first).toMatch(UUID);
        expect(channel.value).toMatch(UUID);
        expect(channel.value).not.toBe(first);
        // Only filled in: the patient keeps their channel until Guardar
        expect((screen.getByRole("button", { name: "Guardar" }) as HTMLButtonElement).disabled).toBe(false);
    });

    it("links to the ntfy app on Google Play in a new tab", () => {
        renderModal();

        const link = screen.getByRole("link", { name: /descargar ntfy en google play/i });

        expect(link.getAttribute("href")).toBe("https://play.google.com/store/apps/details?id=io.heckel.ntfy");
        expect(link.getAttribute("target")).toBe("_blank");
        expect(link.getAttribute("rel")).toContain("noopener");
    });
});
