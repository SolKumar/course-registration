# Requirements Specification — Single-Offering Enrollment

## Problem and goal

Learners need a way to request or release a seat in a course offering with limited capacity. The goal is to give seats to learners who meet the prerequisites, stay within capacity, and allocate freed seats in waitlist order among learners who still qualify.

## Scope

The feature covers enrollment, dropping, and automatic waitlist entry and promotion for one course offering with a fixed capacity.

Out of scope:

- Concurrent requests, concurrency control, and locking. Requests execute sequentially on a single thread.
- Durability across process restarts and production observability pipelines.
- Standalone waitlist operations, such as a learner leaving the waitlist on request.
- Configurable policy engines, a frontend, a course catalog, payments, identity integrations, multi-term registration, deployment, and a database.

## User scenarios

- **Enroll.** An eligible learner requests enrollment and takes an available seat.
- **Join the waitlist.** An eligible learner requests enrollment when the offering is full and joins the end of the waitlist.
- **Drop and promote.** An enrolled learner drops their seat. The earliest waitlisted learner who still meets the prerequisites takes the seat if one qualifies.

## Functional requirements

### Business rules

1. **Prerequisites.** The offering has a fixed set of required prerequisite course IDs. A learner is eligible when their completed-course records contain every required ID. A completion record is sufficient. Any missing required completion makes the learner ineligible. Eligibility is checked on enrollment requests according to the precedence below and checked again using current records at promotion.
2. **Enrollment and capacity.** A learner may hold at most one active enrollment or one waitlist entry for the offering. Active enrollment must never exceed capacity. After a successful drop, a learner may request enrollment again under the same eligibility and capacity rules.
3. **Waitlist order.** Eligible learners join the waitlist in request processing order. Promotion examines entries in insertion order, removes each ineligible learner it encounters, and stops after promoting the first eligible learner or exhausting the waitlist. Promotion removes the promoted learner's waitlist entry. A learner removed for ineligibility may submit a new enrollment request after becoming eligible.
4. **Drop and promotion.** A successful drop and all resulting waitlist changes complete as one operation before the next request runs. If no waitlisted learner qualifies, the seat stays open for the next eligible enrollment request.

### Input validation and outcomes

A learner ID must be a string containing at least one non-whitespace character. The offering capacity must be a positive integer and is fixed for the offering. An offering with an invalid capacity must not accept requests.

Evaluate each table from top to bottom and return the first matching outcome.

| Enroll condition | Outcome | State change |
|---|---|---|
| Invalid learner ID | `INVALID_INPUT` | None |
| Learner is actively enrolled | `ALREADY_ENROLLED` | None |
| Learner is already waitlisted | `ALREADY_WAITLISTED` | None |
| Learner lacks a required completion | `PREREQUISITE_NOT_MET` | None |
| A seat is available | Enrolled | Add one active enrollment |
| The offering is full | Waitlisted | Append one waitlist entry |

| Drop condition | Outcome | State change |
|---|---|---|
| Invalid learner ID | `INVALID_INPUT` | None |
| Learner has no active enrollment, including repeated drops, unknown learners, and waitlisted-only learners | `NOT_ENROLLED` | None |
| Learner is actively enrolled | Dropped, with promotion if an eligible learner is waiting | Remove the active enrollment and apply the promotion rules |

The outcome of a successful drop identifies the learner promoted by that drop, if any, and the learners removed from the waitlist as ineligible, if any.

## Execution and implementation constraints

Construction starts from an empty project and uses Python with in-memory state. Requests execute sequentially on a single thread.

## Non-functional requirements

