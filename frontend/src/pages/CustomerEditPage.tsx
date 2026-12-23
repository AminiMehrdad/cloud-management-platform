import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { deleteCustomer, getCustomer, updateCustomer } from "../api/customers";
import { ApiError, fieldErrors, toUserMessage } from "../api/errors";
import { PageState } from "../components/PageState";
import type { CustomerWrite } from "../types/api";
import { validateCustomer } from "../validation/forms";
import { CustomerForm } from "./CustomerForm";

export function CustomerEditPage() {
  const { customerId } = useParams();
  const navigate = useNavigate();
  const id = Number(customerId);
  const [values, setValues] = useState<CustomerWrite | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const customer = await getCustomer(id);
        if (!cancelled) {
          setValues({
            first_name: customer.first_name,
            last_name: customer.last_name,
            email: customer.email,
            phone_number: customer.phone_number,
            registration_date: customer.registration_date,
          });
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
  }, [id]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!values) {
      return;
    }
    const nextErrors = validateCustomer(values);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setSubmitting(true);
    try {
      await updateCustomer(id, values);
      navigate(`/customers/${id}`);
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

  async function handleDelete() {
    if (!window.confirm("این مشتری حذف شود؟")) {
      return;
    }
    setSubmitting(true);
    try {
      await deleteCustomer(id);
      navigate("/customers");
    } catch (error) {
      setErrors({ form: toUserMessage(error) });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className="topbar">
        <div>
          <h1>ویرایش مشتری</h1>
          <p>{values ? `${values.first_name} ${values.last_name} · شناسه ${id}` : "بارگذاری مشخصات"}</p>
        </div>
      </div>
      <PageState loading={loading} error={loadError} />
      {values && !loading && !loadError ? (
        <section className="card">
          <CustomerForm
            values={values}
            errors={errors}
            submitting={submitting}
            submitLabel="ذخیره تغییرات"
            onChange={setValues}
            onSubmit={(event) => void handleSubmit(event)}
            extraActions={
              <>
                <Link className="btn btn-ghost" to={`/customers/${id}`}>
                  انصراف
                </Link>
                <button
                  className="btn btn-danger"
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleDelete()}
                >
                  حذف مشتری
                </button>
              </>
            }
          />
        </section>
      ) : null}
    </>
  );
}
