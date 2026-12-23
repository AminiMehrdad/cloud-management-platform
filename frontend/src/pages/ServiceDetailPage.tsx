import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, fieldErrors, toUserMessage } from "../api/errors";
import { changeServiceStatus, getService, listStatusHistory } from "../api/services";
import { useAuth } from "../auth/useAuth";
import { PageState } from "../components/PageState";
import { StatusBadge } from "../components/StatusBadge";
import type { Service, ServiceStatus, StatusHistoryItem } from "../types/api";
import { formatDate, formatDateTime, statusLabel } from "../utils/format";
import { canWrite } from "../utils/roles";

export function ServiceDetailPage() {
  const { serviceId } = useParams();
  const { user } = useAuth();
  const id = Number(serviceId);
  const [service, setService] = useState<Service | null>(null);
  const [history, setHistory] = useState<StatusHistoryItem[]>([]);
  const [nextStatus, setNextStatus] = useState<ServiceStatus>("suspended");
  const [reason, setReason] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [servicePayload, historyPayload] = await Promise.all([
          getService(id),
          listStatusHistory(id, { page_size: 50 }),
        ]);
        if (!cancelled) {
          setService(servicePayload);
          setHistory(historyPayload.results);
          setNextStatus(servicePayload.status === "active" ? "suspended" : "active");
        }
      } catch (err) {
        if (!cancelled) {
          setError(toUserMessage(err));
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

  async function handleStatusChange(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (reason.length > 500) {
      setFormError("دلیل حداکثر ۵۰۰ نویسه است.");
      return;
    }
    setSubmitting(true);
    setFormError(null);
    try {
      const updated = await changeServiceStatus(id, nextStatus, reason.trim());
      setService(updated);
      setReason("");
      const historyPayload = await listStatusHistory(id, { page_size: 50 });
      setHistory(historyPayload.results);
    } catch (err) {
      if (err instanceof ApiError) {
        const details = fieldErrors(err.details);
        setFormError(details.reason || details.status || toUserMessage(err));
      } else {
        setFormError(toUserMessage(err));
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <PageState loading={loading} error={error} />
      {service && !loading && !error ? (
        <>
          <div className="topbar">
            <div>
              <h1>{service.name}</h1>
              <p>
                سرویس {service.id} · مشتری{" "}
                <Link to={`/customers/${service.customer.id}`}>
                  {service.customer.first_name} {service.customer.last_name}
                </Link>
              </p>
            </div>
            <StatusBadge status={service.status} />
          </div>
          <section className="grid-2">
            <article className="card">
              <h2>مشخصات سرویس</h2>
              <div className="meta">
                <div>
                  <span>نوع</span>
                  <strong>{service.service_type.name}</strong>
                </div>
                <div>
                  <span>مشتری</span>
                  <strong>
                    {service.customer.first_name} {service.customer.last_name}
                  </strong>
                </div>
                <div>
                  <span>تاریخ ایجاد</span>
                  <strong>{formatDate(service.creation_date)}</strong>
                </div>
              </div>
            </article>
            {canWrite(user?.role) ? (
              <article className="card">
                <h2>تغییر وضعیت</h2>
                <form className="form" onSubmit={(event) => void handleStatusChange(event)}>
                  <label>
                    وضعیت جدید
                    <select
                      value={nextStatus}
                      onChange={(event) => setNextStatus(event.target.value as ServiceStatus)}
                    >
                      <option value="active">فعال</option>
                      <option value="suspended">تعلیق‌شده</option>
                    </select>
                  </label>
                  <label>
                    دلیل
                    <textarea
                      rows={3}
                      value={reason}
                      onChange={(event) => setReason(event.target.value)}
                    />
                  </label>
                  {formError ? (
                    <p className="state-error" role="alert">
                      {formError}
                    </p>
                  ) : null}
                  <button className="btn btn-primary" type="submit" disabled={submitting}>
                    {submitting ? "در حال ثبت..." : "ثبت تغییر وضعیت"}
                  </button>
                </form>
              </article>
            ) : null}
          </section>
          <section className="card section-gap">
            <h2>تاریخچه وضعیت</h2>
            {history.length === 0 ? (
              <p className="state-message">تاریخچه‌ای ثبت نشده است.</p>
            ) : (
              <div className="timeline">
                {history.map((item) => (
                  <div className="timeline-item" key={item.id}>
                    <span className="dot"></span>
                    <div>
                      <strong>
                        {item.old_status
                          ? `${statusLabel(item.old_status)} → ${statusLabel(item.new_status)}`
                          : `ایجاد سرویس با وضعیت ${statusLabel(item.new_status)}`}
                      </strong>
                      <p>
                        {formatDateTime(item.changed_at)}
                        {item.changed_by ? ` · ${item.changed_by.username}` : ""}
                        {item.reason ? ` · ${item.reason}` : ""}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      ) : null}
    </>
  );
}