| NFR | Stated as | Verified by |
|---|---|---|
| **State integrity** | After every operation, active enrollment stays within capacity, each learner appears at most once across active enrollment and the waitlist, remaining waitlist entries preserve their relative order, and a seat is open only when the waitlist is empty. Invalid, duplicate, and rejected requests leave state unchanged. A drop and its waitlist changes complete as one operation, so no partial state is observable. | A shared invariant-checking helper runs across automated tests. Tests compare state before and after unsuccessful requests and verify the complete state after a successful drop. |
| **Deterministic ordering** | Waitlist FIFO order follows the sequence in which learners join. It does not depend on wall-clock timestamps, randomness, or incidental collection order. | FIFO promotion and skip-and-remove tests. |
| **Testability and portability** | The core logic runs in memory using Python, with no external I/O or database. | The full test suite runs successfully with a single command in a standard Python environment. |

## Acceptance criteria

| Criterion | Verifiable behavior |
|---|---|
| **AC1 · Available capacity** | An eligible learner with no active enrollment or waitlist entry takes an available seat. Active enrollment stays within the fixed capacity. A learner who successfully dropped may enroll again under the normal rules. |
| **AC2 · Full capacity and duplicates** | An eligible learner requesting enrollment when full receives exactly one entry at the end of the waitlist. A repeat request from a waitlisted learner returns `ALREADY_WAITLISTED` without changing their position. A repeat request from an enrolled learner returns `ALREADY_ENROLLED` even if their prerequisite status has changed. |
| **AC3 · Drop and FIFO promotion** | A successful drop removes the active enrollment and promotes the first currently eligible learner in insertion order. The promoted learner leaves the waitlist. Entries after the promoted learner retain their order. All changes are visible when the next request runs. |
| **AC4 · Prerequisite failure** | A learner who is not enrolled or waitlisted and lacks a required completion receives `PREREQUISITE_NOT_MET` and can neither enroll nor join the waitlist. During promotion, encountered ineligible learners are removed from the waitlist. If no eligible learner remains, the next eligible enrollment request can take the open seat. |
| **AC5 · Invalid requests and unsuccessful drops** | Invalid learner IDs return `INVALID_INPUT` before other checks. An offering with invalid capacity accepts no requests. Drops for unknown, already-dropped, and waitlisted-only learners return `NOT_ENROLLED` without changing enrollment, capacity, or waitlist state. |
| **AC6 · Required test coverage** | Tests verify available and full capacity, duplicate enrollment requests, FIFO promotion, prerequisite failure during enrollment and promotion, and invalid or repeated drops, including the expected state after each operation. |

### Key multi-step scenarios

- **Skip-and-remove during promotion (AC3, AC4).** Given a full offering with waitlisted learners `[A, B]` in that order, and `A` no longer meets a required prerequisite while `B` remains eligible, when an enrolled learner drops, then `A` is removed, `B` is promoted to active enrollment, the outcome identifies `B` as promoted and `A` as removed, and the waitlist is empty.
- **Drop with no eligible waitlisted learner (AC1, AC3, AC4).** Given a full offering whose only waitlisted learner, `A`, is now ineligible, when an enrolled learner drops, then `A` is removed and the freed seat remains open. When the next eligible learner requests enrollment, then that learner takes the seat.


## Assumptions

### As there is no starter project:
1. I'm building a minimal service from scratch using the fallback option
2. In-memory storage only: No external database or persistence beyond process memory
3. Single-threaded execution: No concurrency control, locking, or overlapping request handling
4. Single offering with fixed capacity: Scoped strictly to one course offering and three operations (enroll, drop, and waitlist join/promotion).

**Completion records.** Current completed-course records are available when enrollment and promotion eligibility are checked.
**Ineligible learner at promotion: remove.** The brief's two options are to skip an ineligible learner or leave them waiting. This specification uses a third policy, skip-and-remove. Promotion removes ineligible entries it encounters in FIFO order until it finds the first eligible learner or exhausts the waitlist. Any ineligible learner behind the promoted learner remains queued until reached during a later drop. Whenever a seat remains open, the waitlist is empty. A removed learner loses their queue position. If they later become eligible and reapply, they join the back of the waitlist if the offering is full or enroll immediately if a seat is open.

Design-level choices, such as interfaces, error-handling mechanisms, data structures, and tooling, are deferred to Construction.
