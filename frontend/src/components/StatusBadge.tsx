import type { ServiceStatus } from "../types/api";
import { statusLabel } from "../utils/format";

export function StatusBadge({ status }: { status: ServiceStatus }) {
  return (
    <span className={status === "active" ? "badge badge-ok" : "badge badge-warn"}>
      {statusLabel(status)}
    </span>
  );
}
