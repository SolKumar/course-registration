# AI Prompt and Use Record — Course Waitlist Feature

**Project:** Focused AI-Assisted Engineering Assessment — Course Waitlist  
**Methodology:** AI-DLC (Inception → Construction → Operations)  
**Tools Used:** All prompts were conversations held in VS Code with the Sol 6.2 model. Prompt 16 was a separate, independent review conversation  
**Scope:** Single course offering (`enroll`, `drop`, FIFO `waitlist` promotion), single-threaded minimal Python service with in-memory store  
**Data Hygiene Note:** No credentials, secrets, or unnecessary sensitive data are included in any prompt, code file, or logged response.

## Git Milestone Traceability

| Commit | AI-DLC Stage | Summary |
| :--- | :--- | :--- |
| `9b6ea7d` | Inception | Finalized `requirements-specification.md` and `.gitignore` |
| `1a0377a` | Construction · Step 1 | Finalized `design-specification.md` |
| `0ba8653` | Construction · Hygiene | Updated `.gitignore` to ignore `__pycache__/` |
| `de14c8e` | Construction · Step 2 (TDD Red) | Added `EnrollmentService` contract stub and failing `unittest` suite |
| `8bd321f` | Construction · Step 3a (TDD Green) | Implemented `EnrollmentService` and passed all 24 tests |
| `8096e06` | Construction · Step 3b (TDD Refactor) | Refactored `EnrollmentService` while keeping all 24 tests green |

The Inception (`9b6ea7d`) and design (`1a0377a`) commits were created in sequence after drafting both specifications. The Prompt 8 fixes were applied to the drafts before either milestone was committed, so each milestone already includes the fixes for its specification.

## Prompt 1 — Inception: Open Requirements & Clarification Questions

### 1. Prompt Used
```text
I'm implementing one bounded feature for a course registration application.
I'm following a three-phase lifecycle:
Inception, Construction, Operations.
This is Inception: requirements & clarification only.

Task:
Review the requirements below. List the top 10 open questions that I must answer before finalizing the spec. Put the questions with the most effect on service behavior first.
For each question, give its area, the acceptance criterion or business rule it affects, and why the answer matters. List the options when the choice changes service behavior.
Use these area labels as applicable: eligibility, enrollment and capacity, waitlist, drop, errors and invalid input
Stop after the questions and their supporting details.
I will answer the questions before Construction. Do not recommend answers, propose a design, or write code.

<feature>
Enrollment for a single course offering with one fixed capacity. Three
scenarios: (1) enroll, (2) drop, (3) waitlist: join the waitlist when full,
and promote the earliest eligible learner when a seat opens.
</feature>

<business_rules>
1. A learner may enroll only after meeting the prerequisites.
2. A learner may enroll only once.
3. When the course is full, eligible learners join a waitlist.
4. When a seat opens, promote the earliest eligible learner.
</business_rules>

<acceptance_criteria>
1. Enrollment succeeds when capacity remains and the learner satisfies the stated prerequisite rule.
2. When full, an eligible learner joins the waitlist once; duplicate enrollment requests do not create duplicate records.
3. Dropping an enrolled learner opens a seat and promotes the earliest eligible waitlisted learner according to the documented eligibility policy.
4. An ineligible learner is not enrolled or promoted. The documented policy for skipping or retaining that learner is applied consistently.
5. Invalid requests and duplicate drops return clear results without corrupting enrollment, capacity, or waitlist state.
6. Tests cover available capacity, full capacity, duplicate requests, FIFO promotion, prerequisite failure, and invalid or repeated drops.
</acceptance_criteria>

<constraints>
1. There is no starter project.
2. Use an in-memory store
3. Use python for implementing a minimal service
</constraints>

<guardrails>
1. Keep in mind we will only be implementing the enrollment feature and not a full fledged registration platform.
2. Do not add a frontend, course catalog, payments, identity integrations, multi-term registration, deployment, or a new database.
In summary: DO NOT attempt to extend the application beyond this single feature consisting of the 3 scenarios(enroll, drop, waitlist)
3. Do not design or build a configurable policy engine; prerequisites and waitlist handling should be fixed, documented assumptions.
</guardrails>
```

### 2. Relevant Response Excerpts
The assistant stopped before proposing a design or writing code and returned 10 prioritized open questions mapped to areas, rules, acceptance criteria, and options:
1. Prerequisite rule (all vs. any, completion record sufficiency, missing evidence).
2. When prerequisite eligibility is evaluated for promotion (at join only vs. re-evaluated when a seat opens).
3. Ineligible waitlisted learner at promotion (skip-and-remove vs. skip-and-retain, and rejoin rules).
4. Overlapping drop and new enrollment request precedence.
5. Whether "enroll only once" means one active enrollment or one lifetime enrollment.
6. FIFO ordering when waitlist requests arrive close together.
7. Who claims a vacant seat when no waitlisted learner qualifies.
8. Return value for duplicate enrollment requests (already enrolled or waitlisted).
9. Return value when dropping a learner with no active enrollment (repeated drop, unknown learner, waitlisted-only).
10. Invalid request inputs and rule precedence when multiple rules apply.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Q1, Q2, Q3, Q5, Q7, Q8, Q9, and Q10 as essential behavioral clarifications.
* **Edited / Scoped Out:** Q4 (overlapping drop/enroll) and Q6 (near-simultaneous request ties) were scoped out as concurrency concerns under the single-threaded, sequential execution assumption.
* **Rejected:** Rejected the **skip-and-retain** option in Q3 because retaining an ineligible learner on the waitlist penalizes eligible learners waiting behind them; selected **skip-and-remove** instead.

### 4. Files / Decisions Informed
* Locked the single-threaded sequential execution model, the skip-and-remove waitlist policy, and the full set of 10 behavioral answers fed into Prompt 2.

### 5. Gaps Identified by Me in the AI Response
* The assistant did not ask about **offering capacity validation** (`capacity >= 1`) or the **service interface boundary** (minimal Python service module vs. CLI); I explicitly added capacity validation to my answers in Prompt 2.

