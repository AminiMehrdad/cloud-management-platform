import { Navigate, Outlet } from "react-router-dom";
import { canWrite } from "../utils/roles";
import { useAuth } from "./useAuth";

export function RequireWriter() {
  const { user } = useAuth();
  if (!canWrite(user?.role)) {
    return <Navigate to="/customers" replace />;
  }
  return <Outlet />;
}
