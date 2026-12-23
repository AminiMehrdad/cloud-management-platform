import type { Customer, CustomerWrite, Paginated, Service } from "../types/api";
import { apiRequest } from "./client";

export type CustomerListQuery = {
  page?: number;
  page_size?: number;
  search?: string;
  email?: string;
  ordering?: string;
};

function toQuery(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `?${query}` : "";
}

export function listCustomers(query: CustomerListQuery = {}): Promise<Paginated<Customer>> {
  return apiRequest(`/v1/customers/${toQuery(query)}`);
}

export function getCustomer(customerId: number): Promise<Customer> {
  return apiRequest(`/v1/customers/${customerId}/`);
}

export function createCustomer(payload: CustomerWrite): Promise<Customer> {
  return apiRequest("/v1/customers/", { method: "POST", body: payload });
}

export function updateCustomer(
  customerId: number,
  payload: Partial<CustomerWrite>,
): Promise<Customer> {
  return apiRequest(`/v1/customers/${customerId}/`, { method: "PATCH", body: payload });
}

export function deleteCustomer(customerId: number): Promise<null> {
  return apiRequest(`/v1/customers/${customerId}/`, { method: "DELETE" });
}

export function listCustomerServices(
  customerId: number,
  query: { page?: number; page_size?: number; status?: Service["status"] } = {},
): Promise<Paginated<Service>> {
  return apiRequest(`/v1/customers/${customerId}/services/${toQuery(query)}`);
}