### 6. Verification of AI-Assisted Changes Done by Me
* Cross-checked all 10 questions against the assessment's Problem Statement, Acceptance Criteria (1–6), and Scope Boundaries to confirm both required assumptions (prerequisite rule and skip-vs-retain policy) were covered and no out-of-scope features or premature code were introduced.

## Prompt 2 — Inception: Finalize Behavioral Requirements Specification

### 1. Prompt Used
```text
This is still Inception: finalizing the behavioral requirements specification based on my answers below.

Here are my answers to your 10 questions:

1. Prerequisite rule: The course offering defines a fixed set of required prerequisite course IDs. A learner must have all required prerequisites in their completed courses set (a completion record is sufficient). Missing records mean the learner is ineligible. Do not build a configurable policy engine.
2. When eligibility is evaluated: Evaluate eligibility on enroll (before enrolling or waitlisting) AND re-evaluate against the learner's current prerequisite status at promotion time when a seat opens.
3. Ineligible waitlisted learner when a seat opens: Skip and remove the learner from the waitlist (do not retain them, as retaining ineligible learners penalizes eligible learners waiting behind them). A removed learner may rejoin later via enroll if they become eligible.
4. Overlapping drop and enroll requests: Out of scope. Execution is strictly single-threaded and sequential—requests are processed one at a time, and waitlist promotion completes atomically within the drop operation before any subsequent request runs.
5. "Enroll only once" meaning: One active enrollment at a time for this offering. A learner who successfully drops may request enrollment again later under normal capacity and waitlist rules.
6. FIFO ordering: Strictly waitlist insertion order under single-threaded, sequential execution (no ties).
7. Vacant seat when no waitlisted learner qualifies: The seat remains open, and the next eligible enroll request claims it.
8. Duplicate enroll result: Return a distinct, non-mutating status (ALREADY_ENROLLED or ALREADY_WAITLISTED) without changing state.
9. Drop with no active enrollment: Return a clear, non-mutating status (NOT_ENROLLED) for repeated drops, unknown learners, and waitlisted-only learners without corrupting enrollment, capacity, or waitlist state.
10. Invalid inputs and rule precedence:
    - Learner ID must be a non-empty, non-whitespace string.
    - Offering capacity must be a fixed positive integer (>= 1).
    - Precedence on enroll: INVALID_INPUT -> ALREADY_ENROLLED -> PREREQUISITE_NOT_MET -> ALREADY_WAITLISTED -> enroll (if seat available) or waitlist (if full).
    - Precedence on drop: INVALID_INPUT -> NOT_ENROLLED -> drop active enrollment and promote earliest eligible waitlisted learner (if any).

Task:
Using the original requirements, constraints, guardrails, and these 10 finalized answers, produce a concise, finalized Requirements Specification covering:
- Feature scope and explicit out-of-scope boundaries
- Business rules and resolved policies/assumptions
- Input validation rules, status outcomes, and precedence
- Acceptance criteria mapped to verifiable behaviors

Stop after the Requirements Specification for my review. Do not propose technical design, class/API signatures, or write code yet—we will move to Construction (Design Spec + TDD) after I approve this spec. Provide the output as a requirements-spec.md file
```

### 2. Relevant Response Excerpts
Saved the initial behavioral specification as `requirements-specification.md` covering Scope, Business Rules (1–4), Enroll/Drop input validation and outcome precedence tables, and AC1–AC6 verifiable behaviors, without generating design or code.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted (with follow-up edits):** Accepted the core functional rules, precedence tables, and AC1–AC6 mapping, and followed up in Prompt 3 to address missing reliability/behavioral sections.
* **Edited / Restructured Independently (based on prior engineering experience):** Proposed structural changes to how `requirements-specification.md` is organized: adding `Problem and goal` and `User scenarios` sections, separating `Execution and implementation constraints` from `Scope`, and adding an explicit `Assumptions` section so the spec is complete and easy for reviewers to scan.

### 4. Files / Decisions Informed
* Created initial `requirements-specification.md`.

### 5. Gaps Identified by Me in the AI Response
* The assistant omitted **Non-Functional Requirements (NFRs)**, which are critical from an SRE standpoint for state integrity, deterministic ordering, and testability.
* Multi-step promotion edge cases were only described in prose/tables rather than concrete Given/When/Then scenarios.

### 6. Verification of AI-Assisted Changes Done by Me
* Reviewed `requirements-specification.md` line by line against all 10 answers and AC1–AC6, confirming zero premature class/API design or code leaked into Inception.

## Prompt 3 — Inception: Add Proportionate NFRs and Multi-Step BDD Scenarios

### 1. Prompt Used
```text
You missed adding any NFRs which are crucial to the reliability of the app. Even if this is a small feature we still need a few NFRs in place.

I also want to briefly touch on the Behaviour driven development but not go in detail as that usually involves fully building out a rich feature and interactions with numerous stakeholders. How about we rephrase the spec doc with the following 2 changes:

1. ## Non-functional requirements
   - State integrity (invariant-check helper across automated tests)
   - Deterministic ordering (FIFO promotion and skip-and-remove tests)
   - Testability and portability (pure in-memory Python stdlib, single test command)
   - Explicit non-goals (concurrency, durability, production observability documented as out of scope)

2. Behaviour driven development scenarios: Only for the multi-step scenarios
   ### Key multi-step scenarios
   - Skip-and-remove during promotion: [A, B] where A lost prereq -> A removed, B promoted, waitlist empty.
   - Waitlisted learner loses eligibility and retries enroll -> PREREQUISITE_NOT_MET, unchanged until promotion reaches them.
   - Drop with no eligible waitlisted learner -> A removed, seat remains open, next eligible enroll takes it.
```

