# AI Usage & Verification Log

No credentials, secrets, or sensitive personal data were included in any prompts or outputs.

## Entry 1: Initial Architecture, Implementation, and Test Suite
- **Prompt Summary:** Asked for step-by-step guidance to implement a single-offering course waitlist feature in Python with FIFO promotion, prerequisite checks, skipping ineligible learners on promotion, and unit/concurrency tests.
- **AI Response Summary:** Provided `CourseOffering` with `deque` FIFO queue and `RLock` synchronization, plus `unittest` cases covering capacity, duplicates, FIFO promotion, prerequisite failures, invalid/repeated drops, and concurrent enrollments.
- **Decision:** **Accepted (with review).** Reviewed the enrollment, drop, and promotion state transitions against all acceptance criteria.
- **Verification:** Ran `python3 -m unittest discover -v` locally on macOS and confirmed the test suite passed.

## Entry 2: Code Review Bug Fix (Duplicate Request Overwriting Waitlisted Learner Prerequisites)
- **Prompt Summary:** Traced `enroll()` and identified that duplicate requests for a waitlisted learner could overwrite `self._learners[learner_id]` before checking for `ALREADY_WAITLISTED`, potentially causing an eligible learner to be skipped on promotion.
- **AI Response Summary:** Confirmed the bug and provided a fix moving `self._learners[learner_id] = normalized` after duplicate and eligibility guards, along with a regression test (`test_duplicate_waitlist_request_does_not_overwrite_prerequisites`).
- **Decision:** **Accepted and applied.** Updated `course_offering.py` and `test_course_offering.py` so rejected duplicate `enroll()` calls do not mutate stored prerequisite records, while explicit `update_learner_courses()` calls still update eligibility as intended.
- **Verification:** Re-ran `python3 -m unittest discover -v` locally on macOS and confirmed all 8 tests pass (`OK`).

## Entry 3: Documentation Drafting
- **Prompt Summary:** Requested beginner-friendly setup instructions and Markdown documentation covering design invariants, assumptions, and limitations.
- **AI Response Summary:** Generated structured drafts for `README.md` and `DESIGN.md`.
- **Decision:** **Accepted / Edited for accuracy.** Verified all method names, status codes, and policy choices match `course_offering.py` and `test_course_offering.py`.
- **Verification:** Cross-checked documented behavior directly against the code and test assertions.