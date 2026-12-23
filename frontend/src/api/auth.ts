import type { LoginResponse, PanelUser } from "../types/api";
import { apiRequest } from "./client";
import { clearSession, setAccessToken } from "./session";

export async function login(username: string, password: string): Promise<LoginResponse> {
  const payload = await apiRequest<LoginResponse>("/v1/auth/login/", {
    method: "POST",
    auth: false,
    retryOnUnauthorized: false,
    tokenDelivery: true,
    body: { username, password },
  });
  setAccessToken(payload.access_token);
  return payload;
}

export async function logout(): Promise<void> {
  try {
    await apiRequest<null>("/v1/auth/logout/", {
      method: "POST",
      tokenDelivery: true,
      csrf: true,
      retryOnUnauthorized: false,
    });
  } finally {
    clearSession();
  }
}

export async function getCurrentUser(): Promise<PanelUser> {
  return apiRequest<PanelUser>("/v1/auth/me/");
}
