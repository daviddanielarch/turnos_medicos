import { describe, expect, it, vi } from "vitest";
import { handleNotificationClick, handlePush, PushPayload } from "./push-handlers";

const payload: PushPayload = {
    title: "¡Nuevo turno! - BITAR IVAN JOSE - 02/12/2026 08:45",
    body: "BITAR IVAN JOSE - Traumatología del HOMBRO (CONSULTA)",
    url: "/",
    booking_url: "https://backend.example/api/appointment/book/token/",
};

function fakeWorker(fetchResponse?: Response) {
    return {
        showNotification: vi.fn().mockResolvedValue(undefined),
        fetch: vi.fn().mockResolvedValue(fetchResponse ?? new Response("{}", { status: 200 })),
        openWindow: vi.fn().mockResolvedValue(undefined),
        focusOpenWindow: vi.fn().mockResolvedValue(false),
    };
}

describe("handlePush", () => {
    it("shows the alert with a Reservar button that keeps the booking link", async () => {
        const worker = fakeWorker();

        await handlePush(worker, payload);

        const [title, options] = worker.showNotification.mock.calls[0];
        expect(title).toBe(payload.title);
        expect(options.body).toBe(payload.body);
        expect(options.actions).toEqual([{ action: "reservar", title: "Reservar" }]);
        expect(options.data).toEqual({ url: payload.url, booking_url: payload.booking_url });
    });

    it("uses the color icon and a transparent badge, so Android draws the logo instead of a white square", async () => {
        const worker = fakeWorker();

        await handlePush(worker, payload);

        const [, options] = worker.showNotification.mock.calls[0];
        expect(options.icon).toBe("/icon-192.png");
        expect(options.badge).toBe("/badge-96.png");
    });

    it("has no Reservar button when there is nothing to book", async () => {
        const worker = fakeWorker();

        await handlePush(worker, { ...payload, title: "Turno perdido", booking_url: null });

        expect(worker.showNotification.mock.calls[0][1].actions).toEqual([]);
    });
});

describe("handleNotificationClick", () => {
    it("Reservar books through the link and reports the booking", async () => {
        const worker = fakeWorker(new Response(JSON.stringify({ success: true }), { status: 200 }));

        await handleNotificationClick(worker, "reservar", { url: payload.url, booking_url: payload.booking_url });

        expect(worker.fetch).toHaveBeenCalledWith(payload.booking_url, { method: "POST" });
        const [title, options] = worker.showNotification.mock.calls[0];
        expect(title).toBe("Turno reservado");
        // Turnos, the home screen, lists it under Reservados
        expect(options.body).toBe("Lo vas a ver en Turnos, en Reservados.");
        expect(options.data.url).toBe("/");
        expect(worker.openWindow).not.toHaveBeenCalled();
    });

    it("the booking outcome uses the same transparent badge", async () => {
        const worker = fakeWorker(new Response(JSON.stringify({ success: true }), { status: 200 }));

        await handleNotificationClick(worker, "reservar", { url: payload.url, booking_url: payload.booking_url });

        expect(worker.showNotification.mock.calls[0][1].badge).toBe("/badge-96.png");
    });

    it("Reservar reports why the booking failed", async () => {
        const worker = fakeWorker(
            new Response(JSON.stringify({ success: false, error: "No se pudo obtener el ID del turno" }), {
                status: 400,
            }),
        );

        await handleNotificationClick(worker, "reservar", { url: payload.url, booking_url: payload.booking_url });

        const [title, options] = worker.showNotification.mock.calls[0];
        expect(title).toBe("No se pudo reservar el turno");
        expect(options.body).toContain("No se pudo obtener el ID del turno");
        expect(options.data.url).toBe("/");
    });

    it("Reservar without a connection says so", async () => {
        const worker = fakeWorker();
        worker.fetch.mockRejectedValue(new TypeError("Failed to fetch"));

        await handleNotificationClick(worker, "reservar", { url: payload.url, booking_url: payload.booking_url });

        expect(worker.showNotification.mock.calls[0][0]).toBe("No se pudo reservar el turno");
    });

    it("tapping the alert itself opens the app where it points", async () => {
        const worker = fakeWorker();

        await handleNotificationClick(worker, "", { url: "/", booking_url: null });

        expect(worker.fetch).not.toHaveBeenCalled();
        expect(worker.openWindow).toHaveBeenCalledWith("/");
    });

    it("an app window already open is reused", async () => {
        const worker = fakeWorker();
        worker.focusOpenWindow.mockResolvedValue(true);

        await handleNotificationClick(worker, "", { url: "/", booking_url: null });

        expect(worker.openWindow).not.toHaveBeenCalled();
    });
});