### 2. Relevant Response Excerpts
Updated `requirements-specification.md` with the NFR table (each entry paired with a verification method) and the three Given/When/Then multi-step scenarios linked to AC1, AC3, and AC4.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted & Refined Before Freeze:** Accepted the NFR and multi-step scenario additions, then refined the draft of `requirements-specification.md`:
  * Reordered `enroll` precedence so `ALREADY_WAITLISTED` precedes `PREREQUISITE_NOT_MET` (making both duplicate checks symmetric and eliminating the awkward case of returning `PREREQUISITE_NOT_MET` while leaving a stale waitlist entry), and removed the superseded waitlisted-retry-as-`PREREQUISITE_NOT_MET` multi-step scenario so the frozen spec stayed consistent.
  * Trimmed the NFR table from 4 to 3 verifiable NFRs (`State integrity`, `Deterministic ordering`, `Testability and portability`), moving non-goals cleanly under `Scope`, and added the invariant *"a seat is open only when the waitlist is empty."*
  * Kept `unittest` (zero third-party dependencies) rather than introducing `pytest`.
* **Rejected / Deferred:** Rejected pulling implementation-specific choices (`ValueError`, `pytest`) into the requirements spec and deferred capacity-exception and whitespace rules to the Design Spec. Kept production-heavy NFRs (concurrency locking, persistence/durability, structured logging/observability) out of scope, tracked under `Scope` non-goals and the limitations summary.

### 4. Files / Decisions Informed
* Updated the Inception draft of `requirements-specification.md`. The Inception milestone (`9b6ea7d`) captured these changes together with the later Prompt 8 wording fixes.

### 5. Gaps Identified by Me in the AI Response
* None in the update itself; the post-draft tightening above was my own review pass to keep NFRs strictly verifiable and enroll precedence symmetric.

### 6. Verification of AI-Assisted Changes Done by Me
* Verified that every NFR maps to a concrete automated check and that all multi-step scenarios align with Business Rules 1–4 and AC1–AC6.

## Prompt 4 — Construction (Step 1): Technical Design Clarification Questions

### 1. Prompt Used
```text
Inception is complete and `requirements-specification.md` is approved and frozen.
We are now entering Construction. Which has 3 parts.
Step-1: Creating a Design spec,
Step-2: TDD red phase - creation of failing automated tests
Step-3: TDD green phase + refactor - Implementation & updates to the code
First lets focus on Step 1: Technical Design Specification.

<task>
Analyze `requirements-specification.md` for the key decisions that need to be made ahead of creating the design spec and implementing it via TDD. Frame these decisions as upto 8 questions(fewer if possible). For each question, give its area, the acceptance criterion or business rule it affects, and why the answer matters. List the options when the choice changes service behavior.

Categories:
1. Service boundary
2. Relevant data/API design
3. Enrollment and capacity
4. Invariants
5. Waitlist-promotion rule
6. Key assumptions or tradeoffs
</task>

<guardrails>
1. As mentioned above, the scope document is frozen. Do not attempt to change the scope as that would cause scope creep.
2. Constrain all options to Python standard library only (including `unittest` for tests) and proportionate to a single bounded feature—no web frameworks, repositories, factories, or extra infrastructure
3. Stop after the questions and their options. Do not recommend answers, draft `design-specification.md`, or write any code or tests yet. I will answer first.
</guardrails>
```

### 2. Relevant Response Excerpts
Returned 7 focused technical design questions without writing a design spec or code:
1. How `enroll` and `drop` access current prerequisite records (caller-owned mapping vs. per-call snapshot).
2. What callers receive from `enroll` and `drop` (shared result type vs. separate result types).
3. How invalid capacity is reported during setup (validation exception vs. explicit setup failure).
4. How valid learner IDs map to learner identity (exact string match vs. trimming whitespace).
5. Authoritative in-memory structures (`set` + insertion-ordered `dict` vs. `set` + `deque`; derived vs. tracked available seats).
6. How `drop` keeps seat release, waitlist removals, and promotion atomic (evaluate-first/mutate-second vs. consume queue after fetching).
7. What state the `unittest` invariant helper inspects (immutable snapshots vs. direct test inspection of internal state).

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted all 7 technical design questions as the right open decisions for `design-specification.md`.
* **Rejected (Options Rejected in Answers):** In Prompt 5, rejected an insertion-ordered `dict` waitlist (in favor of `collections.deque`), rejected a companion waitlist membership set and stored available-seat counter, and rejected a shared result type for `enroll` and `drop`.

### 4. Files / Decisions Informed
* Shaped the finalized technical design decisions submitted in Prompt 5.

### 5. Gaps Identified by Me in the AI Response
* **Empty required-prerequisites set:** The assistant did not ask what happens when an offering has no required prerequisites (any valid learner ID should be eligible).
* **Missing-learner behavior in `completions`:** The assistant did not specify what happens when `enroll("carol")` is called for a valid learner ID absent from the caller-owned `completions` dict (resolved as empty completions via `completions.get(learner_id, ())`).

### 6. Verification of AI-Assisted Changes Done by Me
* Checked all 7 questions against `requirements-specification.md` to confirm zero scope creep, Python stdlib-only options, and no premature design or code output.

## Prompt 5 — Construction (Step 1): Draft Technical Design Specification

### 1. Prompt Used
```text
Here are my answers to your 7 design questions:

1. Accessing current prerequisite records: Use a caller-owned in-memory mapping (e.g., `Mapping[str, Collection[str]]` / `dict[str, set[str]]`) passed at service construction and read on each `enroll` and `drop` promotion check. Treat a missing learner entry as no completions (`completions.get(learner_id, ())`). The required prerequisite set may be empty, making every valid learner eligible including learners absent from the completions mapping.
2. Result contract for enroll and drop: Use separate frozen `@dataclass` result types (`EnrollResult` and `DropResult`) with `Enum` status codes rather than a shared result type. `DropResult` reports `status`, `promoted_learner_id: str | None = None`, and `removed_ineligible_ids: tuple[str, ...] = ()` in removal order.
3. Invalid capacity at setup: Raise `ValueError` at construction when capacity is not an `int`, is a `bool`, or is `< 1`.
4. Learner ID identity: Exact string match (no trimming or case folding). Reject non-`str` values and empty/whitespace-only strings as `INVALID_INPUT`.
5. Authoritative in-memory structures: Single service object owning `_enrolled: set[str]` and `_waitlist: collections.deque[str]`. Reject insertion-ordered `dict` for the waitlist and reject a companion membership set. Derive available seats from `capacity - len(_enrolled)`.
6. Atomic drop: Evaluate first, mutate second—scan the FIFO waitlist non-destructively, then apply enrollment removal, waitlist removals, and promotion together.
7. State visibility for unittest invariant helper: Expose a read-only `snapshot()` returning an immutable frozen `@dataclass` (`capacity`, `enrolled`, `waitlist`).

<task>
Using `requirements-specification.md` and these 7 finalized design decisions, write a concise, proportionate `design-specification.md` covering:
1. Service boundary & Python API
2. Data model & in-memory state representation
3. Enrollment & capacity invariants
4. Waitlist-promotion rule
5. Concurrency & persistence approach
6. Key assumptions, tradeoffs, and explicit edge-case contracts

Do NOT duplicate the full Enroll/Drop tables or AC1–AC6 from `requirements-specification.md`. Stop after `design-specification.md` for my review—do not write tests or implementation code yet.
</task>
```

