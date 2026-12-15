from collections import deque
from dataclasses import dataclass
import threading
from typing import Deque, Dict, FrozenSet, List, Optional, Set


@dataclass(frozen=True)
class Learner:
    learner_id: str
    completed_courses: FrozenSet[str] = frozenset()


@dataclass(frozen=True)
class ActionResult:
    success: bool
    status: str
    message: str
    promoted_learner_id: Optional[str] = None


class CourseOffering:
    """
    Bounded course-registration service slice for a single course offering.
    Supports enrollment, dropping, and FIFO waitlist promotion with strict
    prerequisite enforcement.
    """

    def __init__(
        self,
        course_id: str,
        capacity: int,
        prerequisites: Optional[Set[str]] = None,
    ) -> None:
        if not course_id or not course_id.strip():
            raise ValueError("course_id must be non-empty")
        if (
            isinstance(capacity, bool)
            or not isinstance(capacity, int)
            or capacity <= 0
        ):
            raise ValueError("capacity must be greater than 0")
        if isinstance(prerequisites, str):
            raise ValueError(
                "prerequisites must be a collection of course ids, not a single string"
            )
        prerequisite_ids = tuple(prerequisites or ())
        if any(
            not isinstance(course_id, str) or not course_id.strip()
            for course_id in prerequisite_ids
        ):
            raise ValueError("prerequisites must be non-empty strings")

        self.course_id: str = course_id.strip()
        self.capacity: int = capacity
        self.prerequisites: FrozenSet[str] = frozenset(prerequisite_ids)

        self._enrolled: Set[str] = set()
        self._waitlist: Deque[str] = deque()
        self._waitlist_set: Set[str] = set()
        self._learners: Dict[str, Learner] = {}
        # RLock allows safe re-entry if a locked operation calls another locked method.
        self._lock = threading.RLock()

    def is_eligible(self, learner: Learner) -> bool:
        return self.prerequisites.issubset(learner.completed_courses)

    def enroll(self, learner: Learner) -> ActionResult:
        if (
            not isinstance(learner, Learner)
            or not isinstance(learner.learner_id, str)
            or not learner.learner_id.strip()
            or not isinstance(
                learner.completed_courses, (set, frozenset, tuple, list)
            )
            or not all(
                isinstance(course_id, str)
                for course_id in learner.completed_courses
            )
        ):
            return ActionResult(
                success=False,
                status="INVALID_REQUEST",
                message=(
                    "Learner must have a non-empty string ID and string course IDs."
                ),
            )

        with self._lock:
            learner_id = learner.learner_id.strip()
            normalized = Learner(
                learner_id=learner_id,
                completed_courses=frozenset(learner.completed_courses),
            )

            if learner_id in self._enrolled:
                return ActionResult(
                    success=False,
                    status="ALREADY_ENROLLED",
                    message=f"Learner '{learner_id}' is already enrolled.",
                )

            if learner_id in self._waitlist_set:
                return ActionResult(
                    success=False,
                    status="ALREADY_WAITLISTED",
                    message=f"Learner '{learner_id}' is already on the waitlist.",
                )

            if not self.is_eligible(normalized):
                missing = sorted(self.prerequisites - normalized.completed_courses)
                return ActionResult(
                    success=False,
                    status="INELIGIBLE",
                    message=(
                        f"Learner '{learner_id}' missing prerequisites: "
                        f"{', '.join(missing)}."
                    ),
                )

            self._learners[learner_id] = normalized

            if len(self._enrolled) < self.capacity:
                self._enrolled.add(learner_id)
                return ActionResult(
                    success=True,
                    status="ENROLLED",
                    message=f"Learner '{learner_id}' enrolled in {self.course_id}.",
                )

            self._waitlist.append(learner_id)
            self._waitlist_set.add(learner_id)
            return ActionResult(
                success=True,
                status="WAITLISTED",
                message=f"Course full; learner '{learner_id}' added to waitlist.",
            )

    def drop(self, learner_id: str) -> ActionResult:
        if not isinstance(learner_id, str) or not learner_id.strip():
            return ActionResult(
                success=False,
                status="INVALID_REQUEST",
                message="Non-empty learner_id is required.",
            )

        with self._lock:
            clean_id = learner_id.strip()

            if clean_id not in self._enrolled:
                return ActionResult(
                    success=False,
                    status="NOT_ENROLLED",
                    message=f"Learner '{clean_id}' is not currently enrolled.",
                )

            self._enrolled.remove(clean_id)
            promoted_id = self._promote_next_eligible()

            if promoted_id:
                return ActionResult(
                    success=True,
                    status="DROPPED_AND_PROMOTED",
                    message=(
                        f"Learner '{clean_id}' dropped; "
                        f"learner '{promoted_id}' promoted from waitlist."
                    ),
                    promoted_learner_id=promoted_id,
                )

            return ActionResult(
                success=True,
                status="DROPPED",
                message=f"Learner '{clean_id}' dropped; no eligible waitlisted learner promoted.",
            )

    def update_learner_courses(
        self, learner_id: str, completed_courses: Set[str]
    ) -> None:
        """Updates a known learner's completed courses (e.g., if status changes)."""
        if not isinstance(learner_id, str) or not learner_id.strip():
            return
        if not isinstance(completed_courses, (set, frozenset, tuple, list)) or not all(
            isinstance(course_id, str) for course_id in completed_courses
        ):
            return

        with self._lock:
            clean_id = learner_id.strip()
            if clean_id in self._learners:
                self._learners[clean_id] = Learner(
                    learner_id=clean_id,
                    completed_courses=frozenset(completed_courses),
                )

    def _promote_next_eligible(self) -> Optional[str]:
        while self._waitlist and len(self._enrolled) < self.capacity:
            candidate_id = self._waitlist.popleft()
            self._waitlist_set.discard(candidate_id)

            candidate = self._learners.get(candidate_id)
            if candidate is not None and self.is_eligible(candidate):
                self._enrolled.add(candidate_id)
                return candidate_id
            # Ineligible candidate is skipped and removed from the waitlist.
        return None

    @property
    def enrolled_count(self) -> int:
        with self._lock:
            return len(self._enrolled)

    @property
    def available_seats(self) -> int:
        with self._lock:
            return self.capacity - len(self._enrolled)

    @property
    def enrolled_learners(self) -> List[str]:
        with self._lock:
            return sorted(self._enrolled)

    @property
    def waitlist_order(self) -> List[str]:
        with self._lock:
            return list(self._waitlist)