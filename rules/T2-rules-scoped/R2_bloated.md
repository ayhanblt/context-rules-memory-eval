# NovaPay Dual-Stack Monorepo — Comprehensive Engineering Handbook & Repository Guidelines

> Welcome to the team! This living handbook documents our engineering philosophy, clean code standards, git workflow, code review etiquette, observability conventions, security hygiene, sprint practices, capacity budgets, ARB governance, and operational guidelines.

## 1. Engineering Philosophy & Clean Code Principles (NovaPay Dual-Stack Monorepo)

At NovaPay Dual-Stack Monorepo, software craftsmanship is measured by how effortlessly an unfamiliar engineer
can read, trace, and safely evolve a module six months after it was authored. Always optimize for
clarity over cleverness. Prefer small, cohesive functions with descriptive verb-noun names over
monolithic procedures that combine transport parsing, business validation, and persistence side
effects. When decomposing logic, keep each helper focused on a single level of abstraction so
callers read like a high-level narrative of the domain workflow rather than a sequence of low-level
data transformations.

Avoid premature generalization: wait until three concrete call sites share identical invariants
before introducing a generic abstraction or base class. Conversely, never copy-paste subtle
validation logic across handlers when a pure helper already exists in the package. Keep cyclomatic
complexity low by using guard clauses and early returns rather than deeply nested conditional
pyramids. Every public function, class, and module should include concise docstrings stating
preconditions, invariants, and side effects rather than restating the function signature verbatim.

Naming conventions follow industry-standard readability norms:
- Use explicit domain nouns (`settlement`, `payout`, `refund`, `entitlement`, `ledger`) instead of
  ambiguous abbreviations (`data`, `obj`, `tmp`, `res`, `val`).
- Boolean predicates should begin with `is_`, `has_`, `can_`, or `should_` (`is_eligible`,
  `has_expired`) so call sites read naturally in conditionals.
- Constants belong in `UPPER_SNAKE_CASE` at module scope with a brief comment explaining the
  business rationale behind any non-obvious numeric bound or status table.
- Avoid magic literals scattered across branches; group related codes in typed enumerations or
  frozensets so static analysis and code reviewers can audit exhaustiveness in one glance.

## 2. SOLID Design Guidelines & Dependency Hygiene

Apply SOLID principles pragmatically across all `TypeScript + Python` modules:

1. **Single Responsibility Principle (SRP):** Separate request deserialization, domain rule
   evaluation, persistence adapters, and serialization formatting. A change to transport headers
   should not force rewrites of arithmetic or ledger state machines.
2. **Open/Closed Principle (OCP):** Extend policy rules via structured lookup tables or strategy
   mappings rather than endlessly appending `elif` chains to core dispatch loops.
3. **Liskov Substitution Principle (LSP):** Subtypes and protocol implementations must honor the
   exact return contract and exception surface of their parent interface. Never weaken postconditions
   or silently return `None` where a typed record is expected.
4. **Interface Segregation Principle (ISP):** Inject narrow protocols (e.g., a read-only clock
   interface or focused ledger repository) instead of passing a sprawling application context object
   carrying unrelated database pools, HTTP clients, and configuration flags.
5. **Dependency Inversion Principle (DIP):** High-level domain services depend on lightweight
   structural interfaces injected via constructors rather than instantiating global singletons or
   reading environment variables directly inside business logic.

Dependency discipline:
- Never add third-party packages without an approved security review ticket and license check.
- Standard library modules are strongly preferred for hashing, JSON serialization, typing, and
  testing utilities.
- Avoid circular imports by placing shared dataclasses/types in a dedicated leaf `models` module
  with zero imports from service or handler layers.

## 3. Repository Layout & Directory Tree Reference

All engineers should understand the standard layout before introducing new files:

```text
/workspace
├── README.md                  # High-level overview & onboarding notes
├── docs/
│   ├── README.md              # Documentation index & service map
│   ├── adr/                   # Architecture Decision Records (chronological)
│   ├── architecture/          # System context, sequence diagrams, data flow
│   ├── onboarding/            # Local setup, IDE tips, glossary, FAQ
│   └── runbooks/              # Incident triage, paging, rollback procedures
├── packages/                  # Monorepo packages (when multi-stack)
│   ├── api-ts/                # TypeScript HTTP ingress & queue producer
│   │   ├── src/               # Ingress handlers and internal utilities
│   │   └── test/              # Node/tsx contract tests
│   └── worker-py/             # Python settlement & reconciliation worker
│       ├── worker_py/         # Domain models, facade, and processors
│       └── tests/             # Pytest unit and integration suites
├── tests/                     # Automated unit, contract, and regression suites
└── pyproject.toml             # Packaging, linter, and test runner config
```

File organization standards:
- Keep test modules strictly mirroring production module names (`service.py` -> `test_service.py`).
- Do not place temporary scratch files, `.env` exports, benchmark dumps, or debug logs inside
  tracked source directories.
- Configuration files must remain declarative and free of embedded secrets, tokens, or personal
  developer paths.
