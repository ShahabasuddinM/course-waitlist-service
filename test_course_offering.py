from concurrent.futures import ThreadPoolExecutor
import time
import unittest

from course_offering import CourseOffering, Learner


class _SlowSet(set):
    def __len__(self) -> int:
        count = super().__len__()
        time.sleep(0.001)
        return count


class _SlowMembershipSet(set):
    def __contains__(self, value: object) -> bool:
        contains_value = super().__contains__(value)
        time.sleep(0.001)
        return contains_value


class TestCourseOffering(unittest.TestCase):
    def setUp(self) -> None:
        self.course = CourseOffering(
            course_id="CS201",
            capacity=2,
            prerequisites={"CS101", "MATH101"},
        )
        self.alice = Learner("alice", frozenset({"CS101", "MATH101"}))
        self.bob = Learner("bob", frozenset({"CS101", "MATH101", "ENG101"}))
        self.charlie = Learner("charlie", frozenset({"CS101", "MATH101"}))
        self.dana = Learner("dana", frozenset({"CS101", "MATH101"}))
        self.ineligible = Learner("eve", frozenset({"CS101"}))

    def test_enroll_succeeds_when_capacity_available_and_eligible(self) -> None:
        result = self.course.enroll(self.alice)
        self.assertTrue(result.success)
        self.assertEqual(result.status, "ENROLLED")
        self.assertEqual(self.course.enrolled_count, 1)
        self.assertEqual(self.course.available_seats, 1)
        self.assertEqual(self.course.enrolled_learners, ["alice"])

    def test_enroll_waitlists_when_course_full(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)

        result = self.course.enroll(self.charlie)
        self.assertTrue(result.success)
        self.assertEqual(result.status, "WAITLISTED")
        self.assertEqual(self.course.enrolled_count, 2)
        self.assertEqual(self.course.waitlist_order, ["charlie"])

    def test_duplicate_enrollment_and_waitlist_requests_do_not_duplicate(self) -> None:
        self.course.enroll(self.alice)
        dup_enrolled = self.course.enroll(self.alice)
        self.assertFalse(dup_enrolled.success)
        self.assertEqual(dup_enrolled.status, "ALREADY_ENROLLED")
        self.assertEqual(self.course.enrolled_count, 1)

        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)
        dup_waitlist = self.course.enroll(self.charlie)
        self.assertFalse(dup_waitlist.success)
        self.assertEqual(dup_waitlist.status, "ALREADY_WAITLISTED")
        self.assertEqual(self.course.waitlist_order, ["charlie"])

    def test_duplicate_waitlist_request_does_not_overwrite_prerequisites(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)

        stale_duplicate = Learner("charlie", frozenset({"CS101"}))
        dup_result = self.course.enroll(stale_duplicate)
        self.assertFalse(dup_result.success)
        self.assertEqual(dup_result.status, "ALREADY_WAITLISTED")

        drop_result = self.course.drop("alice")
        self.assertTrue(drop_result.success)
        self.assertEqual(drop_result.status, "DROPPED_AND_PROMOTED")
        self.assertEqual(drop_result.promoted_learner_id, "charlie")
        self.assertEqual(self.course.enrolled_learners, ["bob", "charlie"])

    def test_drop_promotes_earliest_eligible_fifo(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)
        self.course.enroll(self.dana)

        drop_result = self.course.drop("alice")
        self.assertTrue(drop_result.success)
        self.assertEqual(drop_result.status, "DROPPED_AND_PROMOTED")
        self.assertEqual(drop_result.promoted_learner_id, "charlie")
        self.assertEqual(self.course.enrolled_learners, ["bob", "charlie"])
        self.assertEqual(self.course.waitlist_order, ["dana"])
        self.assertEqual(self.course.enrolled_count, 2)

    def test_prerequisite_failure_rejected_and_ineligible_skipped_on_promotion(self) -> None:
        fail_result = self.course.enroll(self.ineligible)
        self.assertFalse(fail_result.success)
        self.assertEqual(fail_result.status, "INELIGIBLE")
        self.assertEqual(self.course.enrolled_count, 0)
        self.assertEqual(self.course.waitlist_order, [])

        # Fill course, waitlist charlie then dana, then revoke charlie's prerequisite
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)
        self.course.enroll(self.dana)
        self.course.update_learner_courses("charlie", {"CS101"})

        drop_result = self.course.drop("alice")
        self.assertTrue(drop_result.success)
        self.assertEqual(drop_result.promoted_learner_id, "dana")
        self.assertEqual(self.course.enrolled_learners, ["bob", "dana"])
        self.assertEqual(self.course.waitlist_order, [])

    def test_invalid_and_repeated_drops_do_not_corrupt_state(self) -> None:
        self.course.enroll(self.alice)

        invalid_empty = self.course.drop("")
        self.assertFalse(invalid_empty.success)
        self.assertEqual(invalid_empty.status, "INVALID_REQUEST")

        not_enrolled = self.course.drop("bob")
        self.assertFalse(not_enrolled.success)
        self.assertEqual(not_enrolled.status, "NOT_ENROLLED")

        first_drop = self.course.drop("alice")
        self.assertTrue(first_drop.success)
        self.assertEqual(first_drop.status, "DROPPED")

        second_drop = self.course.drop("alice")
        self.assertFalse(second_drop.success)
        self.assertEqual(second_drop.status, "NOT_ENROLLED")
        self.assertEqual(self.course.enrolled_count, 0)
        self.assertEqual(self.course.available_seats, 2)

    def test_malformed_requests_return_invalid_request(self) -> None:
        for bad_learner in (
            None,
            5,
            Learner(5),
            Learner("x", None),
            Learner("x", [None]),
        ):
            with self.subTest(learner=bad_learner):
                self.assertEqual(
                    self.course.enroll(bad_learner).status, "INVALID_REQUEST"
                )

        self.assertEqual(self.course.drop(5).status, "INVALID_REQUEST")
        self.assertEqual(self.course.enrolled_count, 0)

    def test_invalid_capacities_are_rejected(self) -> None:
        for capacity in (True, 1.5, "2", 0, -1):
            with self.subTest(capacity=capacity):
                with self.assertRaises(ValueError):
                    CourseOffering("CS301", capacity)

    def test_string_prerequisites_are_rejected(self) -> None:
        with self.assertRaisesRegex(
            ValueError,
            "^prerequisites must be a collection of course ids, not a single string$",
        ):
            CourseOffering("CS301", capacity=1, prerequisites="CS101")

    def test_update_learner_courses_ignores_malformed_ids(self) -> None:
        self.course.enroll(self.alice)
        before = (
            self.course.enrolled_learners,
            self.course.waitlist_order,
            dict(self.course._learners),
        )

        self.course.update_learner_courses(None, {"CS101"})
        self.course.update_learner_courses(5, {"CS101"})
        for malformed_courses in (None, "CS101", {None}):
            self.course.update_learner_courses("alice", malformed_courses)

        after = (
            self.course.enrolled_learners,
            self.course.waitlist_order,
            dict(self.course._learners),
        )
        self.assertEqual(after, before)

    def test_non_string_prerequisites_are_rejected(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "^prerequisites must be non-empty strings$"
        ):
            CourseOffering("X", 1, {"CS101", 5})

    def test_ineligible_learner_rejected_when_course_full(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        enrolled_before = self.course.enrolled_count
        waitlist_before = self.course.waitlist_order

        result = self.course.enroll(self.ineligible)

        self.assertEqual(result.status, "INELIGIBLE")
        self.assertEqual(self.course.waitlist_order, waitlist_before)
        self.assertEqual(self.course.enrolled_count, enrolled_before)

    def test_drop_with_all_waitlisted_ineligible_promotes_nobody(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)
        self.course.enroll(self.dana)
        self.course.update_learner_courses("charlie", {"CS101"})
        self.course.update_learner_courses("dana", {"CS101"})

        result = self.course.drop("alice")

        self.assertEqual(result.status, "DROPPED")
        self.assertIsNone(result.promoted_learner_id)
        self.assertEqual(self.course.waitlist_order, [])
        self.assertEqual(self.course.available_seats, 1)

    def test_drop_with_empty_waitlist_then_reenroll(self) -> None:
        self.assertEqual(self.course.enroll(self.alice).status, "ENROLLED")
        self.assertEqual(self.course.drop("alice").status, "DROPPED")
        self.assertEqual(self.course.enroll(self.alice).status, "ENROLLED")

    def test_skipped_and_removed_learner_can_reenroll(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)
        self.course.update_learner_courses("charlie", {"CS101"})

        drop_result = self.course.drop("alice")

        self.assertEqual(drop_result.status, "DROPPED")
        self.assertEqual(self.course.waitlist_order, [])
        self.course.update_learner_courses("charlie", {"CS101", "MATH101"})
        self.assertEqual(self.course.enroll(self.charlie).status, "ENROLLED")

    def test_waitlisted_learner_drop_is_not_enrolled_and_keeps_place(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)

        result = self.course.drop("charlie")

        self.assertEqual(result.status, "NOT_ENROLLED")
        self.assertEqual(self.course.waitlist_order, ["charlie"])

    def test_whitespace_ids_are_normalized(self) -> None:
        spaced_learner = Learner(
            "  alice  ", frozenset({"CS101", "MATH101"})
        )
        self.assertEqual(self.course.enroll(spaced_learner).status, "ENROLLED")
        self.assertEqual(self.course.enroll(self.alice).status, "ALREADY_ENROLLED")
        self.assertEqual(self.course.drop("  alice  ").status, "DROPPED")

    def test_concurrent_same_learner_enrolls_once(self) -> None:
        self.course._enrolled = _SlowSet()
        learners = [self.alice] * 20

        with ThreadPoolExecutor(max_workers=20) as executor:
            results = list(executor.map(self.course.enroll, learners))

        self.assertEqual(sum(r.status == "ENROLLED" for r in results), 1)
        self.assertEqual(
            sum(r.status == "ALREADY_ENROLLED" for r in results), 19
        )
        self.assertEqual(self.course.enrolled_count, 1)

    def test_concurrent_drops_of_same_learner_drop_once(self) -> None:
        self.course.enroll(self.alice)
        self.course.enroll(self.bob)
        self.course.enroll(self.charlie)
        self.course.enroll(self.dana)
        self.course._enrolled = _SlowMembershipSet(self.course._enrolled)

        with ThreadPoolExecutor(max_workers=20) as executor:
            results = list(executor.map(self.course.drop, ["alice"] * 20))

        self.assertEqual(sum(r.success for r in results), 1)
        self.assertEqual(
            sum(r.status == "DROPPED_AND_PROMOTED" for r in results), 1
        )
        self.assertEqual(sum(r.status == "NOT_ENROLLED" for r in results), 19)
        self.assertEqual(self.course.enrolled_learners, ["bob", "charlie"])
        self.assertEqual(self.course.waitlist_order, ["dana"])
        self.assertEqual(self.course.enrolled_count, 2)

    def test_concurrent_enrollments_preserve_capacity_and_waitlist_integrity(
        self,
    ) -> None:
        course = CourseOffering(course_id="CS301", capacity=5, prerequisites={"CS101"})
        learners = [
            Learner(f"student_{i:02d}", frozenset({"CS101"})) for i in range(20)
        ]

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(course.enroll, learners))

        enrolled_results = [r for r in results if r.status == "ENROLLED"]
        waitlisted_results = [r for r in results if r.status == "WAITLISTED"]

        self.assertEqual(len(enrolled_results), 5)
        self.assertEqual(len(waitlisted_results), 15)
        self.assertEqual(course.enrolled_count, 5)
        self.assertEqual(len(course.waitlist_order), 15)
        self.assertTrue(set(course.enrolled_learners).isdisjoint(course.waitlist_order))

    def test_concurrent_enrollments_never_exceed_capacity_under_race(self) -> None:
        course = CourseOffering("CS301", capacity=5, prerequisites={"CS101"})
        course._enrolled = _SlowSet()
        learners = [
            Learner(f"s{i:02d}", frozenset({"CS101"})) for i in range(20)
        ]

        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(course.enroll, learners))

        self.assertEqual(set.__len__(course._enrolled), 5)
        self.assertEqual(len(course.waitlist_order), 15)
        self.assertEqual(len(set(course.waitlist_order)), 15)


if __name__ == "__main__":
    unittest.main()