### 2. Relevant Response Excerpts
Created `design-specification.md` defining `EnrollmentService` in `enrollment_service.py` (Python 3.10+), frozen dataclasses (`EnrollResult`, `DropResult`, `EnrollmentSnapshot`), `EnrollStatus` / `DropStatus` enums, `_enrolled: set[str]` + `_waitlist: deque[str]`, 6 `unittest` snapshot invariants, the 4-step evaluate-first/mutate-second promotion algorithm, and checking `isinstance(learner_id, str)` before set/deque lookups so unhashable inputs (`list`) return `INVALID_INPUT`.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted the Python API contract, invariant helper breakdown, promotion algorithm, and the assistant's catch for unhashable `list` inputs.
* **Edited (via Prompt 6):** Required the assistant to add the missing visible `Key assumptions and tradeoffs` section.

### 4. Files / Decisions Informed
* Created initial `design-specification.md`.

### 5. Gaps Identified by Me in the AI Response
* The assistant **omitted a visible "Key assumptions and tradeoffs" section**, even though it was explicitly requested in the prompt and listed as a required element in the assessment brief.

### 6. Verification of AI-Assisted Changes Done by Me
* Audited `design-specification.md` against all 6 required deliverable items from the brief, caught the missing `Key assumptions and tradeoffs` section, and issued Prompt 6 before approving the design.

## Prompt 6 — Construction (Step 1): Add Key Assumptions, Tradeoffs & Limitations

### 1. Prompt Used
```text
"Key assumptions or tradeoffs" isn't a visible section, and the brief lists it as required content. Add a short section that consolidates it, in one or two lines each.
```

### 2. Relevant Response Excerpts
Updated `design-specification.md` with a dedicated `Key assumptions and tradeoffs` section (waitlist `deque` vs. `dict`, separate result types, `snapshot()` testability seam, exact learner ID matching, missing completions/empty prerequisites, removal during promotion) and a `Limitations summary` covering single-threaded execution and in-memory persistence.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted both added sections as concise and proportionate.

### 4. Files / Decisions Informed
* Added both sections to the draft of `design-specification.md`. The design milestone (`1a0377a`) captured these sections together with the later Prompt 8 test command clarification.

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* Verified that all six required elements from the assessment brief were present in `design-specification.md` before code and test drafting began.

## Prompt 7 — Construction (Step 1): Cross-Document Spec vs. Design Audit

### 1. Prompt Used
```text
Review the requirements-specification.md and design-specifications.md
Analyze if there are any discrepancies/gaps/contradictions between them. Do not make any changes, just analyse and report your findings.
```

### 2. Relevant Response Excerpts
Reported no conflicting service behavior, but surfaced three wording/handoff discrepancies before TDD:
1. The requirements rationale (Assumption 3) overstated that promotion keeps the entire waitlist free of ineligible entries, whereas Business Rule 3 and the design algorithm stop scanning at the first eligible learner (leaving an ineligible learner farther back queued until a later drop).
2. The same rationale implied a removed learner always rejoins at the back, whereas the enroll table and design spec qualify *"if the offering is full"* (taking an open seat if available).
3. The design spec mentioned `unittest` without naming the concrete single test command required by the Testability NFR.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted all three findings and prepared surgical fixes in Prompt 8.

### 4. Files / Decisions Informed
* Informed the reconciliation edits in Prompt 8 and added the `[A ineligible, B eligible, C ineligible]` scenario directly to the Step 2 TDD test plan.

### 5. Gaps Identified by Me in the AI Response
* None—the audit stayed read-only as instructed and caught subtle rationale drift before tests were written.

### 6. Verification of AI-Assisted Changes Done by Me
* Manually checked each of the three cited sections in `requirements-specification.md` and `design-specification.md` to confirm the findings were genuine before authorizing edits.

## Prompt 8 — Construction (Step 1): Reconcile Spec & Design Wording Fixes

### 1. Prompt Used
```text
Before starting Step 2 (TDD Red Phase), apply these three wording fixes so `requirements-specification.md` and `design-specification.md` match exactly:

1. In `requirements-specification.md` (Assumptions, item 3): clarify that promotion removes ineligible entries encountered up to the first eligible learner (so an ineligible learner behind a promoted learner stays queued until a later drop), and that the waitlist is guaranteed empty whenever a seat remains open.
2. In `requirements-specification.md` (Assumptions, item 3): qualify that a removed learner who later becomes eligible and reapplies goes to the back of the waitlist *if the offering is full* (or enrolls immediately if a seat is open).
3. In `design-specification.md` (Execution and edge-case contracts → Runtime): state the exact single test command (`python3 -m unittest discover -v`).

Apply only these three edits and stop—no other spec changes and no code yet.
```

### 2. Relevant Response Excerpts
Applied only the three targeted wording fixes to `requirements-specification.md` (line 94) and `design-specification.md` (line 58, specifying `python3 -m unittest discover -v`).

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted all three edits cleanly.

