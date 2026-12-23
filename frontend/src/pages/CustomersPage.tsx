import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listCustomers } from "../api/customers";
import { toUserMessage } from "../api/errors";
import { useAuth } from "../auth/useAuth";
import { PageState } from "../components/PageState";
import { Pagination } from "../components/Pagination";
import type { Customer } from "../types/api";
import { formatDate } from "../utils/format";
import { canWrite } from "../utils/roles";

const PAGE_SIZE = 20;

export function CustomersPage() {
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [emailInput, setEmailInput] = useState("");
  const [ordering, setOrdering] = useState("last_name");
  const [search, setSearch] = useState("");
  const [email, setEmail] = useState("");
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [count, setCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const payload = await listCustomers({
          page,
          page_size: PAGE_SIZE,
          search,
          email,
          ordering,
        });
        if (!cancelled) {
          setCustomers(payload.results);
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
  }, [page, search, email, ordering]);

  return (
    <>
      <div className="topbar">
        <div>
          <h1>مشتری‌ها</h1>
          <p>جستجو، مشاهده و مدیریت مشتریان سازمانی رسپینا</p>
        </div>
        {canWrite(user?.role) ? (
          <Link className="btn btn-primary" to="/customers/new">
            مشتری جدید
          </Link>
        ) : null}
      </div>
      <section className="stats stats-compact">
        <article className="stat">
          <span>کل مشتری‌ها</span>
          <strong>{count}</strong>
        </article>
      </section>
      <form
        className="toolbar"
        onSubmit={(event) => {
          event.preventDefault();
          setPage(1);
          setSearch(searchInput.trim());
          setEmail(emailInput.trim());
        }}
      >
        <input
          type="search"
          placeholder="جستجو بر اساس نام یا ایمیل"
          value={searchInput}
          onChange={(event) => setSearchInput(event.target.value)}
        />
        <input
          type="email"
          placeholder="فیلتر ایمیل دقیق"
          value={emailInput}
          onChange={(event) => setEmailInput(event.target.value)}
        />
        <select
          value={ordering}
          onChange={(event) => {
            setPage(1);
            setOrdering(event.target.value);
          }}
        >
          <option value="last_name">مرتب‌سازی: نام خانوادگی</option>
          <option value="-registration_date">تاریخ ثبت نزولی</option>
          <option value="registration_date">تاریخ ثبت صعودی</option>
          <option value="id">شناسه</option>
        </select>
        <button className="btn btn-ghost" type="submit">
          اعمال فیلتر
        </button>
      </form>
      <PageState loading={loading} error={error} empty={!loading && !error && customers.length === 0} />
      {!loading && !error && customers.length > 0 ? (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>شناسه</th>
                <th>نام</th>
                <th>ایمیل</th>
                <th>تلفن</th>
                <th>تاریخ ثبت</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {customers.map((customer) => (
                <tr key={customer.id}>
                  <td>{customer.id}</td>
                  <td>
                    {customer.first_name} {customer.last_name}
                  </td>
                  <td>{customer.email}</td>
                  <td>{customer.phone_number}</td>
                  <td>{formatDate(customer.registration_date)}</td>
                  <td>
                    <Link to={`/customers/${customer.id}`}>مشاهده</Link>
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
