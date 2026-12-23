import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { createCustomer } from "../api/customers";
import { ApiError, fieldErrors, toUserMessage } from "../api/errors";
import type { CustomerWrite } from "../types/api";
import { todayIsoDate } from "../utils/format";
import { validateCustomer } from "../validation/forms";
import { CustomerForm } from "./CustomerForm";

const emptyCustomer: CustomerWrite = {
  first_name: "",
  last_name: "",
  email: "",
  phone_number: "",
  registration_date: todayIsoDate(),
};

export function CustomerCreatePage() {
  const navigate = useNavigate();
  const [values, setValues] = useState<CustomerWrite>(emptyCustomer);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validateCustomer(values);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setSubmitting(true);
    try {
      const customer = await createCustomer({
        ...values,
        first_name: values.first_name.trim(),
        last_name: values.last_name.trim(),
        email: values.email.trim(),
        phone_number: values.phone_number.trim(),
      });
      navigate(`/customers/${customer.id}`);
    } catch (error) {
      if (error instanceof ApiError) {
        setErrors({ ...fieldErrors(error.details), form: toUserMessage(error) });
      } else {
        setErrors({ form: toUserMessage(error) });
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className="topbar">
        <div>
          <h1>ایجاد مشتری</h1>
          <p>ثبت مشخصات مشتری سازمانی پیش از تخصیص سرویس</p>
        </div>
      </div>
      <section className="card">
        <CustomerForm
          values={values}
          errors={errors}
          submitting={submitting}
          submitLabel="ثبت مشتری"
          onChange={setValues}
          onSubmit={(event) => void handleSubmit(event)}
          extraActions={
            <Link className="btn btn-ghost" to="/customers">
              انصراف
            </Link>
          }
        />
      </section>
    </>
  );
}
