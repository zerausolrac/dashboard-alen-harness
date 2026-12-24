import { vi } from "vitest";
import type { Resource, ResourceStatus } from "@/lib/hooks/useApiResource";

export function res<T>(status: ResourceStatus, data: T | null = null, extra: Partial<Resource<T>> = {}): Resource<T> {
  return { status, data, error: status === "error" ? "Error al consultar BigQuery" : null, refreshing: false, refetch: vi.fn(), ...extra };
}
