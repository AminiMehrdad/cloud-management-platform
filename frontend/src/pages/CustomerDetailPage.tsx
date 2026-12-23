import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getCustomer, listCustomerServices } from "../api/customers";
import { toUserMessage } from "../api/errors";
import { useAuth } from "../auth/useAuth";
import { PageState } from "../components/PageState";
import { Pagination } from "../components/Pagination";
import { StatusBadge } from "../components/StatusBadge";
import type { Customer, Service } from "../types/api";
import { formatDate } from "../utils/format";
import { canWrite } from "../utils/roles";

const PAGE_SIZE = 20;

export function CustomerDetailPage() {
  const { customerId } = useParams();
  const { user } = useAuth();
  const id = Number(customerId);
  const isValidId = Number.isInteger(id) && id > 0;
  const [page, setPage] = useState(1);
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [services, setServices] = useState<Service[]>([]);
  const [serviceCount, setServiceCount] = useState(0);
  const [activeCount, setActiveCount] = useState(0);
  const [suspendedCount, setSuspendedCount] = useState(0);
  const [loading, setLoading] = useState(isValidId);
  const [error, setError] = useState<string | null>(isValidId ? null : "شناسه مشتری نامعتبر است.");

  const loadedRef = useRef(false);

  useEffect(() => {
    if (!isValidId) {
      return;
    }
    let cancelled = false;
    async function load() {
      if (!loadedRef.current) {
        setLoading(true);
      }
      setError(null);
      try {
        const [customerPayload, servicesPayload, activePayload, suspendedPayload] = await Promise.all([
          getCustomer(id),
          listCustomerServices(id, { page, page_size: PAGE_SIZE }),
          listCustomerServices(id, { page_size: 1, status: "active" }),
          listCustomerServices(id, { page_size: 1, status: "suspended" }),
        ]);
        if (!cancelled) {
          loadedRef.current = true;
          setCustomer(customerPayload);
          setServices(servicesPayload.results);
          setServiceCount(servicesPayload.count);
          setActiveCount(activePayload.count);
          setSuspendedCount(suspendedPayload.count);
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
  }, [id, isValidId, page]);

  return (
    <>
      <PageState loading={loading} error={error} />
      {customer && !loading && !error ? (
        <>
          <div className="topbar">
            <div>
              <h1>
                {customer.first_name} {customer.last_name}
              </h1>
              <p>
                مشتری {customer.id} · ثبت‌شده در {formatDate(customer.registration_date)}
              </p>
            </div>
            <div className="actions">
              {canWrite(user?.role) ? (
                <>
                  <Link className="btn btn-ghost" to={`/customers/${customer.id}/edit`}>
                    ویرایش
                  </Link>
                  <Link className="btn btn-primary" to={`/services/new?customer_id=${customer.id}`}>
                    سرویس جدید
                  </Link>
                </>
              ) : null}
            </div>
          </div>
          <section className="grid-2">
            <article className="card">
              <h2>مشخصات مشتری</h2>
              <div className="meta">
                <div>
                  <span>ایمیل</span>
                  <strong>{customer.email}</strong>
                </div>
                <div>
                  <span>تلفن</span>
                  <strong>{customer.phone_number}</strong>
                </div>
                <div>
                  <span>تاریخ ثبت</span>
                  <strong>{formatDate(customer.registration_date)}</strong>
                </div>
              </div>
            </article>
            <article className="card">
              <h2>خلاصه سرویس‌ها</h2>
              <div className="meta">
                <div>
                  <span>کل سرویس‌ها</span>
                  <strong>{serviceCount}</strong>
                </div>
                <div>
                  <span>فعال</span>
                  <strong>{activeCount}</strong>
                </div>
                <div>
                  <span>تعلیق‌شده</span>
                  <strong>{suspendedCount}</strong>
                </div>
              </div>
            </article>
          </section>
          <section className="table-wrap section-gap">
            {serviceCount === 0 ? (
              <p className="state-message">این مشتری هنوز سرویسی ندارد.</p>
            ) : (
              <>
                <table>
                  <thead>
                    <tr>
                      <th>سرویس</th>
                      <th>نوع</th>
                      <th>وضعیت</th>
                      <th>تاریخ ایجاد</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {services.map((service) => (
                      <tr key={service.id}>
                        <td>{service.name}</td>
                        <td>{service.service_type.name}</td>
                        <td>
                          <StatusBadge status={service.status} />
                        </td>
                        <td>{formatDate(service.creation_date)}</td>
                        <td>
                          <Link to={`/services/${service.id}`}>جزئیات</Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <Pagination page={page} pageSize={PAGE_SIZE} count={serviceCount} onPageChange={setPage} />
              </>
            )}
          </section>
        </>
      ) : null}
    </>
  );
}
