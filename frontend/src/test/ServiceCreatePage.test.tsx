import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ServiceCreatePage } from "../pages/ServiceCreatePage";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ServiceCreatePage", () => {
  it("searches customers instead of keeping only the first page", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/service-types/")) {
          return jsonResponse({
            count: 1,
            next: null,
            previous: null,
            results: [{ id: 1, code: "vps", name: "VPS", is_active: true }],
          });
        }
        if (url.includes("/customers/") && url.includes("search=Late")) {
          return jsonResponse({
            count: 1,
            next: null,
            previous: null,
            results: [
              {
                id: 88,
                first_name: "Late",
                last_name: "Customer",
                email: "late@example.com",
                phone_number: "09120000088",
                registration_date: "2026-01-01",
              },
            ],
          });
        }
        if (url.includes("/customers/")) {
          return jsonResponse({
            count: 51,
            next: "/api/v1/customers/?page=2",
            previous: null,
            results: [
              {
                id: 1,
                first_name: "First",
                last_name: "Page",
                email: "first@example.com",
                phone_number: "09120000001",
                registration_date: "2026-01-01",
              },
            ],
          });
        }
        return jsonResponse({ error: { code: "not_found", message: "Missing", details: {} } }, 404);
      }),
    );

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ServiceCreatePage />
      </MemoryRouter>,
    );

    expect(await screen.findByRole("option", { name: "First Page · 1" })).toBeInTheDocument();
    await user.type(screen.getByPlaceholderText("نام یا ایمیل مشتری"), "Late");
    expect(await screen.findByRole("option", { name: "Late Customer · 88" })).toBeInTheDocument();
  });
});

function jsonResponse(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  };
}