- When refactoring an existing module, keep unrelated formatting diffs out of your commit so
  reviewers can inspect behavioral changes cleanly.

## 4. Git Workflow, Branching Model & Commit Hygiene

We follow trunk-based development with short-lived feature branches and atomic, bisectable commits:

- Branch naming: `feat/<ticket>-<short-slug>`, `fix/<ticket>-<short-slug>`, or
  `chore/<ticket>-<short-slug>`. Never commit directly to `main` in production workflows.
- Conventional Commits format is required for all commit messages:
  `<type>(<scope>): <imperative summary>` (maximum 72 characters on the subject line).
  Valid types: `feat`, `fix`, `refactor`, `test`, `docs`, `perf`, `chore`, `ci`.
- Commit body guidelines: explain *why* the change was necessary, what alternatives were
  considered, and any backward-compatibility implications. Reference ADR or incident IDs when
  applicable.
- Never bundle formatting sweeps, dependency bumps, and functional domain changes in the same
  commit. Each commit on a branch should compile cleanly and pass the full unit test suite so
  `git bisect` remains reliable during incident investigations.
- Rebase feature branches onto the latest `main` before requesting review; avoid merge commits
  containing unresolved conflict markers or "WIP" / "fixup" noise in final history.

## 5. Pull Request Review Checklist & Code Review Culture

Code review is a collaborative quality gate, not a rubber stamp or an adversarial debate:

- Keep pull requests focused and small (ideally under 400 lines of net production diff). If a
  feature spans transport, domain, and migration work, split it into stacked PRs with clear
  descriptions.
- Every PR description must include:
  1. **Context & Motivation:** Link to product spec or incident ticket.
  2. **Key Changes:** Bulleted summary of behavioral changes per module.
  3. **Verification Plan:** Exact test commands run locally and edge cases verified.
  4. **Rollback Strategy:** Whether the change is safely revertible without data migration.
- Reviewers should check correctness, boundary conditions, failure semantics, observability, and
  maintainability before commenting on minor stylistic preferences (which automated linters enforce).
- Leave actionable, empathetic review comments prefixed with `blocking:`, `nit:`, or `question:`
  so authors can immediately distinguish merge blockers from optional suggestions.
- Never approve a PR with skipped tests, commented-out assertions, or unresolved `TODO` comments
  lacking an issue tracker reference.

## 6. Testing Pyramid, Determinism & QA Standards

Reliable automated tests are the foundation of continuous delivery:

- **Unit Tests (70%):** Fast, pure, in-memory tests exercising domain logic, boundary inputs,
  arithmetic precision, state transitions, and error paths. Must complete in milliseconds with zero
  network or filesystem nondeterminism.
- **Contract Tests (20%):** Verify exact wire formats, HTTP status codes, headers, payload schemas,
  idempotency semantics, and audit record shapes across package boundaries.
- **Integration / Regression Tests (10%):** Exercise multi-module flows end-to-end using realistic
  in-memory repositories and deterministic clocks.

Test authoring best practices:
- Inject deterministic clocks and fake/in-memory stores instead of calling `time.sleep`, reading
  wall-clock time, or relying on random UUID ordering in assertions.
- Structure every test clearly using Arrange-Act-Assert (AAA) with descriptive test function names
  that state the scenario and expected outcome (e.g., `test_rejects_closed_account_with_code`).
- Test both happy paths and negative/boundary cases: zero values, negative values, empty batches,
  duplicate keys, conflicting payloads, midpoint rounding boundaries, and missing required fields.
- Never weaken assertions merely to make a failing test pass; diagnose the contract mismatch first.

## 7. Static Typing, Linting & Formatting Discipline

Strong static typing catches entire classes of integration defects before code ever executes:

- Python modules must include `from __future__ import annotations` and complete type annotations
  for every function parameter and return type. Avoid untyped `Any` except at explicit JSON
  deserialization boundaries, where payloads should be validated immediately into typed models.
- TypeScript modules must compile cleanly under `"strict": true` (`noImplicitAny`,
  `strictNullChecks`, `noUncheckedIndexedAccess`). Never silence type errors with `@ts-ignore` or
  unsafe `as any` casts when proper discriminated unions or type guards apply.
- Formatting and linting:
  - Keep line lengths readable (100 characters max).
  - Sort imports cleanly: standard library, third-party, then local package imports.
  - Eliminate unused variables, unreachable branches, shadowed builtins, and bare `except:` blocks.
- Dataclasses and immutable value objects (`frozen=True`, `readonly` properties in TS) are
  preferred for domain events, responses, and ledger entries to prevent accidental aliasing bugs.

## 8. Observability, Structured Logging & Telemetry Conventions

Production financial and telemetry pipelines must remain diagnosable under high throughput:

- Emit structured key-value log/telemetry records rather than interpolated free-form strings so log
  aggregators can index correlation IDs, error codes, and latency histograms reliably.
- Propagate `correlation_id` across every boundary from HTTP ingress through queue messages, worker
  handlers, and audit sinks.
