import { Navigate, Route, Routes, useParams } from "react-router-dom";
import { RequireAuth } from "./auth/RequireAuth";
import { RequireWriter } from "./auth/RequireWriter";
import { AppLayout } from "./components/AppLayout";
import { CustomerCreatePage } from "./pages/CustomerCreatePage";
import { CustomerDetailPage } from "./pages/CustomerDetailPage";
import { CustomerEditPage } from "./pages/CustomerEditPage";
import { CustomersPage } from "./pages/CustomersPage";
import { LoginPage } from "./pages/LoginPage";
import { ServiceCreatePage } from "./pages/ServiceCreatePage";
import { ServiceDetailPage } from "./pages/ServiceDetailPage";
import { ServicesPage } from "./pages/ServicesPage";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route path="/" element={<Navigate to="/customers" replace />} />
          <Route path="/customers" element={<CustomersPage />} />
          <Route path="/customers/:customerId" element={<CustomerDetailRoute />} />
          <Route path="/services" element={<ServicesPage />} />
          <Route path="/services/:serviceId" element={<ServiceDetailPage />} />
          <Route element={<RequireWriter />}>
            <Route path="/customers/new" element={<CustomerCreatePage />} />
            <Route path="/customers/:customerId/edit" element={<CustomerEditPage />} />
            <Route path="/services/new" element={<ServiceCreatePage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/customers" replace />} />
    </Routes>
  );
}

function CustomerDetailRoute() {
  const { customerId } = useParams();
  return <CustomerDetailPage key={customerId} />;
}
