import type { FormEvent, ReactNode } from "react";
import type { CustomerWrite } from "../types/api";

type CustomerFormProps = {
  values: CustomerWrite;
  errors: Record<string, string>;
  submitting: boolean;
  submitLabel: string;
  onChange: (values: CustomerWrite) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  extraActions?: ReactNode;
};

export function CustomerForm({
  values,
  errors,
  submitting,
  submitLabel,
  onChange,
  onSubmit,
  extraActions,
}: CustomerFormProps) {
  function update<K extends keyof CustomerWrite>(key: K, value: CustomerWrite[K]) {
    onChange({ ...values, [key]: value });
  }

  return (
    <form className="form" onSubmit={onSubmit} noValidate>
      <label>
        نام
        <input
          type="text"
          value={values.first_name}
          onChange={(event) => update("first_name", event.target.value)}
        />
        {errors.first_name ? <span className="field-error">{errors.first_name}</span> : null}
      </label>
      <label>
        نام خانوادگی
        <input
          type="text"
          value={values.last_name}
          onChange={(event) => update("last_name", event.target.value)}
        />
        {errors.last_name ? <span className="field-error">{errors.last_name}</span> : null}
      </label>
      <label>
        ایمیل
        <input
          type="email"
          value={values.email}
          onChange={(event) => update("email", event.target.value)}
        />
        <span className="hint">ایمیل باید یکتا باشد و به حروف کوچک ذخیره می‌شود.</span>
        {errors.email ? <span className="field-error">{errors.email}</span> : null}
      </label>
      <label>
        شماره تلفن
        <input
          type="tel"
          value={values.phone_number}
          onChange={(event) => update("phone_number", event.target.value)}
        />
        {errors.phone_number ? <span className="field-error">{errors.phone_number}</span> : null}
      </label>
      <label>
        تاریخ ثبت
        <input
          type="date"
          value={values.registration_date}
          onChange={(event) => update("registration_date", event.target.value)}
        />
        {errors.registration_date ? (
          <span className="field-error">{errors.registration_date}</span>
        ) : null}
      </label>
      {errors.form ? (
        <p className="state-error" role="alert">
          {errors.form}
        </p>
      ) : null}
      <div className="actions">
        <button className="btn btn-primary" type="submit" disabled={submitting}>
          {submitting ? "در حال ذخیره..." : submitLabel}
        </button>
        {extraActions}
      </div>
    </form>
  );
}
