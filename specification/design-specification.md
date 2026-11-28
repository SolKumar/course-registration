# Technical Design Specification — Single-Offering Enrollment

The [frozen requirements specification](requirements-specification.md) defines the feature behavior, outcome precedence, and acceptance criteria. This document defines the Python interface, state model, and verification approach for Construction.

## Service boundary and Python API

`enrollment_service.py` contains `EnrollmentService` and its public result, status, and snapshot types. Each service instance represents one offering and starts with empty enrollment and waitlist state. The caller(host code) supplies the capacity, required prerequisite IDs, and current completion records. The service exposes enrollment, drop, and read-only state inspection.

| Member | Signature |
|---|---|
| `EnrollmentService` constructor | `__init__(self, capacity: int, required_prerequisite_ids: Collection[str], completions: Mapping[str, Collection[str]]) -> None` |
| Enroll or join waitlist | `enroll(self, learner_id: object) -> EnrollResult` |
| Drop and promote | `drop(self, learner_id: object) -> DropResult` |
| Inspect state | `snapshot(self) -> EnrollmentSnapshot` |

The `object` parameter allows the API to validate caller input and return `INVALID_INPUT` for non-string IDs. A snapshot is a detached point-in-time value. Later operations cannot change a previously returned snapshot.

| Frozen dataclass | Fields |
|---|---|
| `EnrollResult` | `status: EnrollStatus` |
| `DropResult` | `status: DropStatus`, `promoted_learner_id: str \| None = None`, `removed_ineligible_ids: tuple[str, ...] = ()` |
| `EnrollmentSnapshot` | `capacity: int`, `enrolled: frozenset[str]`, `waitlist: tuple[str, ...]` |

- `EnrollStatus` is an `Enum` with `INVALID_INPUT`, `ALREADY_ENROLLED`, `ALREADY_WAITLISTED`, `PREREQUISITE_NOT_MET`, `ENROLLED`, and `WAITLISTED`.
- `DropStatus` is an `Enum` with `INVALID_INPUT`, `NOT_ENROLLED`, and `DROPPED`. `DROPPED` covers successful drops with or without promotion. The result lists the IDs of removed ineligible learners in FIFO order. An unsuccessful drop uses the default promotion and removal fields.

## Data model and in-memory state

- Fixed capacity is stored as an integer. Available seats are derived from capacity minus the size of the active enrollment set.
- The service copies the required prerequisite IDs into a `frozenset[str]` at construction. It retains a reference to the caller-owned completion mapping and reads it when it evaluates eligibility.
- `_enrolled: set[str]` is the authoritative record of active enrollment.
- `_waitlist: deque[str]` is the authoritative record of waitlist membership and order. Learners join at the right end and promotion examines entries from the left. When a seat is open, `enroll` does not inspect the deque because the open-seat invariant guarantees it is empty.

Enrollment decision order is ID validation → active enrollment check → waitlist membership check (only when full) → current prerequisite check → enroll if a seat is open or append to the waitlist if full. This gives an existing waitlist entry precedence over a change in eligibility.

## Enrollment and capacity invariants

A shared `unittest` helper checks public snapshots taken before and after operations. Each scenario also asserts the returned result and its expected state transition.

| Invariant | Helper assertion |
|---|---|
| Fixed capacity and seat limit | Capacity stays equal to the configured positive integer. Active enrollment count is at most capacity. |
| Unique, disjoint membership | Active enrollment is a set, the waitlist tuple contains unique IDs, and no learner appears in both collections. |
| Open seats require an empty waitlist | If active enrollment count is below capacity, the waitlist is empty. |
| FIFO order is preserved | Learners present in both the before and after waitlists appear in the same relative order. Any new waitlist entry is appended at the end. |
| Invalid, duplicate, and rejected requests preserve state | Before and after snapshots are equal. |
| Drop results agree with committed state | After a successful drop, the dropped learner is absent from active enrollment. Any reported promoted learner is enrolled and off the waitlist. Reported removals match the leading ineligible entries in FIFO order, and those learners are absent from both collections. The rest of the waitlist matches the expected suffix. |

## Waitlist promotion

1. Validate the learner ID and check active enrollment using the frozen drop precedence. Return early on failure, before examining the waitlist.
2. Scan the deque from the front without modifying either state collection. Read each candidate's current completions. Collect the leading ineligible IDs in FIFO order and stop at the first eligible learner. If the scan reaches the end, there is no promotion candidate.
3. Apply the planned changes in the same call. Remove the dropping learner from active enrollment and remove the leading ineligible entries from the deque. If a candidate was found, remove that learner from the front and add them to active enrollment. Entries after the candidate retain their relative order. If none qualifies, the queue is empty and the seat stays open.
4. Return `DROPPED` with the promoted learner ID or `None`, and the removal tuple in FIFO order. Calls and snapshots see the completed update after `drop` returns.

## Execution and edge-case contracts

- **Runtime.** Use Python 3.10 or later and the standard library, including `unittest`. Run the full test suite with `python3 -m unittest discover -v`. Drop atomicity applies to what callers can observe within the sequential execution model.
- **Capacity validation.** Construction raises `ValueError` when capacity is not an `int`, is a `bool`, or is less than 1. A failed construction yields no usable service instance.
- **Learner ID validation.** Check that the ID is a string before any set or deque lookup, then reject empty and whitespace-only strings. This ensures an unhashable input such as a list returns `INVALID_INPUT`. The red-phase invalid-ID cases for both `enroll` and `drop` must include a list, `None`, and an `int`, with an unchanged snapshot in each case.
- **Eligibility.** Eligibility requires every required ID to be present in the learner's current completion collection. Promotion reads current records again.
- **Completion record ownership.** Callers must update the original mapping or its collections in place between calls. Rebinding a caller variable to a new mapping does not update the reference held by the service. The service only reads the records, which must stay stable during a call.

## Key assumptions and tradeoffs

- **Waitlist storage.** The deque makes FIFO operations explicit compared with a `dict` waitlist. Keeping it as the sole source of truth avoids synchronizing a companion membership set and costs an O(n) membership lookup.
- **Result types.** Separate enrollment and drop results keep promotion and removal fields off enrollment results. A shared type would leave those fields unused for enrollment.
- **State inspection.** `snapshot()` is a testability seam beyond the enrollment and drop feature. It lets tests verify invariants through immutable public state.
- **Learner identity.** Valid IDs use exact string matching, including case and surrounding whitespace.
- **Missing completion records.** A missing learner entry counts as an empty collection. An empty prerequisite set makes every valid learner ID eligible, including learners missing from the mapping.
- **Removal during promotion.** A learner removed for ineligibility loses their queue position and may rejoin at the end if later eligible and the offering is full. The rationale is documented in the [requirements assumptions](requirements-specification.md#assumptions).

## Limitations summary

- **Concurrency.** Calls run one at a time on a single thread. Concurrent or overlapping operations, concurrency control, and locking are outside the design.
- **Persistence and operations.** State exists only in process memory. The design has no durability across restarts, external I/O, or production observability pipeline.
