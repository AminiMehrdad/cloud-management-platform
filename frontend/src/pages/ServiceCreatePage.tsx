import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { getCustomer, listCustomers } from "../api/customers";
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
  const selectedCustomerRef = useRef<Customer | null>(null);
  const skipInitialSearch = useRef(true);
  const [customerQuery, setCustomerQuery] = useState("");
  const [customerSearch, setCustomerSearch] = useState("");
  const [serviceTypes, setServiceTypes] = useState<ServiceType[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchingCustomers, setSearchingCustomers] = useState(false);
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
    const timer = window.setTimeout(() => setCustomerSearch(customerQuery.trim()), 300);
    return () => window.clearTimeout(timer);
  }, [customerQuery]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setLoadError(null);
      try {
        const [customerPayload, typePayload, presetCustomer] = await Promise.all([
          listCustomers({ page_size: 50, ordering: "last_name" }),
          listServiceTypes(),
          presetCustomerId > 0 ? getCustomer(presetCustomerId) : Promise.resolve(null),
        ]);
        if (!cancelled) {
          const nextCustomers = [...customerPayload.results];
          if (presetCustomer && !nextCustomers.some((item) => item.id === presetCustomer.id)) {
            nextCustomers.unshift(presetCustomer);
          }
          setCustomers(nextCustomers);
          selectedCustomerRef.current = presetCustomer;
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
  }, [presetCustomerId]);

  useEffect(() => {
    if (loading) {
      return;
    }
    if (customerSearch === "" && skipInitialSearch.current) {
      skipInitialSearch.current = false;
      return;
    }
    skipInitialSearch.current = false;
    let cancelled = false;
    async function searchCustomers() {
      setSearchingCustomers(true);
      try {
        const customerPayload = await listCustomers({
          page_size: 50,
          ordering: "last_name",
          search: customerSearch || undefined,
        });
        if (!cancelled) {
          const keep = selectedCustomerRef.current;
          const nextCustomers = [...customerPayload.results];
          if (keep && !nextCustomers.some((item) => item.id === keep.id)) {
            nextCustomers.unshift(keep);
          }
          setCustomers(nextCustomers);
        }
      } catch (error) {
        if (!cancelled) {
          setLoadError(toUserMessage(error));
        }
      } finally {
        if (!cancelled) {
          setSearchingCustomers(false);
        }
      }
    }
    void searchCustomers();
    return () => {
      cancelled = true;
    };
  }, [customerSearch, loading]);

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
              جستجوی مشتری
              <input
                type="search"
                value={customerQuery}
                onChange={(event) => setCustomerQuery(event.target.value)}
                placeholder="نام یا ایمیل مشتری"
              />
              <span className="hint">
                {searchingCustomers
                  ? "در حال جستجوی مشتری..."
                  : "اگر مشتری در فهرست نیست، نام یا ایمیل او را جستجو کنید."}
              </span>
            </label>
            <label>
              مشتری
              <select
                value={values.customer_id || ""}
                onChange={(event) => {
                  const customerId = Number(event.target.value);
                  setValues({ ...values, customer_id: customerId });
                  selectedCustomerRef.current = customers.find((item) => item.id === customerId) ?? null;
                }}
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
