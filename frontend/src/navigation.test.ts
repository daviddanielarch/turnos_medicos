import { describe, expect, it } from "vitest";
import { networkFirstPage } from "./navigation";

const page = (body: string, status = 200) => new Response(body, { status });
const cached = async () => page("cached");
const nothingCached = async () => undefined;

// A network that never answers on its own, only gives up when the request is aborted
const hangingNetwork = (signal: AbortSignal) =>
    new Promise<Response>((_, reject) => signal.addEventListener("abort", () => reject(signal.reason)));

describe("networkFirstPage", () => {
    it("serves the page from the network, so a refresh shows a new deploy at once", async () => {
        const response = await networkFirstPage(async () => page("new deploy"), cached);

        expect(await response.text()).toBe("new deploy");
    });

    it("serves the cached page when offline", async () => {
        const response = await networkFirstPage(() => Promise.reject(new TypeError("Failed to fetch")), cached);

        expect(await response.text()).toBe("cached");
    });

    it("serves the cached page when the server fails", async () => {
        const response = await networkFirstPage(async () => page("Bad Gateway", 502), cached);

        expect(await response.text()).toBe("cached");
    });

    it("serves the cached page when the network takes too long", async () => {
        const response = await networkFirstPage(hangingNetwork, cached, 10);

        expect(await response.text()).toBe("cached");
    });

    it("passes the server's error on when nothing is cached", async () => {
        const response = await networkFirstPage(async () => page("Bad Gateway", 502), nothingCached);

        expect(response.status).toBe(502);
    });

    it("fails like the network when offline and nothing is cached", async () => {
        const response = await networkFirstPage(() => Promise.reject(new TypeError("Failed to fetch")), nothingCached);

        expect(response.type).toBe("error");
    });
});
