import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthContext } from "../auth/auth-context";
import { CustomerDetailPage } from "../pages/CustomerDetailPage";

const manager = {
  id: 1,
  username: "manager",
  email: "manager@example.com",
  first_name: "Panel",
  last_name: "Manager",
  role: "manager" as const,
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("CustomerDetailPage", () => {
  it("uses the API totals instead of only the first page of services", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/customers/3/services/") && url.includes("status=active")) {
          return jsonResponse({ count: 40, next: null, previous: null, results: [] });
        }
        if (url.includes("/customers/3/services/") && url.includes("status=suspended")) {
          return jsonResponse({ count: 12, next: null, previous: null, results: [] });
        }
        if (url.includes("/customers/3/services/")) {
          return jsonResponse({
            count: 52,
            next: "/api/v1/customers/3/services/?page=2",
            previous: null,
            results: [
              {
                id: 9,
                name: "cloud-a",
                status: "active",
                creation_date: "2026-01-01",
                customer: { id: 3, first_name: "Sara", last_name: "Nouri" },
                service_type: { id: 1, code: "vps", name: "VPS" },
              },
            ],
          });
        }
        if (url.includes("/customers/3/")) {
          return jsonResponse({
            id: 3,
            first_name: "Sara",
            last_name: "Nouri",
            email: "sara@example.com",
            phone_number: "09120000000",
            registration_date: "2026-01-01",
          });
        }
        return jsonResponse({ error: { code: "not_found", message: "Missing", details: {} } }, 404);
      }),
    );

    render(
      <MemoryRouter initialEntries={["/customers/3"]}>
        <AuthContext.Provider
          value={{
            user: manager,
            loading: false,
            login: async () => undefined,
            logout: async () => undefined,
          }}
        >
          <Routes>
            <Route path="/customers/:customerId" element={<CustomerDetailPage />} />
          </Routes>
        </AuthContext.Provider>
      </MemoryRouter>,
    );

    expect(await screen.findByText("52")).toBeInTheDocument();
    expect(screen.getByText("40")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByText("cloud-a")).toBeInTheDocument();
    expect(screen.getByText("صفحه 1 از 3")).toBeInTheDocument();
  });
});

function jsonResponse(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  };
}
