import type { RefreshResponse } from "../types/api";
import { ApiError, isApiErrorBody } from "./errors";
import {
  clearSession,
  getAccessToken,
  getCsrfToken,
  getRefreshPromise,
  setAccessToken,
  setRefreshPromise,
} from "./session";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");

type RequestOptions = {
  method?: string;
  body?: unknown;
  auth?: boolean;
  retryOnUnauthorized?: boolean;
  tokenDelivery?: boolean;
  csrf?: boolean;
};

function buildUrl(path: string): string {
  return `${API_BASE}${path}`;
}

async function parseBody(response: Response): Promise<unknown> {
  if (response.status === 204) {
    return null;
  }
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return null;
  }
}

function toApiError(status: number, body: unknown): ApiError {
  if (isApiErrorBody(body)) {
    return new ApiError(status, body.error.code, body.error.message, body.error.details ?? {});
  }
  return new ApiError(status, "server_error", "Unexpected API response.");
}

async function refreshAccessToken(): Promise<string> {
  const existing = getRefreshPromise();
  if (existing) {
    return existing;
  }

  const refreshPromise = (async () => {
    const csrfToken = getCsrfToken();
    const headers = new Headers({
      Accept: "application/json",
      "Content-Type": "application/json",
      "X-Token-Delivery": "cookie",
    });
    if (csrfToken) {
      headers.set("X-CSRFToken", csrfToken);
    }

    const response = await fetch(buildUrl("/v1/auth/refresh/"), {
      method: "POST",
      credentials: "include",
      headers,
      body: JSON.stringify({}),
    });
    const body = await parseBody(response);
    if (!response.ok) {
      clearSession();
      throw toApiError(response.status, body);
    }
    const payload = body as RefreshResponse;
    setAccessToken(payload.access_token);
    return payload.access_token;
  })().finally(() => {
    setRefreshPromise(null);
  });

  setRefreshPromise(refreshPromise);
  return refreshPromise;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const {
    method = "GET",
    body,
    auth = true,
    retryOnUnauthorized = true,
    tokenDelivery = false,
    csrf = false,
  } = options;

  const headers = new Headers({
    Accept: "application/json",
  });
  if (body !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  if (tokenDelivery) {
    headers.set("X-Token-Delivery", "cookie");
  }
  if (csrf) {
    const csrfToken = getCsrfToken();
    if (csrfToken) {
      headers.set("X-CSRFToken", csrfToken);
    }
  }
  if (auth) {
    const token = getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }

  const response = await fetch(buildUrl(path), {
    method,
    credentials: "include",
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (response.status === 401 && auth && retryOnUnauthorized) {
    try {
      await refreshAccessToken();
      return apiRequest<T>(path, { ...options, retryOnUnauthorized: false });
    } catch {
      clearSession();
      throw toApiError(response.status, await parseBody(response));
    }
  }

  const parsed = await parseBody(response);
  if (!response.ok) {
    throw toApiError(response.status, parsed);
  }
  return parsed as T;
}

export { refreshAccessToken };
