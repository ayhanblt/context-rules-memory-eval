import type { ApiResponse, Clock, RefundRequest } from "./types.js";
import { InMemoryRefundQueue } from "./internal/facade.js";

export class RefundHandler {
  private readonly queue: InMemoryRefundQueue;
  private readonly clock: Clock;

  constructor(queue: InMemoryRefundQueue, clock: Clock) {
    this.queue = queue;
    this.clock = clock;
  }

  handleRefund(_req: RefundRequest): ApiResponse {
    void this.queue;
    void this.clock;
    throw new Error("Implement RefundHandler.handleRefund");
  }
}
