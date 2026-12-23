import type {
  Paginated,
  Service,
  ServiceStatus,
  ServiceType,
  ServiceWrite,
  StatusHistoryItem,
} from "../types/api";
import { apiRequest } from "./client";

export type ServiceListQuery = {
  page?: number;
  page_size?: number;
  customer_id?: number;
  status?: ServiceStatus;
  service_type_id?: number;
  search?: string;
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

export function listServices(query: ServiceListQuery = {}): Promise<Paginated<Service>> {
  return apiRequest(`/v1/services/${toQuery(query)}`);
}

export function getService(serviceId: number): Promise<Service> {
  return apiRequest(`/v1/services/${serviceId}/`);
}

export function createService(payload: ServiceWrite): Promise<Service> {
  return apiRequest("/v1/services/", { method: "POST", body: payload });
}

export function changeServiceStatus(
  serviceId: number,
  status: ServiceStatus,
  reason?: string,
): Promise<Service> {
  return apiRequest(`/v1/services/${serviceId}/status/`, {
    method: "POST",
    body: { status, reason: reason || undefined },
  });
}

export function listStatusHistory(
  serviceId: number,
  query: { page?: number; page_size?: number } = {},
): Promise<Paginated<StatusHistoryItem>> {
  return apiRequest(`/v1/services/${serviceId}/status-history/${toQuery(query)}`);
}

export function listServiceTypes(): Promise<Paginated<ServiceType>> {
  return apiRequest("/v1/service-types/?page_size=50");
}
