import { useAuth0 } from "@auth0/auth0-react";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Login from "./Login";

vi.mock("@auth0/auth0-react", () => ({ useAuth0: vi.fn() }));

describe("Login", () => {
    afterEach(cleanup);

    it("shows the app's name", () => {
        vi.mocked(useAuth0).mockReturnValue({ loginWithRedirect: vi.fn() } as unknown as ReturnType<typeof useAuth0>);

        render(<Login />);

        expect(screen.getByText("Se Canceló")).toBeTruthy();
    });
});
