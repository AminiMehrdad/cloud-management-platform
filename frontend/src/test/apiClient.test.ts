import { afterEach, describe, expect, it, vi } from "vitest";
import { login } from "../api/auth";
import { apiRequest } from "../api/client";
import { clearSession, setAccessToken } from "../api/session";

afterEach(() => {
  clearSession();
  vi.unstubAllGlobals();
  document.cookie = "csrftoken=; Max-Age=0";
});

describe("API client", () => {
  it("sends cookie token delivery on login", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      text: async () =>
        JSON.stringify({
          access_token: "access",
          token_type: "Bearer",
          expires_in: 900,
          user: {
            id: 1,
            username: "manager.one",
            email: "manager.one@example.com",
            first_name: "Mina",
            last_name: "Rahimi",
            role: "manager",
          },
        }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await login("manager.one", "example-password");

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = new Headers(options.headers);
    expect(headers.get("X-Token-Delivery")).toBe("cookie");
    expect(options.credentials).toBe("include");
    expect(JSON.parse(String(options.body))).toEqual({
      username: "manager.one",
      password: "example-password",
    });
  });

  it("refreshes once when a protected request returns 401", async () => {
    setAccessToken("expired");
    document.cookie = "csrftoken=test-csrf";

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/auth/refresh/")) {
        const headers = new Headers(init?.headers);
        expect(headers.get("X-CSRFToken")).toBe("test-csrf");
        expect(headers.get("X-Token-Delivery")).toBe("cookie");
        return {
          ok: true,
          status: 200,
          text: async () =>
            JSON.stringify({
              access_token: "fresh",
              token_type: "Bearer",
              expires_in: 900,
            }),
        };
      }

      const headers = new Headers(init?.headers);
      if (headers.get("Authorization") === "Bearer expired") {
        return {
          ok: false,
          status: 401,
          text: async () =>
            JSON.stringify({
              error: { code: "authentication_failed", message: "Invalid.", details: {} },
            }),
        };
      }

      return {
        ok: true,
        status: 200,
        text: async () => JSON.stringify({ id: 1, username: "manager.one" }),
      };
    });
    vi.stubGlobal("fetch", fetchMock);

    const payload = await apiRequest<{ username: string }>("/v1/auth/me/");
    expect(payload.username).toBe("manager.one");
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });
});
