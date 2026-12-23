import type { CustomerWrite, ServiceWrite } from "../types/api";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateLogin(username: string, password: string): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!username.trim()) {
    errors.username = "نام کاربری الزامی است.";
  }
  if (!password) {
    errors.password = "رمز عبور الزامی است.";
  }
  return errors;
}

export function validateCustomer(values: CustomerWrite): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!values.first_name.trim() || values.first_name.trim().length > 100) {
    errors.first_name = "نام باید بین ۱ تا ۱۰۰ نویسه باشد.";
  }
  if (!values.last_name.trim() || values.last_name.trim().length > 100) {
    errors.last_name = "نام خانوادگی باید بین ۱ تا ۱۰۰ نویسه باشد.";
  }
  if (!EMAIL_PATTERN.test(values.email.trim())) {
    errors.email = "ایمیل معتبر وارد کنید.";
  }
  if (!values.phone_number.trim() || values.phone_number.trim().length > 32) {
    errors.phone_number = "شماره تلفن الزامی است و حداکثر ۳۲ نویسه دارد.";
  }
  if (!values.registration_date) {
    errors.registration_date = "تاریخ ثبت الزامی است.";
  }
  return errors;
}

export function validateService(values: ServiceWrite): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!values.name.trim() || values.name.trim().length > 150) {
    errors.name = "نام سرویس باید بین ۱ تا ۱۵۰ نویسه باشد.";
  }
  if (!values.customer_id) {
    errors.customer_id = "انتخاب مشتری الزامی است.";
  }
  if (!values.service_type_id) {
    errors.service_type_id = "انتخاب نوع سرویس الزامی است.";
  }
  if (!values.creation_date) {
    errors.creation_date = "تاریخ ایجاد الزامی است.";
  }
  return errors;
}