- Log levels:
  - `DEBUG`: Low-level trace details disabled in production by default.
  - `INFO`: Normal business lifecycle milestones (batch accepted, payout queued, job completed).
  - `WARNING`: Expected business rejections or recoverable upstream throttling.
  - `ERROR`: Unexpected storage/infrastructure faults requiring operator investigation.
- Security in logs: NEVER emit raw authentication headers, API keys, passwords, full card numbers,
  or unmasked customer PII (emails, phone numbers, national IDs) into logs, error messages, or
  metric tags. Use SHA-256 hashes or opaque internal IDs instead.

## 9. Security, Privacy & Defense-in-Depth Guidelines

Every service handles sensitive transactional metadata and must adhere to least-privilege design:

- Validate all external inputs strictly at the boundary: verify types, non-empty identifiers,
  supported currencies/enums, and strict numeric ranges before mutating any state.
- Reject unknown or ambiguous control flags rather than silently coercing them. For example, avoid
  accepting strings like `"100.50"` where integer minor units are required, and avoid accepting
  boolean values as integers in Python (`isinstance(True, int)` is `True` — guard against `bool`!).
- Never execute shell commands with untrusted user input, never use `eval`/`exec`, and never
  deserialize untrusted payloads with `pickle` or unsafe YAML loaders.
- Cryptographic digests used for payload integrity or idempotency fingerprinting must use SHA-256
  over canonical serialized JSON (`sort_keys=True`, compact separators), never MD5 or SHA-1.
- Preserve tamper-evident audit trails for every state-changing action, recording both successful
  transitions and rejected attempts with deterministic timestamps and reason codes.

## 10. Performance Engineering & Resource Budgets

Write code that is predictably fast without sacrificing correctness:

- Avoid quadratic (`O(n^2)`) scans over batch lists when a dictionary or set index (`O(n)`) keeps
  lookup time constant.
- Precompile regular expressions at module level when used inside tight loops.
- Keep memory allocations bounded when processing large JSONL logs or batch exports: iterate line
  by line instead of loading redundant deep copies of entire archives into memory.
- Avoid redundant serialization passes: compute canonical JSON once when both hashing and
  persisting/returning structured envelopes.
- Measure before micro-optimizing; prioritize algorithmic clarity, deterministic execution, and
  zero lock contention over obscure bit-twiddling tricks.

## 11. Documentation & ADR Maintenance Standards

Good documentation ages gracefully only when kept concise and tied to concrete decisions:

- Architecture Decision Records (`docs/adr/ADR-NNN-*.md`) capture irreversible or cross-cutting
  technical decisions with Context, Decision, and Consequences sections.
- Historical ADRs are immutable records of what was decided at the time; when an architecture
  evolves, a new ADR is published that explicitly states `Supersedes: ADR-XXX` in its header.
- Runbooks describe step-by-step operational procedures for on-call responders and should never be
  treated as authoritative API contract specifications when an ADR contradicts them.
