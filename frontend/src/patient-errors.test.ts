import { describe, expect, it } from "vitest";
import { patientErrorMessage } from "./patient-errors";

describe("patientErrorMessage", () => {
    it("says in Spanish that the credential checks ran out", () => {
        expect(patientErrorMessage("Too many credential checks", "Error")).toBe(
            "Probaste demasiadas veces el DNI y la contraseña. Volvé a intentar en una hora.",
        );
    });

    it("says in Spanish that the patient limit was reached", () => {
        expect(patientErrorMessage("Patient limit reached", "Error")).toBe(
            "Llegaste al máximo de 10 pacientes. Borrá uno para agregar otro.",
        );
    });

    it("says in Spanish that the DNI is taken", () => {
        expect(patientErrorMessage("Patient already exists with this document ID", "Error")).toBe(
            "Ya hay un paciente con ese DNI.",
        );
    });

    it("shows other errors as they come, or the fallback when there is none", () => {
        expect(patientErrorMessage("HTTP 500: Internal Server Error", "Error")).toBe("HTTP 500: Internal Server Error");
        expect(patientErrorMessage(undefined, "Error al agregar paciente")).toBe("Error al agregar paciente");
    });
});
