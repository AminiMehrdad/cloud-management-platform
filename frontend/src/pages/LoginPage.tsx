import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { toUserMessage } from "../api/errors";
import { useAuth } from "../auth/useAuth";

export function LoginPage() {
  const { user, loading, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState<{ username?: string; password?: string; form?: string }>({});
  const [submitting, setSubmitting] = useState(false);

  if (!loading && user) {
    return <Navigate to="/customers" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors: { username?: string; password?: string; form?: string } = {};
    if (!username.trim()) {
      nextErrors.username = "نام کاربری الزامی است.";
    }
    if (!password) {
      nextErrors.password = "رمز عبور الزامی است.";
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setSubmitting(true);
    try {
      await login(username.trim(), password);
      const from = (location.state as { from?: string } | null)?.from;
      navigate(from && from !== "/login" ? from : "/customers", { replace: true });
    } catch (error) {
      setErrors({ form: toUserMessage(error) });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-brand">
        <img src="/logo.svg" alt="لوگوی رسپینا" />
        <div>
          <h1>پنل مدیریت سرویس‌های ابری رسپینا</h1>
          <p>ورود ویژه کارشناسان پشتیبانی و عملیات برای مدیریت مشتری‌ها، سرویس‌ها و وضعیت بهره‌برداری.</p>
        </div>
        <p>داده‌پردازی رسپینا · خدمات ابری سازمانی</p>
      </section>
      <section className="login-panel">
        <form className="login-card form" onSubmit={(event) => void handleSubmit(event)} noValidate>
          <h2>ورود به پنل</h2>
          <p className="lead">نام کاربری و رمز عبور سازمانی خود را وارد کنید.</p>
          <div className="form-field">
            <label htmlFor="login-username">نام کاربری</label>
            <input
              id="login-username"
              type="text"
              name="username"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
            {errors.username ? <span className="field-error">{errors.username}</span> : null}
          </div>
          <div className="form-field">
            <label htmlFor="login-password">رمز عبور</label>
            <div className="password-field">
              <input
                id="login-password"
                type={showPassword ? "text" : "password"}
                name="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
              <button
                className="password-toggle"
                type="button"
                aria-label={showPassword ? "پنهان کردن رمز عبور" : "نمایش رمز عبور"}
                aria-pressed={showPassword}
                onClick={() => setShowPassword((visible) => !visible)}
              >
                {showPassword ? <EyeOffIcon /> : <EyeIcon />}
              </button>
            </div>
            {errors.password ? <span className="field-error">{errors.password}</span> : null}
          </div>
          {errors.form ? (
            <p className="state-error" role="alert">
              {errors.form}
            </p>
          ) : null}
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting ? "در حال ورود..." : "ورود"}
          </button>
        </form>
      </section>
    </main>
  );
}

function EyeIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M2.5 12s3.5-7 9.5-7 9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7Z"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
      />
      <circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

function EyeOffIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M3 3l18 18M9.9 9.9A3 3 0 0 0 12 15a3 3 0 0 0 2.1-.9M6.1 6.6C4 8.1 2.5 12 2.5 12s3.5 7 9.5 7c1.8 0 3.4-.5 4.8-1.3M17.9 17.4C20 15.9 21.5 12 21.5 12s-3.5-7-9.5-7c-1 0-1.9.2-2.8.5"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}
