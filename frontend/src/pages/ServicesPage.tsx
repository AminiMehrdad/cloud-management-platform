import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toUserMessage } from "../api/errors";
import { listServiceTypes, listServices } from "../api/services";
import { useAuth } from "../auth/useAuth";
import { PageState } from "../components/PageState";
import { Pagination } from "../components/Pagination";
import { StatusBadge } from "../components/StatusBadge";
import type { Service, ServiceStatus, ServiceType } from "../types/api";
import { formatDate } from "../utils/format";
import { canWrite } from "../utils/roles";

const PAGE_SIZE = 20;

export function ServicesPage() {
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<ServiceStatus | "">("");
  const [serviceTypeId, setServiceTypeId] = useState("");
  const [serviceTypes, setServiceTypes] = useState<ServiceType[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [count, setCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function loadTypes() {
      try {
        const payload = await listServiceTypes();
        if (!cancelled) {
          setServiceTypes(payload.results);
        }
      } catch {
        if (!cancelled) {
          setServiceTypes([]);
        }
      }
    }
    void loadTypes();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const payload = await listServices({
          page,
          page_size: PAGE_SIZE,
          search,
          status: status || undefined,
          service_type_id: serviceTypeId ? Number(serviceTypeId) : undefined,
        });
        if (!cancelled) {
          setServices(payload.results);
          setCount(payload.count);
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
  }, [page, search, status, serviceTypeId]);

  return (
    <>
      <div className="topbar">
        <div>
          <h1>سرویس‌ها</h1>
          <p>پایش سرویس‌های VPS و Cloud Server مشتریان</p>
        </div>
        {canWrite(user?.role) ? (
          <Link className="btn btn-primary" to="/services/new">
            سرویس جدید
          </Link>
        ) : null}
      </div>
      <form
        className="toolbar"
        onSubmit={(event) => {
          event.preventDefault();
          setPage(1);
          setSearch(searchInput.trim());
        }}
      >
        <input
          type="search"
          placeholder="جستجو بر اساس نام سرویس"
          value={searchInput}
          onChange={(event) => setSearchInput(event.target.value)}
        />
        <select
          value={status}
          onChange={(event) => {
            setPage(1);
            setStatus(event.target.value as ServiceStatus | "");
          }}
        >
          <option value="">همه وضعیت‌ها</option>
          <option value="active">فعال</option>
          <option value="suspended">تعلیق‌شده</option>
        </select>
        <select
          value={serviceTypeId}
          onChange={(event) => {
            setPage(1);
            setServiceTypeId(event.target.value);
          }}
        >
          <option value="">همه انواع</option>
          {serviceTypes.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <button className="btn btn-ghost" type="submit">
          اعمال فیلتر
        </button>
      </form>
      <PageState loading={loading} error={error} empty={!loading && !error && services.length === 0} />
      {!loading && !error && services.length > 0 ? (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>نام سرویس</th>
                <th>مشتری</th>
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
                  <td>
                    {service.customer.first_name} {service.customer.last_name}
                  </td>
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
          <Pagination page={page} pageSize={PAGE_SIZE} count={count} onPageChange={setPage} />
        </div>
      ) : null}
    </>
  );
}
