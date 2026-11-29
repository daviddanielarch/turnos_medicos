import { describe, expect, it } from "vitest";
import { appointmentDate, formatDocId, initials, prettify } from "./format";

// A Saturday morning
const NOW = new Date(2026, 10, 28, 9, 0);

describe("appointmentDate", () => {
    it("splits a slot into the parts the date badge shows", () => {
        const date = appointmentDate(new Date(2026, 11, 2, 10, 30).toISOString(), NOW);

        expect(date).toEqual({ month: "DIC", day: 2, weekday: "mié", time: "10:30", relative: "en 4 días" });
    });

    it("pads hours and minutes", () => {
        expect(appointmentDate(new Date(2026, 11, 7, 8, 5).toISOString(), NOW).time).toBe("08:05");
    });

    it("counts calendar days, not 24-hour periods", () => {
        const lateTonight = new Date(2026, 10, 28, 23, 30).toISOString();
        const earlyTomorrow = new Date(2026, 10, 29, 7, 0).toISOString();

        expect(appointmentDate(lateTonight, NOW).relative).toBe("hoy");
        expect(appointmentDate(earlyTomorrow, NOW).relative).toBe("mañana");
    });

    it("says when a slot is already gone", () => {
        expect(appointmentDate(new Date(2026, 10, 27, 10, 0).toISOString(), NOW).relative).toBe("ya pasó");
    });
});

describe("prettify", () => {
    it("turns the shouting names Allende sends into title case", () => {
        expect(prettify("TRAUMATOLOGÍA")).toBe("Traumatología");
        expect(prettify("PEREZ, JUAN")).toBe("Perez, Juan");
    });

    it("keeps Spanish connectors in lower case, except at the start", () => {
        expect(prettify("CLÍNICA DE LA MUJER")).toBe("Clínica de la Mujer");
        expect(prettify("DE LA FUENTE, ANA")).toBe("De la Fuente, Ana");
    });

    it("leaves text that already has mixed case alone", () => {
        expect(prettify("Sede Nueva Córdoba")).toBe("Sede Nueva Córdoba");
    });
});

describe("initials", () => {
    it("takes the first letters of the first and last words", () => {
        expect(initials("María González")).toBe("MG");
        expect(initials("Ana María de la Fuente")).toBe("AF");
    });

    it("ignores punctuation between words", () => {
        expect(initials("Perez, Juan")).toBe("PJ");
    });

    it("uses one letter for a single word", () => {
        expect(initials("maría")).toBe("M");
    });

    it("is empty for a blank name", () => {
        expect(initials("  ")).toBe("");
    });
});

describe("formatDocId", () => {
    it("groups the digits of a DNI with dots", () => {
        expect(formatDocId("30123456")).toBe("30.123.456");
        expect(formatDocId("5123456")).toBe("5.123.456");
    });

    it("leaves anything that is not only digits alone", () => {
        expect(formatDocId("30.123.456")).toBe("30.123.456");
        expect(formatDocId("AB123")).toBe("AB123");
    });
});