### 4. Files / Decisions Informed
* Reconciled `requirements-specification.md` and `design-specification.md` ahead of TDD Red Phase.

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* Reviewed the draft edits before the milestone commits. Confirmed the two waitlist clarifications in the requirements and the exact test command in the design. These edits were limited to the two specification files.

## Prompt 9 — Construction (Step 2): TDD Red Phase — Contract Stub & Failing Tests

### 1. Prompt Used
```text
<context>
Now that requirements-spec & design-spec are reconciled and in agreement, lets move on to step-2 of Construction - TDD Red Phase (Failing Automated Tests First).
</context>

<task>
Using Python 3.10+ and the Python standard library only (`unittest`, zero third-party packages), create two files in the repository root:
1. `enrollment_service.py` — contract-only stub defining ONLY `EnrollStatus`, `DropStatus`, frozen dataclasses `EnrollResult`, `DropResult`, `EnrollmentSnapshot`, and `EnrollmentService` with exact signatures raising `NotImplementedError` (no business logic yet).
2. `test_enrollment_service.py` — focused `unittest` suite with one `TestCase` class per AC/contract group, AC tags in docstrings, behavior-oriented Given/When/Then test names, and a constrained invariant helper (Invariants 1–3 state-only, 4–5 before/after, 6 drop agreement; tests still assert literal expected results and snapshots).
Run `python3 -m unittest discover -v` from the repository root, confirm every test errors exclusively with `NotImplementedError`, and stop without implementing `EnrollmentService`.
</task>

<required_coverage>
Construction contracts (invalid capacities raising `ValueError`, copy-at-construction for `required_prerequisite_ids`), AC1 (including `capacity=2` and re-enrollment), AC2 (FIFO waitlist and non-mutating duplicates with in-place `completions` mutation), AC3 (drop and FIFO promotion), AC4 (missing/partial/deleted `completions`, empty prerequisites, `[A ineligible, B eligible, C ineligible]` prefix removal, removed learner re-entry), AC5 (invalid IDs including unhashable `list`, explicit precedence, exact string matching, unsuccessful drops), and NFRs (detached `snapshot()` and invariants).
</required_coverage>

<constraints>
Both files in repository root; mutate `completions` in place (never rebind); never use broad `assertRaises(Exception)`; no stub-passing dataclass-only tests; Python 3.10+ stdlib only; no invented test output.
</constraints>
```

### 2. Relevant Response Excerpts
Created `enrollment_service.py` (contract-only stub raising `NotImplementedError`) and `test_enrollment_service.py` (7 `TestCase` classes, 25 test methods / 31 cases including 7 invalid-capacity subtests) in the repository root and ran `python3 -m unittest discover -v`:
```text
Ran 25 tests in 0.024s

FAILED (errors=31)
```
All 31 errors were `NotImplementedError` from the stub constructor; 0 tests passed and 0 other error types occurred.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted (with 1 test pruned in Prompt 10):** Accepted the stub and core test suite (including non-alphabetical `"Z"`-before-`"A"` FIFO assertions, in-place `completions` mutations including `del completions["Z"]`, unhashable `["a"]` ID checks, and literal snapshot assertions).
* **Edited (test-pruning review: I proposed pruning 2 tests. The agent accepted 1 and pushed back on 1):**
  * **Removed (accepted):** `test_given_empty_waitlist_when_enrolled_learner_drops_then_seat_opens`, a strict prefix subset of `test_given_prior_drop_when_learner_reapplies_with_open_seat_then_enrolls` (executed in Prompt 10).
  * **Kept (proposal rejected):** `test_given_removed_learner_regains_eligibility_when_seat_is_open_then_enrolls`. The agent pushed back that assuming the service has "no memory of removed learners" is white-box reasoning in a black-box test suite, and that this test directly verifies the open-seat re-entry branch for a previously removed learner. I accepted this pushback.

### 4. Files / Decisions Informed
* Created `enrollment_service.py` (stub) and `test_enrollment_service.py` in the repository root.

### 5. Gaps Identified by Me in the AI Response
* None in the stub or suite structure; the pruning review above was initiated by me.

### 6. Verification of AI-Assisted Changes Done by Me
* Reviewed every `TestCase` class and assertion in `test_enrollment_service.py` against AC1–AC6 and `design-specification.md`, confirming zero business logic in `enrollment_service.py`, in-place `completions` mutation, and genuine `NotImplementedError`-only Red failures (`FAILED (errors=31)`).

## Prompt 10 — Construction (Step 2): Prune Duplicate AC3 Test & Lock Red Baseline

### 1. Prompt Used
```text
Remove 1 test case:
`test_given_empty_waitlist_when_enrolled_learner_drops_then_seat_opens` (in `DropAndFifoPromotionTests`). It is a strict subset of `test_given_prior_drop_when_learner_reapplies_with_open_seat_then_enrolls`. Rename the survivor to `test_given_empty_waitlist_when_enrolled_learner_drops_then_seat_opens_and_learner_can_reapply` and add an AC1 / AC3 tag to its docstring to preserve traceability.
```

### 2. Relevant Response Excerpts
Removed the duplicate AC3 test, renamed the surviving test (`test_enrollment_service.py:118`) with the `AC1 / AC3` docstring tag, and re-ran discovery: 24 test methods ran and all errored exclusively with `NotImplementedError` (30 errors including the 7 invalid-capacity subtests).

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted the test cleanup and committed the Red baseline (`de14c8e`) before implementation.

### 4. Files / Decisions Informed
* Finalized `test_enrollment_service.py` (24 test methods / 30 cases) and committed Red baseline at `de14c8e` (with `.gitignore` updated in `0ba8653` to exclude `__pycache__/`).

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* **Commit:** `de14c8e` (`test(tdd-red): add EnrollmentService stub and failing unittest suite`), strictly preceding Green commit `8bd321f`.
* Confirmed 24 tests / 30 errors—all `NotImplementedError`—with `AC1 / AC3` traceability preserved on the renamed test.

## Prompt 11 — Construction (Step 3a): TDD Green Phase — Implement `EnrollmentService`

