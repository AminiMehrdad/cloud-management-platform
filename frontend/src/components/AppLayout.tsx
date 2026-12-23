import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/useAuth";
import { displayName, roleLabel } from "../utils/roles";

export function AppLayout() {
  const { user, logout } = useAuth();
  const name = user ? displayName(user.first_name, user.last_name, user.username) : "";
  const initial = name.charAt(0) || "ک";

  return (
    <div className="app">
      <aside className="sidebar">
        <img src="/logo.svg" alt="لوگوی رسپینا" />
        <nav className="nav">
          <NavLink to="/customers" className={({ isActive }) => (isActive ? "active" : undefined)}>
            مشتری‌ها
          </NavLink>
          <NavLink to="/services" className={({ isActive }) => (isActive ? "active" : undefined)}>
            سرویس‌ها
          </NavLink>
        </nav>
        <div className="sidebar-foot">
          نقش فعلی: {user ? roleLabel(user.role) : "-"}
          <br />
          <button className="btn btn-ghost sidebar-logout" type="button" onClick={() => void logout()}>
            خروج
          </button>
        </div>
      </aside>
      <main className="main">
        <div className="session-bar">
          <div className="user-chip">
            <span className="avatar">{initial}</span>
            {name}
          </div>
        </div>
        <Outlet />
      </main>
    </div>
  );
}
