# Design Specification: Course Waitlist

## 1. Service Boundary
This module implements a bounded registration slice for **one course offering** (`CourseOffering`), handling:
- Enrolling an eligible learner when capacity is available
- Adding an eligible learner to a FIFO waitlist when at full capacity
- Dropping an enrolled learner and promoting the earliest eligible waitlisted learner
- Rejecting invalid requests, duplicate enrollments/waitlist entries, and ineligible learners

Out of scope: frontend UI, course catalog, payments, identity/auth integrations, multi-term registration, deployment pipelines, or external databases.

## 2. Data Model & Interfaces
- `Learner(learner_id: str, completed_courses: FrozenSet[str])`: Represents a learner and their completed prerequisite course IDs.
- `ActionResult(success: bool, status: str, message: str, promoted_learner_id: Optional[str])`: Structured outcome returned by `enroll` and `drop`.
- `CourseOffering(course_id: str, capacity: int, prerequisites: Optional[Set[str]])`:
  - `enroll(learner: Learner) -> ActionResult`
  - `drop(learner_id: str) -> ActionResult`
  - `update_learner_courses(learner_id: str, completed_courses: Set[str]) -> None`
  - Read properties: `enrolled_count`, `available_seats`, `enrolled_learners`, `waitlist_order`

### Action result status codes

| Status | Meaning |
| --- | --- |
| `ENROLLED` | Learner met prerequisites and took an available seat. |
| `WAITLISTED` | Learner met prerequisites but the offering was full. |
| `ALREADY_ENROLLED` | Learner already has an active enrollment. |
| `ALREADY_WAITLISTED` | Learner already has a waitlist entry. |
| `INELIGIBLE` | Learner has not completed all prerequisites. |
| `INVALID_REQUEST` | Request contains an invalid or empty identifier or learner data. |
| `NOT_ENROLLED` | Drop target is not currently enrolled, including waitlisted learners. |
| `DROPPED` | Enrollment was removed and no eligible waitlisted learner was promoted. |
| `DROPPED_AND_PROMOTED` | Enrollment was removed and an eligible waitlisted learner was promoted. |

## 3. Invariants & Business Rules
- **Capacity invariant:** `0 <= len(_enrolled) <= capacity` at all times.
- **Uniqueness invariant:** A learner ID cannot appear twice in `_enrolled` or `_waitlist`, nor be both enrolled and waitlisted simultaneously.
- **Prerequisites & ineligible waitlist policy:** A learner must have all `prerequisites` in `completed_courses` to enroll. Ineligible learners are rejected on `enroll` (`INELIGIBLE`). During waitlist promotion (`_promote_next_eligible`), if the learner at the front of the FIFO queue is not eligible, they are **skipped and removed from the waitlist** so promotion continues to the next eligible learner in FIFO order.
- **Duplicate & invalid handling:**
  - Re-enrolling an already enrolled learner returns `ALREADY_ENROLLED` without duplicating records or mutating saved learner prerequisite data.
  - Re-enrolling an already waitlisted learner returns `ALREADY_WAITLISTED` without duplicating queue entries or mutating saved learner prerequisite data.
  - Explicit prerequisite updates happen via `update_learner_courses()`.
  - Dropping a non-enrolled learner or empty ID returns `NOT_ENROLLED` or `INVALID_REQUEST` without modifying capacity or waitlist state.

## 4. Concurrency & Persistence Approach
- **Persistence:** In-memory data structures (`set`, `collections.deque`, `dict`) for fast, self-contained local execution and testing.
- **Concurrency:** Because no starter project was supplied, a re-entrant lock (`threading.RLock`) was added around state reads and mutations so `enroll`, `drop`, and promotion execute atomically under concurrent calls.
- The concurrency guarantee is verified by a race test that deliberately widens a timing window with `time.sleep`, so it is probabilistic evidence, not a proof.
- Promotion re-checks eligibility using the learner's courses stored at enroll time or the last `update_learner_courses` call.

## 5. Key Assumptions & Trade-offs
- **In-memory vs. database:** Chosen to keep setup zero-dependency and focused on domain/concurrency logic; trade-off is lack of durability across restarts.
- **Skipping ineligible learners on promotion:** Chosen over holding the queue or adding a configurable policy engine so an ineligible learner does not block eligible learners behind them. The trade-off is permanent loss of their queue position: they are removed when reached, and the drop result does not report the removal.