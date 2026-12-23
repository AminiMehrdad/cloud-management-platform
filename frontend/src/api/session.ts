let accessToken: string | null = null;
let refreshPromise: Promise<string> | null = null;

export function getAccessToken(): string | null {
  return accessToken;
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getRefreshPromise(): Promise<string> | null {
  return refreshPromise;
}

export function setRefreshPromise(promise: Promise<string> | null): void {
  refreshPromise = promise;
}

export function clearSession(): void {
  accessToken = null;
  refreshPromise = null;
}

export function getCsrfToken(): string | null {
  const match = document.cookie.match(/(?:^|; )csrftoken=([^;]*)/);
  return match ? decodeURIComponent(match[1]) : null;
}
