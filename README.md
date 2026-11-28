# Course Waitlist Service (Single-Offering Enrollment)

## Problem Statement

Manage seat allocation for a single course offering with a fixed seat capacity and a fixed set of required prerequisites. This service implements three core behaviors in a minimal, single-threaded, in-memory Python module:

* **Enroll:** Eligible learners who satisfy all required prerequisites take an open seat; a learner may hold at most one active enrollment or waitlist entry, and duplicate requests return clear non-mutating statuses without creating duplicate records.
* **Waitlist:** When the offering is at capacity, eligible learners join the end of a strict FIFO waitlist.
* **Drop and Promote:** Dropping an actively enrolled learner releases a seat and immediately promotes the earliest waitlisted learner who still meets the prerequisites. Any ineligible waitlisted learners encountered at the front of the queue are skipped and removed; if no waitlisted learner qualifies, the seat remains open for the next eligible enrollment request. Invalid inputs and drops for learners without an active enrollment return clear results without corrupting state.

## Prerequisites

* **Python 3.10 or later**
* **Zero third-party dependencies** (uses the Python standard library only, including `unittest`)

## Setup and Running Tests

Clone the repository and run the test suite from the repository root—no virtual environment or package installation is required.

**macOS / Linux:**

```bash
python3 -m unittest discover -v
```

**Windows (PowerShell / Command Prompt):**

```bash
python -m unittest discover -v
# or:
py -m unittest discover -v
```

Expected output:

```text
----------------------------------------------------------------------
Ran 24 tests in 0.003s

OK
```

## Running the Service (Usage Example)

Import `EnrollmentService` from `enrollment_service.py` in any Python 3.10+ script or interactive session from the repository root:

```python
from enrollment_service import EnrollmentService

# Caller-owned in-memory completion records (read live by the service)
completions = {
    "L-101": {"CS101"},
    "L-102": {"CS101"},
    "L-103": {"CS101"},
}

service = EnrollmentService(
    capacity=1,
    required_prerequisite_ids={"CS101"},
    completions=completions,
)

print(service.enroll("L-101"))  # EnrollResult(status=<EnrollStatus.ENROLLED: 5>)
print(service.enroll("L-102"))  # EnrollResult(status=<EnrollStatus.WAITLISTED: 6>)
print(service.enroll("L-103"))  # EnrollResult(status=<EnrollStatus.WAITLISTED: 6>)

# Simulate L-102 losing prerequisite eligibility before a seat opens
completions["L-102"].clear()

# Dropping L-101 skips and removes ineligible L-102, then promotes L-103
print(service.drop("L-101"))
# DropResult(status=<DropStatus.DROPPED: 3>, promoted_learner_id='L-103', removed_ineligible_ids=('L-102',))

print(service.snapshot())
# EnrollmentSnapshot(capacity=1, enrolled=frozenset({'L-103'}), waitlist=())
```

## Repository Contents

| File | Description |
| :--- | :--- |
| `enrollment_service.py` | In-memory `EnrollmentService` implementation and public result/snapshot types |
| `test_enrollment_service.py` | Automated `unittest` suite (24 test methods) covering capacity, duplicates, FIFO promotion, prerequisites, invalid/repeated drops, and state invariants |
| [`specification/requirements-specification.md`](specification/requirements-specification.md) | Behavioral requirements, business rules, precedence tables, NFRs, and assumptions |
| [`specification/design-specification.md`](specification/design-specification.md) | Technical design specification (service boundary, data/API design, invariants, promotion algorithm, tradeoffs) |
| [`docs/limitations_and_followups.md`](docs/limitations_and_followups.md) | Summary of known limitations and out-of-scope follow-up risks |
| [`docs/ai_prompt_and_use_record.md`](docs/ai_prompt_and_use_record.md) | Record of AI prompts, review decisions, and verification evidence across development |
