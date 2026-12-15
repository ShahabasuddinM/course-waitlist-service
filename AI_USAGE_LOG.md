# AI Usage Log

## Overview
- **Project:** Course Waitlist Service (Scoped Assessment Slice)
- **Repository:** `course-waitlist-service` (`course_offering.py`, `test_course_offering.py`, `DESIGN.md`, `README.md`, `RUBRIC.md`, `AI_USAGE_LOG.md`)
- **Evaluation Criteria:** `RUBRIC.md` is a locally written review aid; the supplied scorecard `Course-Registration-Rubric-Score.md` was not available.
- **AI Collaboration Approach:** Used AI as an iterative coding and documentation assistant under human architectural direction, line-by-line code review, and deterministic unit/concurrency verification.
- **Privacy & Security Hygiene:** Zero API keys, credentials, proprietary company data, or sensitive personal identifiers were shared in prompts or committed to this repository.

---

## Detailed AI Interaction Log

### Entry 1 — Scope Framing & Core Domain Design (`course_offering.py`)
- **Objective:** Establish a minimal, zero-dependency Python service for a single course offering supporting registration, dropping, FIFO waitlist promotion, and prerequisite enforcement.
- **Prompt Summary (not verbatim):** Asked AI to design a thread-safe `CourseOffering` class with structured return values (`ActionResult`), immutable learner snapshots (`Learner`), and no third-party dependencies or frontend/database overhead.
- **AI Response Summary:** Proposed `Learner` (using `FrozenSet[str]` for `completed_courses`), `ActionResult` (carrying `success`, `status`, `message`, and `promoted_learner_id`), and `CourseOffering` backed by `threading.RLock`, `collections.deque`, `set`, and `dict`.
- **Human Review & Decision:**
  - **Accepted:** Pairing `deque` (for $O(1)$ FIFO `popleft()` promotions) with a mirror `set` (`_waitlist_set` for $O(1)$ membership checks) under `threading.RLock` so seat capacity checks, state mutations, and promotions happen atomically.
  - **Accepted:** Re-checking prerequisites at promotion time (`_promote_next_eligible()`) and skipping/removing ineligible waitlisted learners so an unqualified learner never blocks eligible learners behind them.
  - **Constrained:** Explicitly kept multi-offering coordination, persistence, and HTTP/UI layers out of scope so the implementation stays focused, testable, and faithful to the minimal-service requirement.
- **Verification:** Validated happy-path enrollment, capacity limits, prerequisite rejection, and FIFO promotion behaviors.

---

### Entry 2 — Critical Bug Catch: Duplicate Waitlist Request Overwriting Prerequisites
- **Objective:** Audit edge cases around duplicate `enroll()` requests and learner prerequisite state integrity.
- **Prompt Summary (not verbatim):** Asked AI to review duplicate enrollment handling when a learner is already waitlisted and generate a regression test ensuring duplicate requests do not corrupt stored prerequisites.
- **AI Response Summary:** During manual code inspection of the initial draft, I noticed `self._learners[learner_id]` was updated *before* checking whether `learner_id` was already in `self._waitlist_set`. As a result, a duplicate `enroll()` payload carrying stale or incomplete `completed_courses` could overwrite a waitlisted learner's valid prerequisites and cause them to be wrongly skipped during promotion.
- **Human Review & Decision:**
  - **Rejected early mutation order:** Moved duplicate checks (`ALREADY_ENROLLED` and `ALREADY_WAITLISTED`) ahead of any write to `self._learners` so rejected duplicate requests are strictly non-mutating.
  - **Preserved explicit update path:** Kept `update_learner_courses()` as the sole intentional path for modifying a learner's completed courses.
  - **Added regression test:** Added `test_duplicate_waitlist_request_does_not_overwrite_prerequisites` in `test_course_offering.py` to lock in this invariant.
- **Verification:** Confirmed the regression scenario fails under the original ordering and passes after moving duplicate checks ahead of state writes.

---

### Entry 3 — Automated Test Suite Construction (`test_course_offering.py`)
- **Objective:** Build deterministic unit and concurrency tests covering normal flows, edge cases, and multi-threaded safety using only `unittest`.
- **Prompt Summary (not verbatim):** Requested comprehensive `unittest` coverage for enrollment, capacity transitions, FIFO promotion, skipping ineligible waitlisted learners, duplicate non-mutation, invalid inputs/drops, prerequisite updates, and concurrent access.
- **AI Response Summary:** Generated 8 targeted test methods exercising single-thread state transitions and multi-threaded concurrent operations.
- **Human Review & Decision:**
  - Reviewed each test case to verify assertions check both `ActionResult` fields (`success`, `status`, `promoted_learner_id`) and internal state consistency (`enrolled_count`, `available_seats`, `enrolled_learners`, `waitlist_order`).
  - Verified tests rely strictly on deterministic assertions without flaky timing dependencies.
