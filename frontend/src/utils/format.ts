import type { ServiceStatus } from "../types/api";

export function formatDate(value: string): string {
  const date = new Date(`${value}T00:00:00`);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("fa-IR").format(date);
}

export function formatDateTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("fa-IR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function statusLabel(status: ServiceStatus): string {
  return status === "active" ? "فعال" : "تعلیق‌شده";
}

export function todayIsoDate(): string {
  return new Date().toISOString().slice(0, 10);
}
