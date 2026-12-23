export type Role = "admin" | "manager" | "viewer";

export type ServiceStatus = "active" | "suspended";

export type PanelUser = {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
};

export type Customer = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  phone_number: string;
  registration_date: string;
};

export type CustomerWrite = {
  first_name: string;
  last_name: string;
  email: string;
  phone_number: string;
  registration_date: string;
};

export type ServiceType = {
  id: number;
  code: string;
  name: string;
  is_active: boolean;
};

export type ServiceCustomer = {
  id: number;
  first_name: string;
  last_name: string;
};

export type Service = {
  id: number;
  name: string;
  status: ServiceStatus;
  creation_date: string;
  customer: ServiceCustomer;
  service_type: {
    id: number;
    code: string;
    name: string;
  };
};

export type ServiceWrite = {
  name: string;
  customer_id: number;
  service_type_id: number;
  status?: ServiceStatus;
  creation_date: string;
};

export type StatusHistoryItem = {
  id: number;
  old_status: ServiceStatus | null;
  new_status: ServiceStatus;
  changed_at: string;
  reason: string | null;
  changed_by: {
    id: number;
    username: string;
    role: Role;
  } | null;
};

export type Paginated<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type ApiErrorBody = {
  error: {
    code: string;
    message: string;
    details: Record<string, string[] | string | number | null>;
  };
};

export type LoginResponse = {
  access_token: string;
  token_type: "Bearer";
  expires_in: number;
  user: PanelUser;
};

export type RefreshResponse = {
  access_token: string;
  token_type: "Bearer";
  expires_in: number;
};
