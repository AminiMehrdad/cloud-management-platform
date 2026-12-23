import type { ApiErrorBody } from "../types/api";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, string[] | string | number | null>;

  constructor(
    status: number,
    code: string,
    message: string,
    details: Record<string, string[] | string | number | null> = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function isApiErrorBody(value: unknown): value is ApiErrorBody {
  if (typeof value !== "object" || value === null || !("error" in value)) {
    return false;
  }
  const error = (value as ApiErrorBody).error;
  return typeof error?.code === "string" && typeof error?.message === "string";
}

export function fieldErrors(
  details: Record<string, string[] | string | number | null>,
): Record<string, string> {
  const result: Record<string, string> = {};
  for (const [key, value] of Object.entries(details)) {
    if (Array.isArray(value) && value.length > 0) {
      result[key] = String(value[0]);
    } else if (typeof value === "string") {
      result[key] = value;
    }
  }
  return result;
}

export function toUserMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "authentication_failed") {
      return "نام کاربری یا رمز عبور نادرست است.";
    }
    if (error.code === "permission_denied") {
      return "برای این عملیات دسترسی ندارید.";
    }
    if (error.code === "csrf_failed") {
      return "نشست امنیتی منقضی شده است. دوباره وارد شوید.";
    }
    if (error.code === "not_found") {
      return "مورد درخواستی پیدا نشد.";
    }
    if (error.code === "customer_has_services") {
      return "تا وقتی مشتری سرویس دارد نمی‌توان او را حذف کرد.";
    }
    if (error.code === "conflict") {
      return "این ایمیل قبلاً ثبت شده است.";
    }
    return error.message;
  }
  return "ارتباط با سرور برقرار نشد. دوباره تلاش کنید.";
}
