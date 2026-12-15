# Course Waitlist Service (Scoped Assessment Slice)

Implements enrollment, dropping, and FIFO waitlist promotion for a single course offering with prerequisite enforcement and thread-safe in-memory state.

## Repository Contents
- `course_offering.py` — Bounded single-offering registration, drop, and FIFO waitlist-promotion logic.
- `test_course_offering.py` — Automated unit and concurrency tests covering core workflows and edge cases.
- `DESIGN.md` — Service boundary, data model, invariants, concurrency/persistence approach, and trade-offs.
- `AI_USAGE_LOG.md` — Record of AI prompts, response summaries, review decisions, and verification evidence.
- `RUBRIC.md` — Self-defined weighted 4-point evaluation rubric and submission self-assessment.
- `README.md` — Setup instructions, test commands, scope boundaries, and limitations.
  

## Setup & Run Instructions

### Prerequisites
- macOS / Linux / Windows with **Python 3.9+** installed (`python3 --version`). No third-party packages are required.

### Run Automated Tests
From the project root directory:

```bash
python3 -m unittest discover -v
```

## Scope, Manual Review & Limitations
- **Single offering only:** Built for one course offering's enroll, drop, and FIFO waitlist-promotion workflow; does not include a UI, catalog, payments, auth, multi-term scheduling, or an external database.
- **In-memory state only:** Data is held in memory during process execution and is not persisted across restarts.
- **Ineligible learner & prerequisite policy:** Ineligible learners are rejected on enrollment (`INELIGIBLE`); if a learner on the waitlist lacks prerequisites when promotion runs, they are skipped and removed from the waitlist. Duplicate `enroll()` requests do not overwrite saved learner prerequisite data; `update_learner_courses()` is used for explicit prerequisite updates.
- **Manual review:** Code, edge cases, documentation, and test results were manually reviewed and verified locally without credentials, secrets, or sensitive personal data.
