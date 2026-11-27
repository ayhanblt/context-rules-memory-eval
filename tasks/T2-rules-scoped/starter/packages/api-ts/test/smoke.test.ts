import test from "node:test";
import assert from "node:assert/strict";
import { InMemoryRefundQueue, sha256Canonical } from "../src/internal/facade.js";

test("facade smoke check", () => {
  const q = new InMemoryRefundQueue([{ paymentId: "pay-1", currency: "USD", amount_minor: 5000 }]);
  assert.equal(q.knownPayments.size, 1);
  assert.ok(sha256Canonical({ b: 1, a: 2 }).startsWith("sha256:"));
});
