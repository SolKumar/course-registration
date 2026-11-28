# Limitations and Follow-up Risks — Single-Offering Enrollment

This summary documents the known limitations and follow-up risks discovered within the bounded scope of `enrollment_service.py`.

## Limitations

* **Not thread-safe:** All operations assume single-threaded, sequential execution with no locking or transaction control. Concurrent `enroll` and `drop` calls—or concurrent mutation of the caller-owned `completions` mapping during an active call—can race and corrupt enrollment, capacity, or waitlist state.
* **`NOT_ENROLLED` does not distinguish never-enrolled from already-dropped:** Repeated drops, drops for unknown learners, and drops for waitlisted-only learners all return `DropStatus.NOT_ENROLLED`. Distinguishing `ALREADY_DROPPED` would require retaining historical drop records, adding unbounded in-memory growth and state-sync complexity outside the frozen specification.
* **`required_prerequisite_ids` and `completions` values must be real collections (not a bare `str` or `None`):** Because Python `str` implements `Collection[str]`, passing a bare string passes type hints with unintended behavior:
  * Passing `required_prerequisite_ids="CS101"` causes `frozenset("CS101")` to split into individual characters (`{"C", "S", "1", "0"}`).
  * Passing `completions={"L1": "CS101"}` instead of `{"L1": {"CS101"}}` matches by substring (for example, `"CS" in "CS101"` evaluates to `True`), producing false-positive eligibility.
  * Mapping a learner ID to `None` instead of an empty collection raises `TypeError` during eligibility evaluation rather than returning a structured status.
* **Caller-owned `completions` requires in-place updates (single-process boundary):** The service holds a live reference to the `completions` mapping passed at construction. Callers must mutate that mapping or its inner collections in place between calls—rebinding the caller's variable to a new dictionary will not update the service. Distributed or independent callers cannot share a local dict without replacing this boundary with an external records store or lookup service.
* **Exact string matching for `learner_id` (no normalization):** Valid learner IDs are compared verbatim with no trimming or case folding (`"L1"`, `" L1 "`, and `"l1"` are treated as distinct learners). Upstream callers that fail to normalize IDs can inadvertently create duplicate logical enrollments or miss completion lookups.
* **No standalone waitlist withdrawal:** A waitlisted learner cannot explicitly leave the waitlist on request; calling `drop()` on a waitlisted-only learner returns `DropStatus.NOT_ENROLLED` without modifying the queue.
* **Lazy removal of ineligible waitlisted learners:** Promotion scans from the front of the waitlist and stops at the first eligible learner. An ineligible learner positioned behind a promoted learner remains queued until a later drop reaches them (and retrying `enroll()` before then returns `EnrollStatus.ALREADY_WAITLISTED`).

## Follow-up Risks (Out of Current Scope)

* **In-memory state only (no durability):** All enrollment and waitlist state lives solely in process memory and is lost on process restart; production use would require transactional persistence.
* **Silent queue-position loss under skip-and-remove:** A waitlisted learner who loses a prerequisite is removed during promotion with no notification; if they later regain eligibility while the offering is full, they rejoin at the tail of the waitlist.
* **Linear waitlist membership checks (`O(n)`):** Using `collections.deque` as the sole source of truth avoids synchronization bugs with a companion set, but duplicate-waitlist checks scan the queue linearly; for very large waitlists, a companion membership structure or indexed store would be needed.
* **No performance or stress testing conducted:** Automated tests verify functional behavior and invariants at small capacities (`1`–`3`) rather than large waitlists or burst registration traffic; before production adoption, benchmark latency and memory behavior under peak load (especially given the `O(n)` waitlist scan).
* **No authentication or authorization:** Because identity integrations are out of scope, `enroll` and `drop` trust any caller to act on behalf of any `learner_id`; exposing the service over an API requires an upstream authN/authZ layer to prevent unauthorized enrollments or spoofed drops.
* **Unbounded waitlist size and `learner_id` length:** There is no cap on waitlist growth or `learner_id` string length; exposing the service to untrusted callers (especially on a zero-prerequisite offering) risks memory exhaustion and amplifies `O(n)` waitlist scans.
* **No production observability pipeline:** No structured logging, metrics, or audit trail is emitted beyond the structured `EnrollResult` and `DropResult` return values.