import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { listCustomers } from "../api/customers";
import { ApiError, fieldErrors, toUserMessage } from "../api/errors";
import { createService, listServiceTypes } from "../api/services";
import { PageState } from "../components/PageState";
import type { Customer, ServiceStatus, ServiceType, ServiceWrite } from "../types/api";
import { todayIsoDate } from "../utils/format";
import { validateService } from "../validation/forms";

export function ServiceCreatePage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const presetCustomerId = Number(searchParams.get("customer_id") || 0);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [serviceTypes, setServiceTypes] = useState<ServiceType[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [values, setValues] = useState<ServiceWrite>({
    name: "",
    customer_id: presetCustomerId,
    service_type_id: 0,
    status: "active",
    creation_date: todayIsoDate(),
  });

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const [customerPayload, typePayload] = await Promise.all([
          listCustomers({ page_size: 50, ordering: "last_name" }),
          listServiceTypes(),
        ]);
        if (!cancelled) {
          setCustomers(customerPayload.results);
          setServiceTypes(typePayload.results);
          setValues((current) => ({
            ...current,
            service_type_id: current.service_type_id || typePayload.results[0]?.id || 0,
          }));
        }
      } catch (error) {
        if (!cancelled) {
          setLoadError(toUserMessage(error));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validateService(values);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setSubmitting(true);
    try {
      const service = await createService({
        ...values,
        name: values.name.trim(),
      });
      navigate(`/services/${service.id}`);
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
          <h1>ایجاد سرویس</h1>
          <p>تخصیص سرویس ابری به یک مشتری موجود</p>
        </div>
      </div>
      <PageState loading={loading} error={loadError} />
      {!loading && !loadError ? (
        <section className="card">
          <form className="form" onSubmit={(event) => void handleSubmit(event)} noValidate>
            <label>
              نام سرویس
              <input
                type="text"
                value={values.name}
                onChange={(event) => setValues({ ...values, name: event.target.value })}
              />
              {errors.name ? <span className="field-error">{errors.name}</span> : null}
            </label>
            <label>
              مشتری
              <select
                value={values.customer_id || ""}
                onChange={(event) =>
                  setValues({ ...values, customer_id: Number(event.target.value) })
                }
              >
                <option value="">انتخاب مشتری</option>
                {customers.map((customer) => (
                  <option key={customer.id} value={customer.id}>
                    {customer.first_name} {customer.last_name} · {customer.id}
                  </option>
                ))}
              </select>
              {errors.customer_id ? <span className="field-error">{errors.customer_id}</span> : null}
            </label>
            <label>
              نوع سرویس
              <select
                value={values.service_type_id || ""}
                onChange={(event) =>
                  setValues({ ...values, service_type_id: Number(event.target.value) })
                }
              >
                <option value="">انتخاب نوع سرویس</option>
                {serviceTypes.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
              {errors.service_type_id ? (
                <span className="field-error">{errors.service_type_id}</span>
              ) : null}
            </label>
            <label>
              وضعیت اولیه
              <select
                value={values.status}
                onChange={(event) =>
                  setValues({ ...values, status: event.target.value as ServiceStatus })
                }
              >
                <option value="active">فعال</option>
                <option value="suspended">تعلیق‌شده</option>
              </select>
            </label>
            <label>
              تاریخ ایجاد
              <input
                type="date"
                value={values.creation_date}
                onChange={(event) => setValues({ ...values, creation_date: event.target.value })}
              />
              {errors.creation_date ? (
                <span className="field-error">{errors.creation_date}</span>
              ) : null}
            </label>
            {errors.form ? (
              <p className="state-error" role="alert">
                {errors.form}
              </p>
            ) : null}
            <div className="actions">
              <button className="btn btn-primary" type="submit" disabled={submitting}>
                {submitting ? "در حال ثبت..." : "ثبت سرویس"}
              </button>
              <Link className="btn btn-ghost" to="/services">
                انصراف
              </Link>
            </div>
          </form>
        </section>
      ) : null}
    </>
  );
}
