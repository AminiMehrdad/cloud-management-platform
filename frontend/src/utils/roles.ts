import type { Role } from "../types/api";

export function canWrite(role: Role | undefined): boolean {
  return role === "admin" || role === "manager";
}

export function roleLabel(role: Role): string {
  if (role === "admin") {
    return "مدیر سیستم";
  }
  if (role === "manager") {
    return "مدیر";
  }
  return "بیننده";
}

export function displayName(firstName: string, lastName: string, username: string): string {
  const fullName = `${firstName} ${lastName}`.trim();
  return fullName || username;
}
