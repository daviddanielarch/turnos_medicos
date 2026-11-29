import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import apiService from "./api";

const fetchMock = vi.fn();

function respondWith(status: number, body: unknown) {
    fetchMock.mockResolvedValueOnce(
        new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }),
    );
}

describe("apiService", () => {
    beforeEach(() => {
        vi.stubGlobal("fetch", fetchMock);
        apiService.setCredentialsGetter(async () => ({ accessToken: "token-123" }));
    });

    afterEach(() => {
        fetchMock.mockReset();
        vi.unstubAllGlobals();
    });

    it("sends the Auth0 access token and the patient as a query param", async () => {
        respondWith(200, { appointments: [] });

        const response = await apiService.getFindAppointments(7);

        expect(response).toEqual({ success: true, data: { appointments: [] } });
        const [url, init] = fetchMock.mock.calls[0];
        expect(url).toBe("http://localhost:8000/api/find-appointments/?patient_id=7");
        expect(init.headers.Authorization).toBe("Bearer token-123");
    });

    it("sends changes as a JSON body", async () => {
        respondWith(200, { success: true });

        await apiService.updateFindAppointment(3, { desired_timeframe: "1 week" });

        const [url, init] = fetchMock.mock.calls[0];
        expect(url).toBe("http://localhost:8000/api/find-appointments/");
        expect(init.method).toBe("PATCH");
        expect(JSON.parse(init.body)).toEqual({ appointment_id: 3, desired_timeframe: "1 week" });
    });

    it("reports the backend's error message when the request fails", async () => {
        respondWith(404, { success: false, error: "Patient not found" });

        const response = await apiService.getPatients();

        expect(response).toEqual({ success: false, error: "Patient not found" });
    });

    it("still calls the API without a token when Auth0 cannot provide one", async () => {
        apiService.setCredentialsGetter(async () => {
            throw new Error("login_required");
        });
        respondWith(200, { patients: [] });

        await apiService.getPatients();

        const [, init] = fetchMock.mock.calls[0];
        expect(init.headers.Authorization).toBeUndefined();
    });

    it("reports network failures instead of throwing", async () => {
        fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));

        const response = await apiService.getPatients();

        expect(response).toEqual({ success: false, error: "Failed to fetch" });
    });
});