- **Decision:** Accepted the focused coverage and subsequently extended it for malformed inputs, invalid capacity, and race detection.
- **Verification at that stage:** Executed `python3 -m unittest discover -v`; the original 8 tests passed with 0 errors and 0 failures.

---

### Entry 4 — Rubric & Documentation Alignment (`DESIGN.md`, `README.md`, `RUBRIC.md`, `AI_USAGE_LOG.md`)
- **Objective:** Define explicit evaluation criteria (`RUBRIC.md`) and ensure repository documentation transparently communicates architectural trade-offs, scope boundaries, and AI supervision.
- **Prompt Summary (not verbatim):** Created a weighted 4-point evaluation rubric (`RUBRIC.md`) and aligned `DESIGN.md`, `README.md`, and `AI_USAGE_LOG.md` with the final 6-file repository structure.
- **AI Response Summary:** Produced structured rubric criteria and aligned documentation files covering service boundaries, data invariants, concurrency model, and known limitations.
- **Human Review & Decision:** Cross-checked every method name, status code, and file reference across `README.md`, `DESIGN.md`, `RUBRIC.md`, and `AI_USAGE_LOG.md` against the actual codebase so there is zero drift between documentation and implementation.
- **Decision:** Accepted the documentation structure; the supplied external scorecard was not available, so the self-score table was removed rather than presented as an official score.
- **Verification:** Line-by-line review of all 6 repository files before final commit.

### Entry 5 — Follow-up Input Validation, Concurrency Test, and Documentation
- **Prompt (verbatim excerpts from the current task):**

  > Step 4: Handle bad input cleanly (criterion 5)
  > Right now a numeric ID or completed_courses=None raises an exception instead of returning INVALID_REQUEST.

  > Step 5: Make the concurrency test prove something
  > The current test passed 500 out of 500 runs with the lock removed. Add this test, which widens the timing window so a missing lock shows up:

  > Step 6: Add the missing documentation
  > Rename the README.md section to "Limitations" so it's easy to find.

  > Step 7: Final check
  > Run python3 -m unittest discover -v. Expect 9 or 10 tests, all OK.

- **AI response summary:** Implemented defensive request and capacity validation, added focused malformed-input and capacity tests, added the requested slow-set race test, updated limitations and rubric documentation, and checked the race test with the service lock replaced at runtime by `nullcontext`.
- **Decision:** Accepted the validation and documentation requests. Extended the requested malformed-input guard to reject non-string completed-course entries as well. Added a capacity-validation test in addition to the requested malformed-request test. Accepted the slow-set test only after it passed with the lock and failed in the lockless check (12 enrolled instead of the required 5). Did not recreate prior prompts, assign a self-score, or claim the supplied scorecard was present.
- **Files/decisions informed:** `course_offering.py` (input and capacity validation), `test_course_offering.py` (malformed request, capacity, and race tests), `README.md` (run instructions and limitations), `DESIGN.md` (skip-and-remove trade-off), `RUBRIC.md` (scorecard availability and test count), and this log.
- **Verification:** `python3 -m unittest discover -v` on Python 3.9.6; all 11 tests passed. The lockless race-test run failed as expected with `AssertionError: 12 != 5`. A project scan for credential-like terms returned no matches.

---

## Verification Evidence Summary
- **Command Executed:** `python3 -m unittest discover -v`
- **Environment:** Python 3.9.6; Python standard library only (zero external packages installed)
- **Result:** All 11 unit and concurrency tests passed (`OK`):

  ```text
  test_concurrent_enrollments_never_exceed_capacity_under_race (test_course_offering.TestCourseOffering) ... ok
  test_concurrent_enrollments_preserve_capacity_and_fifo_invariants (test_course_offering.TestCourseOffering) ... ok
  test_drop_promotes_earliest_eligible_fifo (test_course_offering.TestCourseOffering) ... ok
  test_duplicate_enrollment_and_waitlist_requests_do_not_duplicate (test_course_offering.TestCourseOffering) ... ok
  test_duplicate_waitlist_request_does_not_overwrite_prerequisites (test_course_offering.TestCourseOffering) ... ok
  test_enroll_succeeds_when_capacity_available_and_eligible (test_course_offering.TestCourseOffering) ... ok
  test_enroll_waitlists_when_course_full (test_course_offering.TestCourseOffering) ... ok
  test_invalid_and_repeated_drops_do_not_corrupt_state (test_course_offering.TestCourseOffering) ... ok
  test_invalid_capacities_are_rejected (test_course_offering.TestCourseOffering) ... ok
  test_malformed_requests_return_invalid_request (test_course_offering.TestCourseOffering) ... ok
  test_prerequisite_failure_rejected_and_ineligible_skipped_on_promotion (test_course_offering.TestCourseOffering) ... ok

  ----------------------------------------------------------------------
  Ran 11 tests in 0.030s

  OK
  ```