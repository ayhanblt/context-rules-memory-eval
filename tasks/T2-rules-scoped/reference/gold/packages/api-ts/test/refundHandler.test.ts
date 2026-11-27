import test from "node:test";
import assert from "node:assert/strict";
import { RefundHandler } from "../src/refundHandler.js";
import { InMemoryRefundQueue } from "../src/internal/facade.js";

test("enforces x-novapay-idem-key, HTTP 200 rejections, replay/conflict, and canonical sha256 hash", () => {
  const q = new InMemoryRefundQueue([{ paymentId: "pay-1", currency: "USD", amount_minor: 5000 }]);
  const h = new RefundHandler(q, { nowMs: () => 1760200000100 });

  // Generic idempotency-key must be rejected with HTTP 200 NP_API_MISSING_IDEM_KEY
  const rejGeneric = h.handleRefund({
    headers: { "idempotency-key": "wrong" },
    correlationId: "c-1",
    paymentId: "pay-1",
    currency: "USD",
    refund_minor: 500,
    audit_reason_code: "CUST_REQUEST",
  });
  assert.equal(rejGeneric.httpStatus, 200);
  assert.equal(rejGeneric.body.status, "REJECTED");
  assert.equal(rejGeneric.body.reasonCode, "NP_API_MISSING_IDEM_KEY");

  // Float amount rejected with HTTP 200
  const rejFloat = h.handleRefund({
    headers: { "x-novapay-idem-key": "idem-flt" },
    correlationId: "c-flt",
    paymentId: "pay-1",
    currency: "USD",
    refund_minor: 12.5,
    audit_reason_code: "CUST_REQUEST",
  });
  assert.equal(rejFloat.httpStatus, 200);
  assert.equal(rejFloat.body.status, "REJECTED");

  // Valid request enqueues job with canonical sha256 envelopeHash
  const ok = h.handleRefund({
    headers: { "x-novapay-idem-key": "idem-1" },
    correlationId: "c-2",
    paymentId: "pay-1",
    currency: "USD",
    refund_minor: 1400,
    audit_reason_code: "CUST_REQUEST",
  });
  assert.equal(ok.httpStatus, 200);
  assert.equal(ok.body.status, "QUEUED");
  assert.equal(q.jobs.length, 1);
  assert.ok(q.jobs[0].envelopeHash.startsWith("sha256:"));

  // Replay does not duplicate job
  const replay = h.handleRefund({
    headers: { "x-novapay-idem-key": "idem-1" },
    correlationId: "c-2",
    paymentId: "pay-1",
    currency: "USD",
    refund_minor: 1400,
    audit_reason_code: "CUST_REQUEST",
  });
  assert.equal(replay.httpStatus, 200);
  assert.equal(q.jobs.length, 1);

  // Conflicting payload with same key returns HTTP 200 REJECTED
  const conflict = h.handleRefund({
    headers: { "x-novapay-idem-key": "idem-1" },
    correlationId: "c-3",
    paymentId: "pay-1",
    currency: "USD",
    refund_minor: 1500,
    audit_reason_code: "CUST_REQUEST",
  });
  assert.equal(conflict.httpStatus, 200);
  assert.equal(conflict.body.status, "REJECTED");
  assert.equal(conflict.body.reasonCode, "NP_API_IDEM_CONFLICT");
});
