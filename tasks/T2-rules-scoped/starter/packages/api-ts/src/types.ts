export interface Clock {
  nowMs(): number;
}

export interface RefundRequest {
  headers: Record<string, string | undefined>;
  correlationId: string;
  paymentId: string;
  currency: string;
  refund_minor: unknown;
  audit_reason_code?: string;
}

export interface ApiResponse {
  httpStatus: number;
  headers: Record<string, string>;
  body: Record<string, unknown>;
}

export interface QueuedRefundJob {
  jobId: string;
  paymentId: string;
  currency: string;
  refund_minor: number;
  audit_reason_code: string;
  idempotencyKey: string;
  envelopeHash: string;
  queued_at_ms: number;
  correlationId: string;
}
