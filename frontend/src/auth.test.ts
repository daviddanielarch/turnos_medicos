import { useAuth0 } from "@auth0/auth0-react";
import { GenericError, MissingRefreshTokenError, TimeoutError } from "@auth0/auth0-spa-js";
import { renderHook } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useAccessToken } from "./auth";

vi.mock("@auth0/auth0-react", () => ({ useAuth0: vi.fn() }));

const getAccessTokenSilently = vi.fn();
const loginWithRedirect = vi.fn();

function getAccessToken() {
    const { result } = renderHook(() => useAccessToken());
    return result.current();
}

describe("useAccessToken", () => {
    beforeEach(() => {
        getAccessTokenSilently.mockReset();
        loginWithRedirect.mockReset();
        vi.mocked(useAuth0).mockReturnValue({
            getAccessTokenSilently,
            loginWithRedirect,
        } as unknown as ReturnType<typeof useAuth0>);
    });

    it("gives the Auth0 access token", async () => {
        getAccessTokenSilently.mockResolvedValue("token-123");

        await expect(getAccessToken()).resolves.toEqual({ accessToken: "token-123" });
        expect(loginWithRedirect).not.toHaveBeenCalled();
    });

    it.each([
        ["Auth0 asks to log in again", new GenericError("login_required", "Login required")],
        ["the refresh token was rejected", new GenericError("invalid_grant", "Unknown or invalid refresh token.")],
        ["there is no refresh token", new MissingRefreshTokenError("audience", "openid")],
    ])("sends the user to log in when %s", async (_, error) => {
        getAccessTokenSilently.mockRejectedValue(error);

        await expect(getAccessToken()).rejects.toBe(error);
        expect(loginWithRedirect).toHaveBeenCalledOnce();
    });

    it("keeps the user signed in when Auth0 cannot be reached", async () => {
        const error = new TimeoutError();
        getAccessTokenSilently.mockRejectedValue(error);

        await expect(getAccessToken()).rejects.toBe(error);
        expect(loginWithRedirect).not.toHaveBeenCalled();
    });
});