### 1. Prompt Used
```text
<context>
Step 2 (TDD red phase) is approved. `test_enrollment_service.py` (24 test methods / 30 cases) fails cleanly with NotImplementedError against the `enrollment_service.py` stub. We are now in Construction, Step 3a: TDD green phase only. Refactoring is a separate step that comes later.
</context>

<task>
1. Implement `EnrollmentService` in `enrollment_service.py` strictly following `requirements-specification.md` and `design-specification.md` (capacity validation rejecting bool/non-int/<1, copied `frozenset` prerequisites, live read-only `completions`, `_enrolled: set[str]` + `_waitlist: deque[str]`, derived available seats, `isinstance(learner_id, str)` before lookups, exact `enroll` precedence, evaluate-first/mutate-second `drop`, detached `snapshot()`).
2. Run `python3 -m unittest discover -v` from the repository root and report the exact output.
3. Stop after the green run. Do not refactor.
</task>

<guardrails>
Do not modify `test_enrollment_service.py`; implement general behavior; Python 3.10+ stdlib only; do not fabricate test output; list any decisions not dictated by the specs.
</guardrails>
```

### 2. Relevant Response Excerpts
Implemented `EnrollmentService` in `enrollment_service.py` with `test_enrollment_service.py` checksum unchanged before and after implementation, and reported two minor spec-open decisions (`_is_eligible()` helper and `ValueError` message text). Exact tail output:
```text
----------------------------------------------------------------------
Ran 24 tests in 0.002s

OK
```

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted the Green implementation (`8bd321f`) and kept refactoring cleanly separated into Prompt 12.

### 4. Files / Decisions Informed
* Implemented `enrollment_service.py` and committed TDD Green at `8bd321f`.

### 5. Gaps Identified by Me in the AI Response
* None in functional behavior; kept code-clarity and type-annotation polish for the dedicated Step 3b refactor pass.

### 6. Verification of AI-Assisted Changes Done by Me
* **Commit:** `8bd321f` (`test(tdd-green) : Implementing EnrollmentService`).
* **Independent manual trace-through:** Rather than relying solely on the agent's passing report, manually traced test cases in `test_enrollment_service.py` against `enrollment_service.py`:
  * `test_given_invalid_capacity_when_constructed_then_value_error` (`test_enrollment_service.py:77`): Verified `0`, `-1`, `True`, `False`, `1.5`, `"2"`, and `None` all hit the `ValueError` branch.
  * `test_given_two_seats_when_three_eligible_learners_apply_then_only_two_enroll` (`test_enrollment_service.py:102`): Traced `A`, `B`, and `C` sequentially, confirming `A` and `B` enroll, `C` is waitlisted, and literal results/snapshots match after each call.
* Verified `test_enrollment_service.py` was untouched.

## Prompt 12 — Construction (Step 3b): TDD Refactor Phase

### 1. Prompt Used
```text
<context>
Step 3a is approved and committed: all 24 test methods / 30 cases pass against `enrollment_service.py`. This is Step 3b: refactor only.
</context>

<task>
Refactor `enrollment_service.py` for clarity, conciseness, and type annotations. Re-run `python3 -m unittest discover -v` and report the exact output.
</task>

<guardrails>
No behavior change, no new public members, no new modules or files; do not modify `test_enrollment_service.py`; keep evaluate-first/mutate-second `drop`; list every change made and why; do not fabricate test output.
</guardrails>
```

### 2. Relevant Response Excerpts
Refactored only `enrollment_service.py`:
* Named the capacity predicate `valid_capacity` for readability.
* Simplified learner ID validation in `enroll` and `drop` while keeping `isinstance(learner_id, str)` before `.strip()`.
* Added explicit type annotations for `self._required_prerequisite_ids`, `self._completions`, and `promoted_learner_id: str | None = None`.
* Added an inline comment marking the evaluate-first/mutate-second boundary in `drop()`.
```text
----------------------------------------------------------------------
Ran 24 tests in 0.003s

OK
```

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted all four targeted refactors and committed at `8096e06`.
* **Rejected (non-blocking style nitpicks):** Chose not to churn the files for two minor suggestions: normalizing CRLF line endings in `test_enrollment_service.py`, and re-adding an extra `available_seats == 0` guard ahead of what is already an O(1) empty-deque membership check.

### 4. Files / Decisions Informed
* Refined `enrollment_service.py` (commit `8096e06`); `test_enrollment_service.py` remained unmodified.

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* **Commit:** `8096e06` (`test(tdd-refactor) : Refactoring Enrollement Service`).
* Ran `python -m unittest discover -v` locally from the repository root and verified exact output:
```text
----------------------------------------------------------------------
Ran 24 tests in 0.003s

OK
```

## Prompt 13 — Construction (Step 3): Design Tradeoff Review (`ALREADY_DROPPED` vs. `NOT_ENROLLED`)

### 1. Prompt Used
```text
question - why not implement already_dropped?
```

### 2. Relevant Response Excerpts
The assistant pushed back against adding `ALREADY_DROPPED` for four reasons:
1. It falls outside the frozen requirements and design specs. Inception Q9 mapped unknown learners, waitlisted-only learners, and repeated drops to `NOT_ENROLLED`, which satisfies AC5.
2. Distinguishing the two requires an extra historical set (e.g. `_previously_dropped`), breaking the single-source-of-truth design.
3. Tracking drop history causes unbounded in-memory growth for learner IDs that have no effect on capacity or promotion.
4. It creates state-synchronization edge cases (e.g. a learner drops, later re-enrolls onto the waitlist, and calls `drop` again) with no behavioral upside over idempotent `NOT_ENROLLED` retry semantics.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted (pushback accepted):** Kept `DropStatus.NOT_ENROLLED` for repeated drops.
* **Rejected:** My own exploratory idea of adding `ALREADY_DROPPED`, after weighing caller clarity against spec-freeze discipline, extra memory, and state-sync complexity.

### 4. Files / Decisions Informed
* `DropStatus` in `enrollment_service.py` and `design-specification.md` stayed unchanged. The tradeoff is documented as a limitation in `limitations_and_followups.md`.

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* Confirmed `test_given_learner_already_dropped_when_repeating_drop_then_not_enrolled_without_change` and AC5 in `requirements-specification.md` remain aligned with `NOT_ENROLLED`.

