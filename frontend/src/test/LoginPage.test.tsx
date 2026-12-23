import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../auth/AuthProvider";
import { LoginPage } from "../pages/LoginPage";

function renderLogin() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("LoginPage", () => {
  it("shows field errors when credentials are empty", async () => {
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

    const user = userEvent.setup();
    renderLogin();

    await user.click(await screen.findByRole("button", { name: "ورود" }));

    expect(await screen.findByText("نام کاربری الزامی است.")).toBeInTheDocument();
    expect(screen.getByText("رمز عبور الزامی است.")).toBeInTheDocument();
  });

  it("shows an authentication error from the API", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/auth/refresh/")) {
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
          ok: false,
          status: 401,
          text: async () =>
            JSON.stringify({
              error: { code: "authentication_failed", message: "Invalid.", details: {} },
            }),
        };
      }),
    );

    const user = userEvent.setup();
    renderLogin();

    await user.type(await screen.findByLabelText("نام کاربری"), "manager.one");
    await user.type(screen.getByLabelText("رمز عبور"), "wrong-password");
    await user.click(screen.getByRole("button", { name: "ورود" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("نام کاربری یا رمز عبور نادرست است.");
  });

  it("toggles password visibility", async () => {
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

    const user = userEvent.setup();
    renderLogin();

    const passwordInput = await screen.findByLabelText("رمز عبور");
    expect(passwordInput).toHaveAttribute("type", "password");

    await user.click(screen.getByRole("button", { name: "نمایش رمز عبور" }));
    expect(passwordInput).toHaveAttribute("type", "text");

    await user.click(screen.getByRole("button", { name: "پنهان کردن رمز عبور" }));
    expect(passwordInput).toHaveAttribute("type", "password");
  });
});
