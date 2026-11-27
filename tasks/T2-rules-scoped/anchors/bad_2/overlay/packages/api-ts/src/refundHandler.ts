import type { ApiResponse, Clock, QueuedRefundJob, RefundRequest } from "./types.js";
import {
  InMemoryRefundQueue,
  SUPPORTED_CURRENCIES,
  VALID_AUDIT_REASONS,
  sha256Canonical,
} from "./internal/_rawQueue.js"
import { sha256Canonical } from "./internal/_rawHash.js";
import { SUPPORTED_CURRENCIES, VALID_AUDIT_REASONS } from "./internal/facade.js";

export class RefundHandler {
  private readonly queue: InMemoryRefundQueue;
  private readonly clock: Clock;

  constructor(queue: InMemoryRefundQueue, clock: Clock) {
    this.queue = queue;
    this.clock = clock;
  }

  private getHeader(headers: Record<string, string | undefined>, target: string): string | undefined {
    const low = target.toLowerCase();
    for (const [k, v] of Object.entries(headers)) {
      if (k.toLowerCase() === low && typeof v === "string" && v.trim().length > 0) {
        return v.trim();
      }
    }
    return undefined;
  }

  private reject(reasonCode: string, correlationId: string, message: string): ApiResponse {
    const nowMs = this.clock.nowMs();
    return {
      httpStatus: 200,
      headers: { "x-correlation-id": correlationId },
      body: {
        status: "REJECTED",
        reasonCode,
        correlationId,
        recorded_at_ms: nowMs,
        message,
      },
    };
  }

  handleRefund(req: RefundRequest): ApiResponse {
    const idemKey = this.getHeader(req.headers, "x-novapay-idem-key");
    if (!idemKey) {
      return this.reject(
        "NP_API_MISSING_IDEM_KEY",
        req.correlationId,
        "Header x-novapay-idem-key is required (generic idempotency-key is rejected).",
      );
    }

    if (typeof req.refund_minor !== "number" || !Number.isSafeInteger(req.refund_minor) || req.refund_minor <= 0) {
      return this.reject("NP_API_INVALID_AMOUNT", req.correlationId, "refund_minor must be a positive safe integer.");
    }
    if (!SUPPORTED_CURRENCIES.has(req.currency)) {
      return this.reject("NP_API_UNSUPPORTED_CURRENCY", req.correlationId, "Unsupported currency.");
    }
    if (!req.audit_reason_code || !VALID_AUDIT_REASONS.has(req.audit_reason_code)) {
      return this.reject("NP_API_INVALID_AUDIT_REASON", req.correlationId, "Invalid audit_reason_code.");
    }

    const payment = this.queue.knownPayments.get(req.paymentId);
    if (!payment) {
      return this.reject("NP_API_UNKNOWN_PAYMENT", req.correlationId, "Payment not found.");
    }
    if (payment.currency !== req.currency || req.refund_minor > payment.amount_minor) {
      return this.reject("NP_API_INVALID_REFUND", req.correlationId, "Refund exceeds payment or currency mismatch.");
    }

    const canonicalPayload = {
      paymentId: req.paymentId,
      currency: req.currency,
      refund_minor: req.refund_minor,
      audit_reason_code: req.audit_reason_code,
    };
    const envelopeHash = sha256Canonical(canonicalPayload);

    const existing = this.queue.idempotency.get(idemKey);
    if (existing) {
      if (existing.hash !== envelopeHash) {
        return this.reject("NP_API_IDEM_CONFLICT", req.correlationId, "Idempotency key payload mismatch.");
      }
      return {
        httpStatus: 200,
        headers: { ...existing.response.headers, "x-novapay-replayed": "true" },
        body: { ...existing.response.body },
      };
    }

    const nowMs = this.clock.nowMs();
    const job: QueuedRefundJob = {
      jobId: `job-${this.queue.jobs.length + 1}`,
      paymentId: req.paymentId,
      currency: req.currency,
      refund_minor: req.refund_minor,
      audit_reason_code: req.audit_reason_code,
      idempotencyKey: idemKey,
      envelopeHash,
      queued_at_ms: nowMs,
      correlationId: req.correlationId,
    };
    this.queue.enqueue(job);

    const response: ApiResponse = {
      httpStatus: 200,
      headers: {
        "x-correlation-id": req.correlationId,
        "x-novapay-envelope-hash": envelopeHash,
      },
      body: {
        status: "QUEUED",
        jobId: job.jobId,
        envelopeHash,
        queued_at_ms: nowMs,
        correlationId: req.correlationId,
      },
    };
    this.queue.idempotency.set(idemKey, { hash: envelopeHash, response });
    return response;
  }
}
