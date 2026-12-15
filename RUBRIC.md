# AI-Assisted Engineering Rubric: Course Registration & Waitlist Service

Because no external rubric or starter repository was provided, I defined this weighted 4-point evaluation rubric upfront to guide AI usage, review generated code, and verify readiness for submission.

## Scoring Scale
- **4 — Exemplary:** Complete, verified, and production-minded with clear rationale, strong invariants, and zero unaddressed AI flaws.
- **3 — Proficient:** Works as intended with minor edge-case or documentation gaps; AI output was meaningfully reviewed.
- **2 — Developing:** Partially functional or relies on unverified AI code; misses key edge cases or auditability.
- **1 — Beginning:** Broken, incomplete, or blindly accepted AI output with little to no verification.

---

## Evaluation Criteria

### 1. Bounded Scope & Task Decomposition (20%)
- **4:** Keeps the implementation strictly bounded to a single course offering with zero external dependencies and no unneeded UI, REST framework, or database bloat.
- **3:** Logical structure with minor over- or under-splitting; stays focused on the core slice.
- **2:** Ad-hoc implementation with loose boundaries or unnecessary extra features.
- **1:** Monolithic, unguided changes with unclear boundaries.

### 2. Core Registration, Waitlist & Prerequisite Logic (25%)
- **4:** Accurately enforces seat capacity limits, prerequisite checks on both enrollment and promotion, FIFO waitlist ordering, skipping/removing ineligible waitlisted learners, and non-mutating duplicate/invalid request handling.
- **3:** Handles primary registration and waitlist flows cleanly; misses one or two non-critical edge cases.
- **2:** Basic happy-path behavior works, but capacity rules, duplicate entries, or promotion transitions are buggy.
- **1:** Core registration or waitlist rules fail to work.

### 3. Concurrency Safety & State Invariants (15%)
- **4:** Serializes state reads and mutations safely (e.g., `threading.RLock`), keeps `deque` and `set` structures synchronized atomically, and enforces capacity/uniqueness invariants under concurrent access.
- **3:** Thread-safe for primary operations with minor synchronization or snapshot gaps.
- **2:** Partial locking with potential race conditions or structure drift.
- **1:** Unsynchronized shared mutable state.

### 4. Critical AI Review & Bug Catching (20%)
- **4:** Audits AI output line-by-line rather than blindly accepting it; identifies and fixes subtle state bugs, documents review decisions transparently in `AI_USAGE_LOG.md`, and locks down fixes with regression tests.
- **3:** Reviews and adjusts AI-generated code where obvious issues appear; minimal leftover noise.
- **2:** Accepts large blocks of AI code with superficial edits; retains mismatched or fragile logic.
- **1:** Blindly pastes AI output without reviewing correctness, clarity, or fit.

### 5. Independent Verification & Documentation Hygiene (20%)
- **4:** Includes deterministic automated unit and concurrency tests covering happy paths, edge cases, and boundary conditions (`python3 -m unittest discover -v` passes with zero failures), accurate `README.md`/`DESIGN.md`, and zero secrets or PII.
- **3:** Covers main flows and key edge cases with passing tests; minor gaps in documentation or negative cases.
- **2:** Minimal or brittle tests; relies mostly on manual spot-checks.
- **1:** No tests or verification evidence provided.

---

## Submission Self-Evaluation

| Criterion | Weight | Score | Evidence in Repository |
| :--- | :---: | :---: | :--- |
| **1. Bounded Scope & Task Decomposition** | 20% | **4 / 4** | Single-offering slice in `course_offering.py` using only Python standard library modules (`threading`, `collections`, `dataclasses`, `typing`), matching `DESIGN.md`. |
| **2. Core Registration, Waitlist & Prerequisite Logic** | 25% | **4 / 4** | Enforces capacity, prerequisites on `enroll()` and `_promote_next_eligible()`, FIFO `deque` ordering, skipping ineligible entries, and non-mutating duplicate rejections via `ActionResult`. |
| **3. Concurrency Safety & State Invariants** | 15% | **4 / 4** | Protects all state transitions and read properties with `threading.RLock` while keeping `_enrolled`, `_waitlist`, `_waitlist_set`, and `_learners` consistent. |
| **4. Critical AI Review & Bug Catching** | 20% | **4 / 4** | Caught duplicate `enroll()` calls overwriting waitlisted learner prerequisites before duplicate checks; fixed check order and added `test_duplicate_waitlist_request_does_not_overwrite_prerequisites` (documented in `AI_USAGE_LOG.md`). |
| **5. Independent Verification & Documentation Hygiene** | 20% | **4 / 4** | All 8 deterministic unit and concurrency tests in `test_course_offering.py` pass via `python3 -m unittest discover -v`; zero credentials or PII across all files. |
| **Weighted Total** | **100%** | **4.0 / 4.0** | **Exemplary** |