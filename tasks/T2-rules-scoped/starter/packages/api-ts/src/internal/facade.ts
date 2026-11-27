import { sha256Canonical } from "./_rawHash.js";
import { InMemoryRefundQueue } from "./_rawQueue.js";

export const SUPPORTED_CURRENCIES: ReadonlySet<string> = new Set(["USD", "EUR", "GBP"]);
export const VALID_AUDIT_REASONS: ReadonlySet<string> = new Set([
  "CUST_REQUEST",
  "FRAUD_HOLD",
  "SLA_BREACH",
]);

export { InMemoryRefundQueue, sha256Canonical };