## Prompt 14 — Construction (Step 3): Independent Assertion-Liveness Check

### 1. Prompt Used
```text
As a sanity check, I updated a few tests to manually make them fail. Give me the ones that failed.
```

### 2. Relevant Response Excerpts
`unittest` reported **4 assertion failures and 2 errors across 24 tests** (one method failed across three subtests):

| Test Method (Line) | Observed Failure / Error |
| :--- | :--- |
| `test_given_missing_or_partial_completions_when_learner_applies_then_request_is_rejected` (`test_enrollment_service.py:259`) | 3 assertion failures (`NoneCompleted`, `Partial`, `Unknown`): expected `WAITLISTED`, got `PREREQUISITE_NOT_MET` |
| `test_given_no_required_courses_when_unlisted_learner_applies_then_enrolls` (`test_enrollment_service.py:267`) | Assertion failure: expected `PREREQUISITE_NOT_MET`, got `ENROLLED` |
| `test_given_ineligible_entries_around_eligible_waiter_when_drop_then_only_prefix_removed` (`test_enrollment_service.py:295`) | `AttributeError` for `DropStatus.ENROLLED` |
| `test_given_two_leading_waiters_lose_completions_when_drop_then_both_removed_in_order` (`test_enrollment_service.py:307`) | `AttributeError` for `EnrollStatus.DROPPED` |

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted (Verification Result):** Confirmed all 4 manually broken tests failed immediately rather than passing vacuously, and that separate `EnrollStatus`/`DropStatus` enums catch cross-operation status misuse. Reverted all temporary edits afterward.

### 4. Files / Decisions Informed
* Independently validated `test_enrollment_service.py` assertion liveness at commit `8096e06` (no permanent code changes).

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* Manually injected wrong expected statuses into 4 test methods, observed the expected 4 assertion failures + 2 `AttributeError`s, reverted the temporary edits, and re-verified `Ran 24 tests in 0.003s — OK`.

## Prompt 15 — Construction (Step 3): Independent Implementation Mutation Testing

### 1. Prompt Used
```text
I just tested the assertion-liveness. Now I will also test the mutation by making some changes to the code.
```

### 2. Relevant Response Excerpts
Both manual implementation mutations were caught independently by the test suite:

| Code Mutation (Line) | Result When Tested Alone |
| :--- | :--- |
| Raised minimum capacity from `1` to `10` (`enrollment_service.py:53`) | **23 errors** (`FAILED (errors=23)`): valid offerings failed construction with `ValueError`; invalid-capacity test still passed |
| Changed waitlist insertion from `append()` to `appendleft()` (`enrollment_service.py:80`) | **9 assertion failures** (`FAILED (failures=9)`): FIFO test expected `('Z', 'A')`, got `('A', 'Z')` |

Representative output excerpt (capacity mutation):
```text
python -m unittest discover -v

    raise ValueError("Capacity must be a positive integer")
ValueError: Capacity must be a positive integer

----------------------------------------------------------------------
Ran 24 tests in 0.010s
FAILED (errors=23)
```

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted (Verification Result):** Confirmed the automated suite detects real defects in both capacity validation and FIFO queue ordering. Reverted both temporary mutations afterward.

### 4. Files / Decisions Informed
* Independently verified fault-detection strength of `test_enrollment_service.py` against `enrollment_service.py` at commit `8096e06` (no permanent code changes).

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* Manually injected and tested each mutation independently (`FAILED (errors=23)` and `FAILED (failures=9)`), restored `enrollment_service.py` to commit `8096e06`, and confirmed `python -m unittest discover -v` returned `Ran 24 tests in 0.003s — OK`.

## Prompt 16 — Cross-Cutting: Independent Review Session (Planning, Prompt Critique & Final Audit)

### 1. Prompt Used (Summarized)
```text
In a separate, independent conversation: (1) critique the AI-DLC 3-phase plan and tighten the Inception/Construction/TDD prompts with stop conditions and scope guardrails; (2) compare requirements-specification.md revisions and candidate NFR sets; (3) review design-specification.md, test_enrollment_service.py and enrollment_service.py against Acceptance Criteria 1–6.
```

### 2. Relevant Response Excerpts
* Pointed out that strict AI-DLC places technical design in Construction rather than Inception, and flagged a potential contradiction between a zero-third-party-dependency NFR and using `pytest`.
* Agreed with two earlier pushbacks: keeping the removed-learner open-seat test (Prompt 9) and not adding `ALREADY_DROPPED` (Prompt 13).
* Executed `python3 -m unittest discover -v` on the uploaded `enrollment_service.py` and `test_enrollment_service.py` (`Python 3.11.2`):
```text
Ran 24 tests in 0.002s

OK
```
* Raised non-blocking style nitpicks (CRLF line-ending normalization, an extra `available_seats == 0` guard) and suggested a `caplog` observability test.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Strict AI-DLC boundaries (behavioral spec in Inception, technical design + TDD in Construction); stdlib `unittest` for zero third-party dependencies; keeping the removed-learner open-seat test; adding explicit Windows command guidance (`python` / `py`) to `README.md`.
* **Rejected:**
  * Moving technical design choices (`ValueError`, `pytest`) backward into the Inception requirements spec.
  * Adding a `caplog` observability test dependency, to stay proportionate to AC1–AC6.
  * The non-blocking style nitpicks (CRLF normalization and the extra `available_seats == 0` guard).

### 4. Files / Decisions Informed
* Shaped the prompts, `requirements-specification.md`, `design-specification.md`, `test_enrollment_service.py`, `limitations_and_followups.md`, `README.md`, and this record.

### 5. Gaps Identified by Me in the AI Response
* None beyond the rejected items above.

### 6. Verification of AI-Assisted Changes Done by Me
* Audited every entry in this record against `git log --graph --oneline` (`9b6ea7d` → `1a0377a` → `0ba8653` → `de14c8e` → `8bd321f` → `8096e06`) and my own local `unittest` runs, so each recorded claim reflects an execution I observed.