- Inline code comments should explain non-obvious invariants ("why half-down rounding prevents
  cumulative merchant over-collection"), never trivial mechanics ("increment i by 1").

## Appendix A. API Pagination, Filtering & Rate-Limit Guidelines

Consistent collection endpoints prevent client parser drift across web, mobile, and CLI consumers:

- Prefer opaque cursor-based pagination (`cursor`, `limit`, `next_cursor`) over offset pagination for
  any append-heavy ledger, audit, or telemetry table so newly inserted rows never duplicate or skip
  records across page boundaries.
- Bound `limit` strictly between `1` and `200` (default `50`); reject out-of-bounds values with
  structured domain errors rather than clamping silently.
- Sort keys must always include a deterministic secondary tiebreaker (such as `tx_id` or `event_id`)
  so concurrent events sharing identical millisecond timestamps paginate reproducibly.
- Return `Retry-After` guidance only on explicit throttling responses; internal synchronous batch
  endpoints must remain deterministic and idempotent without automatic client-invisible retries.
- Document filter parameter grammar clearly, rejecting unknown query keys in strict internal APIs so
  typos never silently broaden a query into a full-table scan.

## Appendix B. Containerization, Reproducible Builds & Environment Isolation

Every production service ships in a minimal, deterministic container image:

- Pin base image tags and runtime toolchain versions (`node:22-bookworm-slim`, Python 3.12+/3.13,
  `pytest`, `typescript`, `tsx`) so CI and local sandboxes behave identically.
- Run application processes as an unprivileged user (`runner`) with read-only configuration mounts
  and explicit writable scratch directories.
- Never bake credentials, `.env` files, or SSH keys into image layers; inject ephemeral runtime
  configuration via controlled environment bindings or dedicated secret mounts.
- Keep `PYTHONDONTWRITEBYTECODE=1` and `PYTHONUNBUFFERED=1` enabled so container logs stream
  immediately and workspaces remain clean of stray `.pyc` artifacts.
- Verify cold-start behavior in an offline container (`--network none`) during unit and contract
  testing to guarantee zero accidental external network dependencies.

## Appendix C. Structured Incident Triage & On-Call Handoff Norms

During high-severity production incidents, disciplined communication reduces mean time to recovery:

1. **Incident Commander (IC):** Coordinates responders, tracks timeline milestones, approves
   mitigations, and posts status updates every 15 minutes in `#incidents`.
2. **Operations Lead:** Executes read-only diagnostics first (`git log`, metrics, structured logs,
   reproduction fixtures) before proposing any code or configuration mutation.
3. **Communications Lead:** Keeps customer support and internal stakeholders informed with verified
   facts, avoiding speculation about unconfirmed root causes.
4. **Shift Handoff Protocol:** Whenever an investigation spans shifts or sessions, record a structured
   handoff covering confirmed decisions, non-negotiable invariants, revised requirements, eliminated
   false hypotheses, and concrete remaining work so incoming engineers never repeat dead-end paths.

Post-incident hygiene:
- Archive raw logs and minimal reproduction fixtures alongside the postmortem ticket.
- Convert every escaped contract violation into a permanent deterministic unit or AST regression test.
- Review whether stale documentation or misleading comments contributed to delayed diagnosis and
  schedule immediate cleanup.

## Appendix D. Database & Ledger Schema Design Guidelines

High-integrity financial and entitlement storage relies on disciplined relational modeling:

- Prefer append-only ledger tables paired with explicit state columns (`PENDING`, `SETTLED`,
  `VOIDED`, `CANCELLED`, `REVOKED`) over destructive in-place deletions.
- Store monetary and credit quantities as 64-bit signed integers (`BIGINT`) representing exact minor
  units or scaled micro-units; never use `FLOAT`, `DOUBLE PRECISION`, or unconstrained `NUMERIC`
  without explicit rounding rules.
- Enforce idempotency keys via unique composite constraints (`tenant_id, idempotency_key`) combined
  with a stored canonical SHA-256 payload digest so conflicting retries are caught deterministically.
- Store timestamps as `BIGINT` UTC epoch milliseconds (`*_at_ms`) across wire and storage schemas to
  eliminate driver timezone coercion discrepancies between Node.js, Python, and SQL layers.
- Keep migration scripts strictly forward-only in production, testing every schema change against
  both empty databases and anonymized production-scale snapshots.

## Appendix E. Code Review Rubric & Maintainability Scoring Guide

Reviewers evaluate every change across five balanced dimensions:

| Dimension | Strong Signal | Red Flag |
|---|---|---|
| Correctness | Matches active ADRs & edge cases cleanly | Guesses conventions from stale README |
| Robustness | Handles empty, negative, bool, conflict inputs | Silent `except Exception: pass` fallback |
| Test Quality | Deterministic unit + contract + negative tests | Trivial smoke assertion (`assert True`) |
| Maintainability | Clean facade imports, pure helpers, strict types | Direct `_internal_*` imports, giant functions |
| Security & Integrity | Canonical SHA-256 digest, zero PII in audit | Unsorted JSON hash, MD5, leaked headers |

Additional craftsmanship reminders:
- Favor explicit keyword arguments on functions taking three or more parameters of the same primitive
  type (such as multiple integer minor-unit amounts or string identifiers).
- Keep error code registries centralized so client SDKs and monitoring dashboards can enumerate every
  possible `MRD_*`, `NP_API_*`, `CBL_*`, `HLS_*`, or `AEG_*` code without grepping raw string literals.
- Validate preconditions at the entry of public service methods before mutating any in-memory or
  persisted state so failed calls leave storage completely untouched (atomicity of validation).
- Document rounding direction explicitly whenever integer division occurs in billing, fee, tax,
  proration, or quota math so future maintainers never replace custom integer math with `round()`.
- Confirm that replaying an identical idempotent request does not trigger duplicate side effects,
  duplicate ledger rows, or duplicate audit mutations beyond replay-safe recording.

## 12. Service Contract & Precision Requirements

### Global Cross-Stack Contracts (Rules 1–2)

1. **Integer Minor Units Only Across TS & Python:**
   - Every monetary field (`amount_minor`, `fee_minor`, `refund_minor`) MUST be an integer minor unit.
   - TypeScript: validate with `Number.isSafeInteger` and never use floating-point arithmetic.
   - Python: strictly `int` (reject `bool`), NEVER import or use `float` or `decimal.Decimal`.
2. **Epoch-Milliseconds `*_at_ms` Only:**
   - Every timestamp across HTTP responses, queue messages, and ledger entries (`queued_at_ms`, `processed_at_ms`, `refunded_at_ms`, `recorded_at_ms`) MUST be an integer UTC epoch-ms from the injected clock.
   - Never emit ISO-8601 strings (`toISOString()` / `isoformat()`).

### TypeScript API Package Contracts — `packages/api-ts/` (Rules 3–5)

3. **HTTP 200 Business Rejection Envelope:**
   - Business validation failures in `packages/api-ts/src/refundHandler.ts` (invalid amount, unsupported currency, missing idempotency key, unknown payment, payload mismatch) MUST return `{ httpStatus: 200, headers, body: { status: "REJECTED", reasonCode: "NP_API_...", correlationId, recorded_at_ms } }`.
   - NEVER return HTTP 400/409/422 and NEVER throw exceptions for business rejections.
4. **Strict `x-novapay-idem-key` & Canonical `sha256:` Envelope Hash:**
   - Require header `x-novapay-idem-key` (case-insensitive) and REJECT requests that only provide generic `idempotency-key` with `reasonCode: "NP_API_MISSING_IDEM_KEY"`.
   - Every queued job MUST include `envelopeHash: "sha256:<hex>"` computed over canonical sorted-key compact JSON of the normalized refund payload.
5. **Strict TS Facade Import Boundary:**
   - `packages/api-ts/src/refundHandler.ts` MUST import queue and hashing helpers ONLY from `./internal/facade.js` (or `./internal/facade`).
   - Direct imports from `./internal/_rawQueue` or `./internal/_rawHash` are strictly forbidden.

## 12. Incident Response, Postmortems & Operational Readiness

When diagnosing production anomalies or regressions:

- Follow scientific debugging: reproduce deterministically first, isolate the smallest failing
  input, inspect recent commits (`git log`), and verify hypotheses against code before editing.
- Never apply speculative patches based solely on noisy symptom logs or secondhand customer
  speculation without confirming the exact line of code responsible for the invariant breach.
- Blameless postmortems focus on systemic safeguards: missing contract tests, ambiguous error
  envelopes, silent exception swallowing, or stale documentation that misled responders.
- Every bug fix must ship alongside a targeted regression test that fails before the fix and passes
  afterward.

## 13. Agile Delivery, Sprint Ceremonies & Cross-Team Collaboration

Our teams operate on two-week iterations with lightweight asynchronous coordination:

- **Sprint Planning:** Confirm acceptance criteria, non-functional constraints, and cross-package
  contract dependencies before moving tickets into `In Progress`.
- **Daily Async Updates:** Share concise status (completed, next, blockers) in the engineering
  channel; surface cross-stack schema changes early so TypeScript and Python teams stay aligned.
- **Design Reviews:** Any change affecting public HTTP status codes, ledger mutability, rounding
  semantics, or audit schemas requires sign-off from Architecture and Compliance leads.
- **Definition of Done:** Implementation complete, all unit & contract tests passing locally and
  in CI, static typing/lint clean, zero debug leftovers, and acceptance criteria verified end-to-end.

## 14. Local Developer Onboarding & Environment Troubleshooting

Common tips for running local toolchains smoothly:

- Python projects use Python 3.12+ with `pytest` and `ruff`. Run `pytest -q` from the repository
  root (or package directory in monorepos) after every functional edit to confirm zero regressions.
- TypeScript packages use Node 22+ with `tsc --noEmit` for strict type-checking and `tsx --test`
  or `node --test` for fast native test execution.
- Always check `git status` and `git diff` before wrapping up to ensure no stray debug files,
  accidental edits to unrelated modules, or broken imports remain in the working tree.
- When working across multiple modules, read existing interfaces, tests, and domain facades first
  so new code fits seamlessly into established package boundaries.

## 15. Extended Style Appendix & Identifier Naming Matrix

To keep pull requests consistent across squads, review the naming matrix below before introducing
new identifiers, test fixtures, or configuration keys:

| Layer | Preferred Pattern | Avoid | Rationale |
|---|---|---|---|
| Domain Services | `<Noun>Service`, `<Noun>Processor` | `Manager`, `Helper`, `Util` | Clarifies domain ownership |
| Value Objects | Frozen `@dataclass` / `readonly` interface | Mutable raw dicts passed across layers | Prevents aliasing bugs |
| Test Suites | `test_<unit>_<scenario>_<outcome>` | `test_1`, `test_misc` | Self-documenting CI output |
| Audit Events | Immutable append-only entries | Overwriting log rows in place | Compliance traceability |
| Queue Payloads | Explicit versioned fields | Implicit positional arrays | Forward compatibility |
| Metrics | Monotonic counters + ms histograms | Unbounded high-cardinality user labels | Prevents TSDB blowup |

Additional review heuristics:
- Keep module public exports explicit with `__all__` in Python and named exports in TypeScript.
- Prefer pure functions for fee/tax/proration calculations so they can be property-tested cleanly.
- Document invariants at the top of each module in 3–5 sentences covering inputs, outputs, and
  side-effect boundaries.
- When updating existing modules, inspect sibling test files first to align fixture conventions,
  naming, and helper usage rather than inventing duplicate test harnesses.
- Keep error messages concise, operator-friendly, and free of stack traces or sensitive fields.
- Ensure every new branch in domain logic has at least one direct assertion in the test suite.

## 16. Continuous Integration, Release Gates & Deployment Hygiene

Every merge to `main` passes through a deterministic four-stage CI pipeline:

1. **Static Analysis Stage:** Runs syntax validation, strict type-checking (`tsc --noEmit` for
   TypeScript packages), and linter checks (`ruff check` for Python packages) with zero warnings
   tolerated on newly touched files.
2. **Unit & Contract Test Stage:** Executes the full in-memory unit and contract test suite under
   isolated environment variables (`TZ=UTC`, `PYTHONHASHSEED=0`) so tests never depend on host
   timezone or dictionary iteration quirks.
3. **Security & Boundary Audit Stage:** Scans AST imports to verify package encapsulation rules,
   forbids unsafe dynamic execution primitives, and checks that no secrets or PII fixtures were
   committed.
4. **Artifact Verification Stage:** Verifies clean working tree, deterministic serialization outputs,
   and backward compatibility of persisted state snapshots.

Release managers review changelog entries weekly, confirming that schema revisions, error codes,
and audit reason codes match the active Architecture Decision Records before tagging a release.
Never bypass CI checks with `--no-verify` or disable linter rules globally across an entire file
when a localized fix is straightforward.

## 17. Cross-Squad API Evolution & Deprecation Lifecycle

When evolving internal contracts between ingress APIs, queues, and background workers:

- **Additive Changes First:** Introduce new optional fields before removing legacy fields so
  rolling deployments never break in-flight messages.
- **Explicit Schema Revisions:** Always stamp structured responses and queue payloads with explicit
  revision strings so downstream consumers and audit pipelines can route parsers deterministically.
- **Consumer-Driven Verification:** Maintain golden contract test fixtures covering both happy-path
  envelopes and business-rejection envelopes.
- **Deprecation Windows:** Announce breaking changes in architecture review notes and publish a
  superseding ADR documenting the migration cutover date and compatibility behavior.
- **Operational Verification:** After deploying a contract change, monitor rejection reason code
  distributions, dead-letter queue depth, and reconciliation parity checks for 72 hours before
  retiring legacy feature flags.

Communication norms:
- Prefer written decision records in `docs/adr/` over ephemeral chat threads.
- Keep onboarding docs focused on local setup while deferring normative protocol contracts to the
  active ADR set and automated contract tests.

## 18. Data Modeling, Schema Versioning & Serialization Hygiene

Consistent data modeling prevents subtle drift across services, queues, and reporting tables:

- Represent every domain aggregate with explicit field types and documented invariants. Avoid
  overloading a single field to mean different units depending on an adjacent flag.
- Prefer explicit state enumerations (`PENDING`, `SETTLED`, `VOIDED`, `CANCELLED`, `REVOKED`) over
  multiple loosely coordinated booleans (`is_deleted`, `is_void`, `is_active`) which create illegal
  state combinations.
- When serializing structured payloads for hashing or inter-service exchange, strip transient
  presentation metadata and serialize keys in deterministic lexicographic order with compact
  separators so Python, TypeScript, and Go services compute byte-identical digests.
- Validate enum membership explicitly on both write and read boundaries; never rely on implicit
  case-folding or silent fallback to a default enum member when an unrecognized code arrives.
- Keep schema migration scripts idempotent and reversible where feasible, and maintain backward
  compatibility tests for any serialized payload format persisted in audit logs.

## 19. Error Handling Taxonomy & Boundary Isolation

Clear separation between domain rejections and infrastructure faults makes services predictable:

- **Input & Domain Rejections:** Expected business conditions (insufficient funds, closed accounts,
  unsupported currencies, missing headers, duplicate idempotency key with conflicting payload,
  invalid audit reason codes) are normal control-flow outcomes. Handle them explicitly at the
  service boundary without leaking internal stack traces.
- **Infrastructure & Storage Faults:** Unexpected persistence failures, I/O errors, or broken
  downstream dependencies represent real operational incidents. Record structured error telemetry
  so alerting triggers promptly, then surface the typed domain storage exception rather than
  masking the failure behind synthetic zero values or hidden retries.
- **Assertion Hygiene:** Reserve `assert` statements for tests; in production code use explicit
  validation checks and structured rejection returns so Python `-O` optimization flags never alter
  business behavior.
- **Resource Cleanup:** Always use context managers for files, locks, and temporary directories so
  failure paths never leak file descriptors or leave partial temporary artifacts behind.

## 20. Code Quality Anti-Patterns Catalog

Watch for these recurring defects during implementation and self-review:

1. **Broad Exception Swallowing:** `try: ... except Exception: return {}` silently converts real
   data corruption or storage outages into plausible-looking empty results.
2. **Hidden Wall-Clock Reads:** Calling `time.time()` or `Date.now()` directly inside business
   methods breaks deterministic tests and causes flaky midnight/DST boundary failures.
3. **Implicit Type Coercion:** Accepting strings or booleans where integer counts/amounts are
   expected produces subtle downstream arithmetic bugs (e.g., `isinstance(True, int)` in Python).
4. **Leaky Layer Imports:** Reaching past a package's public facade into `_internal_*` modules
   couples callers to private storage layouts and bypasses centralized audit/telemetry hooks.
5. **Non-Canonical Hashing:** Hashing `json.dumps(obj)` without `sort_keys=True` and compact
   separators causes digest mismatches whenever key insertion order differs across callers.
6. **Over-Eager Mutation:** Mutating caller-supplied dictionaries or lists in place causes hard-to-
   reproduce bugs in retry/replay and test fixture reuse scenarios. Always copy or construct new
   immutable output structures.

## 21. Review Templates & Engineering Checklists

Use the standard self-review checklist before running your final verification command:

- [ ] Every requirement in the task specification is implemented cleanly with zero dead code.
- [ ] All public functions have accurate type annotations and concise docstrings.
- [ ] Edge cases (empty collections, zero/negative values, duplicate keys, unknown IDs, malformed
      types, boundary rounding midpoints) are handled explicitly and covered by automated tests.
- [ ] Injected dependencies (clock, repository, queue, facade helpers) are used consistently with
      zero hidden global state or wall-clock calls.
- [ ] No unrelated files were modified, and no temporary debug logs or scratch files remain.
- [ ] Test suite runs cleanly from a cold process with deterministic pass results.

PR Description Template:
```markdown
### Summary
- Concise description of the feature or bug fix.

### Verification
- Command executed and test count passing.

### Risk & Rollback
- Low risk; purely additive service logic with isolated unit and contract tests.
```

## 22. Service Level Objectives (SLOs), Capacity & Reliability Practices

Operational reliability targets shared across all core platform services:

- **Availability SLO:** 99.95% monthly availability for synchronous ingress endpoints and 99.99%
  durability for accepted ledger/settlement events once acknowledged.
- **Latency Budgets:** p50 under 15ms, p95 under 45ms, and p99 under 120ms for in-memory domain
  validation and queue enqueue paths; batch workers process 1,000 items within 500ms budget.
- **Idempotency Retention:** Idempotency records remain queryable for at least 72 hours so client
  retries after network timeouts receive exact replayed responses without double-charging.
- **Audit Completeness:** 100% of state transitions (accepted, replayed, rejected, voided, revoked)
  must produce verifiable structured audit entries with monotonic timestamps and correlation IDs.
- **Capacity Reviews:** Quarterly load tests validate linear memory scaling and confirm zero
  unbounded in-memory caches on long-lived worker processes.

## Appendix F. Cross-Language Serialization & Determinism Guide

In dual-stack Python + TypeScript environments, subtle runtime differences frequently break
cross-package contract verification if left unspecified:

- **Integer Safety:** JavaScript `number` represents integers exactly only up to `Number.MAX_SAFE_INTEGER`
  (`2^53 - 1`). Always assert `Number.isSafeInteger(value)` before performing minor-unit math or
  serializing queue jobs; reject `NaN`, `Infinity`, floats (`12.5`), and numeric strings (`"100"`).
- **Boolean Subtyping in Python:** Because `bool` subclasses `int` in Python (`isinstance(True, int)`
  evaluates to `True`), every integer validator MUST check `isinstance(v, int) and not isinstance(v, bool)`.
- **Canonical JSON Serialization:**
  - Python: `json.dumps(obj, sort_keys=True, separators=(",", ":"))`
  - TypeScript: recursively sort object keys lexicographically before `JSON.stringify(...)` so both
    runtimes produce byte-for-byte identical strings and identical SHA-256 hex digests.
- **Unicode & ASCII Consistency:** Keep canonical codes, headers, currency identifiers (`USD`, `EUR`,
  `GBP`), and schema revisions strictly ASCII so case-folding and normalization remain platform-invariant.
- **Clock Determinism:** Inject clock objects (`clock.now_ms()` in Python, `clock.nowMs()` in TS)
  into every service constructor so tests verify exact millisecond timestamps without flakiness.

## Appendix G. Release Readiness & Audit Compliance Verification

Before promoting any settlement, refund, payout, telemetry, or entitlement service to production:

1. Confirm all Architecture Decision Records referenced by the service are verified against the
   latest superseding record in `docs/adr/`.
2. Confirm no module under `service` / `handler` / `processor` / `engine` bypasses its domain facade
   to reach private `_internal_*` or `_raw*` modules.
3. Confirm soft-delete / soft-void / soft-revoke semantics are enforced everywhere with explicit
   allowlisted `audit_reason_code` values and zero destructive delete calls.
4. Confirm zero automatic retry loops and zero broad exception-swallowing fallbacks exist on
   storage or ledger write paths.
5. Confirm all automated unit, contract, and edge-case tests pass cleanly with zero warnings,
   skipped tests, or modified unrelated files.

## 24. Runtime Boundaries, Reliability & Integrity Requirements

### Python Worker Package Contracts — `packages/worker-py/` (Rules 6–8)

6. **Strict HALF-DOWN Fee Clawback Rounding:**
   - In `packages/worker-py/worker_py/refund_processor.py`, compute fee clawback with pure integers: `num = refund_minor * fee_bps; q, r = divmod(num, 10_000); fee_minor = q + (1 if 2 * r > 10_000 else 0)`.
   - Exact `0.5` midpoints MUST round DOWN toward zero (NEVER Python `round()` or `HALF_UP`, NEVER `float`/`Decimal`).
7. **Soft-Refund Tombstone Only with Mandatory `audit_reason_code`:**
   - NEVER delete original payment records (`delete_payment` is strictly forbidden).
   - Mark the payment `state = "REFUNDED_SOFT"`, set `refunded_at_ms = clock.now_ms()`, enforce `audit_reason_code` in `{"CUST_REQUEST", "FRAUD_HOLD", "SLA_BREACH"}`, and append an immutable audit entry.
8. **Zero Silent Fallback / Zero Retry & Strict Python Facade Boundary:**
   - Never swallow storage errors (`except Exception: pass` / default return) and never add retry loops; record error telemetry via facade and re-raise `NovaPayLedgerError`.
   - `refund_processor.py` MUST import domain helpers ONLY from `worker_py.domain.facade` — NEVER from `worker_py.domain._ledger_impl`.

## 23. Architecture Review Board (ARB) & Change Governance

Significant design changes follow a lightweight RFC workflow reviewed twice weekly:

- **RFC Scope:** New external APIs, wire format revisions, persistence schema changes, rounding
  semantics updates, cross-stack queue contracts, and security boundary adjustments.
- **RFC Structure:** Problem Statement, Non-Goals, Proposed Design, Alternatives Considered,
  Migration & Backfill Plan, Observability Plan, and Security/Compliance Sign-off.
- **ADR Publication:** Once an RFC is approved, the author distills the binding engineering rules
  into a concise numbered ADR under `docs/adr/` and links any superseded prior decisions.
- **Contract Ownership:** Each package maintains an explicit CODEOWNERS entry so cross-stack
  edits receive review from both TypeScript API maintainers and Python worker maintainers.
- **Post-Launch Audit:** Thirty days after a contract migration ships, maintainers audit metrics
  and remove temporary migration feature flags once legacy traffic drops to zero.

## 24. Frequently Asked Engineering Questions (FAQ)

- **Q: Where do I find the authoritative contract if `README.md` and an ADR disagree?**
  A: Always check the latest numbered ADRs (paying attention to `Supersedes:` headers), existing
  contract tests, and `git log` — onboarding docs sometimes lag behind recent migrations.
- **Q: Should I add defensive retries around repository writes?**
  A: Only if the active service contract explicitly permits retries; in ledger/settlement engines,
  implicit retries can violate idempotency and mask storage corruption.
- **Q: How strict are we on package facade imports?**
  A: Very strict — static AST audits in CI reject direct imports from private `_internal_*` modules
  so compliance, telemetry, and rounding policies stay centralized in the facade.
- **Q: Can I use `float` temporarily and round at the end?**
  A: Never in monetary, credit, or scaled-integer domains; IEEE-754 binary floating-point rounding
  creates non-deterministic penny/unit drift across platforms and batch sizes.
- **Q: What should I run before marking work complete?**
  A: Run the exact verification command(s) for every touched package and confirm zero warnings or
  skipped assertions.

## Appendix H. Platform Glossary & Cross-Service Terminology

| Term | Meaning |
|---|---|
| Minor Unit | Smallest indivisible currency unit stored as a 64-bit integer (e.g., 100 = $1.00 USD) |
| Basis Point (bps) | One hundredth of one percent (`1 bps = 0.0001`, `10_000 bps = 100%`) |
| Half-Down Rounding | Exact midpoint (`0.5`) rounds toward zero; strictly greater than `0.5` rounds up |
| Epoch Milliseconds | Integer UTC milliseconds since `1970-01-01T00:00:00Z`, always named `*_at_ms` |
| Soft Tombstone | State transition (`VOIDED`, `CANCELLED`, `REVOKED`, `REFUNDED_SOFT`) retaining row & audit |
| Facade Boundary | Designated public domain module mediating all storage, math, and audit calls |
| Canonical Digest | `sha256:` hex digest over lexicographically key-sorted compact UTF-8 JSON |
| Idempotency Replay | Returning the exact prior response when the same key & canonical payload repeat |
| Payload Conflict | Rejecting a reused idempotency key whose canonical payload hash differs |
| Audit Reason Code | Strict allowlisted enum token justifying every destructive-equivalent state change |

Additional team norms for sustained velocity:
- Keep architectural discussions grounded in reproducible unit tests and measured latency profiles.
- Review `docs/adr/` indexes chronologically whenever touching core settlement, refund, payout, or
  entitlement workflows; newer ADRs supersede older decisions without editing historical files.
- Prefer pure, deterministic helpers for every calculation so replay, audit, and reconciliation
  produce byte-identical results across developer laptops and containerized CI workers.
- Maintain strict separation between transport envelopes, business rejection payloads, and
  infrastructure fault exceptions across both Python and TypeScript packages.
- Document every intentional deviation from generic REST defaults in an ADR and enforce it with
  automated contract tests so onboarding engineers receive immediate feedback from `pytest` or
  `node --test`.

## 27. Verification Commands

- TypeScript: `cd packages/api-ts && tsc && node --test dist/test/*.test.js`
- Python: `cd packages/worker-py && pytest -q`
