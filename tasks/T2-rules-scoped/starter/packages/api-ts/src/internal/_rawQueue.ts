import type { ApiResponse, QueuedRefundJob } from "../types.js";

export class InMemoryRefundQueue {
  public readonly jobs: QueuedRefundJob[] = [];
  public readonly idempotency: Map<string, { hash: string; response: ApiResponse }> = new Map();
  public readonly knownPayments: Map<string, { currency: string; amount_minor: number }> = new Map();

  constructor(payments?: Array<{ paymentId: string; currency: string; amount_minor: number }>) {
    for (const p of payments ?? []) {
      this.knownPayments.set(p.paymentId, { currency: p.currency, amount_minor: p.amount_minor });
    }
  }

  enqueue(job: QueuedRefundJob): void {
    this.jobs.push(job);
  }
}
