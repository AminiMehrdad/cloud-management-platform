import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../auth/AuthProvider";
import { RequireAuth } from "../auth/RequireAuth";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("RequireAuth", () => {
  it("redirects unauthenticated users to login", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        text: async () =>
          JSON.stringify({
            error: { code: "authentication_failed", message: "Invalid.", details: {} },
          }),
      }),
    );

    render(
      <MemoryRouter initialEntries={["/customers"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<p>صفحه ورود</p>} />
            <Route element={<RequireAuth />}>
              <Route path="/customers" element={<p>فهرست مشتری‌ها</p>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText("صفحه ورود")).toBeInTheDocument();
  });
});
