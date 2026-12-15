# Course Waitlist Service

A thread-safe, in-memory Python service for managing course seat enrollment, prerequisite enforcement, and FIFO waitlist promotion for a single course offering. Built using only the Python standard library with zero external dependencies.

---

## Repository Structure

- `course_offering.py` — Core domain models (`Learner`, `ActionResult`) and `CourseOffering` service managing enrollment, drops, prerequisite validation, FIFO waitlist promotion, and thread-safe state transitions.
- `test_course_offering.py` — 22 focused unit and concurrency tests covering enrollment, malformed input, capacity limits, FIFO promotion, ineligible waitlist handling, duplicate requests, and concurrent access.
- `DESIGN.md` — Architecture overview, scope boundaries, concurrency model, invariants, and trade-offs.
- `AI_USAGE_LOG.md` — Record of AI-assisted work, human review decisions, and verification evidence.
- `RUBRIC.md` — Local reference rubric; the supplied assessment scorecard was not available.
- `README.md` — Project overview, repository structure, and local verification instructions.

---

## Core Capabilities

- **Seat Capacity Enforcement:** Enrolls eligible learners up to `capacity` and places additional eligible learners onto a FIFO waitlist (`collections.deque` paired with a mirror `set` for $O(1)$ membership checks).
- **Prerequisite Validation:** Verifies required `prerequisites` both upon initial `enroll()` and again during waitlist promotion (`_promote_next_eligible()`). Ineligible waitlisted learners are skipped and removed so they do not block eligible learners behind them.
- **Non-Mutating Duplicate & Invalid Handling:** Rejects blank inputs (`INVALID_REQUEST`), duplicate enrollments (`ALREADY_ENROLLED`), and duplicate waitlist requests (`ALREADY_WAITLISTED`) without mutating existing learner or enrollment state.
- **Explicit Prerequisite Updates:** Provides `update_learner_courses()` to update a learner's completed courses cleanly under lock.
- **Thread Safety:** Serializes all state reads and mutations with `threading.RLock`.

---

## Prerequisites & Setup

- **Python:** Python 3.9+ (uses standard library modules only: `threading`, `collections`, `dataclasses`, `typing`, `unittest`)
- **External Dependencies:** None

From the project root, run the focused test suite:

```bash
python3 -m unittest discover -v
```

No packages need to be installed.

## Limitations

- This implementation stores state in memory; enrollment and waitlist data do not survive process restarts.
- The lock protects state only within one process; it does not coordinate multiple processes or machines.
- The concurrency guarantee is verified by a race test that deliberately widens a timing window with `time.sleep`, so it is probabilistic evidence, not a proof.
- A waitlisted learner cannot leave the queue through `drop()`; it returns `NOT_ENROLLED`.
- An ineligible learner is skipped and removed when reached during promotion, but the drop result does not report that removal.
- `update_learner_courses()` silently ignores unknown or malformed learner IDs and malformed course sets.
- “Enroll only once” means one active enrollment or waitlist entry at a time; a learner who drops may enroll again.
- The service handles a single offering and has no persistence, API, authentication, or frontend layer.