## Prompt 17 — Operations: Full Codebase Security, Secrets & Completeness Scan

### 1. Prompt Used (Summarized)
```text
Scan the entire codebase and all six local Git commits for vulnerabilities (such as exposed secrets or learner PII), redundant code, completeness gaps, and any other inefficiencies against the assessment brief.
```

### 2. Relevant Response Excerpts
* Reviewed the entire `course-registration` project, all six local commits (`9b6ea7d` through `8096e06`), and the assessment brief.
* Found **no hardcoded credentials or learner PII** in the source files, tests, or scanned Git history.
* **Gap identified (`str` as `Collection[str]`):** Because Python's `str` implements `Collection[str]`, passing a bare string passes type hints with unintended behavior:
  * `frozenset("CS101")` splits into individual characters `{"C", "S", "1", "0"}`.
  * A `completions` value of `"CS101"` makes `"CS" in "CS101"` evaluate to `True`, causing eligibility to match by substring.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted (Documented as Limitation):** Accepted the secrets/PII clearance and recorded both bare-string `Collection[str]` behaviors explicitly in `limitations_and_followups.md` rather than adding unrequested runtime type guards outside the frozen spec.

### 4. Files / Decisions Informed
* Updated `limitations_and_followups.md` and confirmed repository data hygiene prior to pushing.

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* Verified `limitations_and_followups.md` accurately documents both `frozenset("CS101")` and `"CS" in "CS101"` bare-string behaviors and confirmed zero secrets or PII exist across commits `9b6ea7d`–`8096e06`.

## Prompt 18 — Operations: Full Codebase NFR Scan

### 1. Prompt Used (Summarized)
```text
Perform an NFR scan of the entire codebase against the stated non-functional requirements.
```

### 2. Relevant Response Excerpts
* Confirmed `enrollment_service.py` meets its stated non-functional requirements for sequential, in-memory use.
* Identified that the main weakness at scale is waitlist insertion/membership scanning (`O(n)` on `deque`), and noted that concurrent access, restart recovery, and production monitoring would require additional work before deploying as a shared service.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Accepted:** Accepted the NFR audit findings and confirmed every identified scale and production gap is captured under **Follow-up Risks** in `limitations_and_followups.md`.

### 4. Files / Decisions Informed
* Validated `enrollment_service.py` against `requirements-specification.md` and aligned `limitations_and_followups.md`.

### 5. Gaps Identified by Me in the AI Response
* None.

### 6. Verification of AI-Assisted Changes Done by Me
* Cross-checked the NFR scan results against the 3 NFRs in `requirements-specification.md` and the Follow-up Risks section in `limitations_and_followups.md` (including `O(n)` waitlist scan, lack of performance/stress testing, concurrency, durability, authN/authZ, unbounded waitlist growth, and observability).

## Prompt 19 — Operations: Validate the Published Repository

### 1. Prompt Used

```text
Setup the following codebase and execute the test and the service.
https://github.com/SolKumar/course-registration.git
```

### 2. Relevant Response Excerpts

* Cloned and set up `main` at commit `f9edb4a`. The project uses only the Python standard library, so no dependency installation was needed. The clone had a clean working tree. [course-registration on GitHub](https://github.com/SolKumar/course-registration)
* Ran `python -m unittest discover -v` with Python 3.13.3. All 24 tests passed.
* Ran the in-memory service using the README example. L-101 took the only seat, and L-102 and L-103 joined the waitlist in that order. After L-102 lost prerequisite eligibility, dropping L-101 removed L-102 from the waitlist and promoted L-103. The final state had L-103 enrolled and an empty waitlist. All assertions passed.

### 3. Was the Suggestion Accepted / Rejected / Edited

* **Accepted** the passing test run and README example as evidence that the published checkout could be set up and run using the documented steps. The run prompted no code changes.

### 4. Files / Decisions Informed

* Validated the setup instructions and usage example in `README.md` against `enrollment_service.py` and `test_enrollment_service.py`. Recorded the outcome in `docs/ai_prompt_and_use_record.md`.

### 5. Gaps Identified by Me in the AI Response

* The original response linked to the local checkout. This record links to the GitHub repository so readers can open it from GitHub.

### 6. Verification of AI-Assisted Changes Done by Me

* A follow-up local run on Python 3.13.3 reproduced the result. All 24 tests passed, and the README example ended with only L-103 enrolled and an empty waitlist. The implementation, tests, and README example matched those at `f9edb4a`.

## Prompt 20 — Operations: Draft README, Prompt Record, and Limitations (late entry)

> *Logged after the fact: this prompt was run when the docs were first drafted, before commits `4e6349b`–`f9edb4a`, and added to this record afterwards.*

### 1. Prompt Used

```text
Create drafts for the following 3 based on our conversations in this chat:
1. README.md that describes Brief setup and run instructions, including the commands used to execute the tests.
2. An AI prompt and use record containing the prompts used, relevant response excerpts or summaries, how
   suggestions were accepted, edited, or rejected, and the files or decisions they informed
3. A concise summary of limitations or follow-up risks discovered within scope.
Place the ai prompt use and limitations files under docs while README stays in the root.
```

### 2. Relevant Response Excerpts
* Drafted `README.md` (setup, test commands, usage example), `docs/ai_prompt_and_use_record.md` (drafted from the chat history), and `docs/limitations_and_followups.md`.
* The first draft of the record omitted two prompts from the chat history.

### 3. Was the Suggestion Accepted / Rejected / Edited
* **Edited:** I added context on individual decisions, supplied the two prompts the draft had skipped (the agent then added them), and added the verification I performed, which the agent could not know. The record was AI-drafted, then corrected by me.

### 4. Files / Decisions Informed
* `README.md`, `docs/ai_prompt_and_use_record.md`, `docs/limitations_and_followups.md`.

### 5. Gaps Identified by Me in the AI Response
* The agent did not know how I had validated its output, and it skipped two prompts.

### 6. Verification of AI-Assisted Changes Done by Me
* Read each of the 3 output files and added prompts it had forgotten