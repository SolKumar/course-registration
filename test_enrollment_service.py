"""Black-box specification tests for single-offering enrollment."""

import unittest

from enrollment_service import (
    DropResult,
    DropStatus,
    EnrollmentService,
    EnrollmentSnapshot,
    EnrollResult,
    EnrollStatus,
)


class EnrollmentAssertions:
    """Share snapshot invariants and assertions for literal expectations."""

    def assert_state_invariants(self, snapshot, configured_capacity):
        """Invariants 1–3 use a single snapshot."""
        self.assertIsInstance(snapshot.capacity, int)
        self.assertNotIsInstance(snapshot.capacity, bool)
        self.assertGreater(snapshot.capacity, 0)
        self.assertEqual(snapshot.capacity, configured_capacity)
        self.assertLessEqual(len(snapshot.enrolled), snapshot.capacity)
        self.assertIsInstance(snapshot.enrolled, frozenset)
        self.assertIsInstance(snapshot.waitlist, tuple)
        self.assertEqual(len(snapshot.waitlist), len(set(snapshot.waitlist)))
        self.assertTrue(snapshot.enrolled.isdisjoint(snapshot.waitlist))
        if len(snapshot.enrolled) < snapshot.capacity:
            self.assertEqual(snapshot.waitlist, ())

    def assert_transition_invariants(self, before, after, *, unchanged):
        """Invariants 4–5 compare two snapshots."""
        surviving_ids = set(before.waitlist).intersection(after.waitlist)
        before_order = tuple(learner for learner in before.waitlist if learner in surviving_ids)
        after_order = tuple(learner for learner in after.waitlist if learner in surviving_ids)
        self.assertEqual(after_order, before_order)
        if unchanged:
            self.assertEqual(after, before)

    def assert_drop_agreement(self, snapshot, result, dropped_id):
        """Invariant 6 checks that the reported changes agree with committed state."""
        self.assertNotIn(dropped_id, snapshot.enrolled)
        if result.promoted_learner_id is not None:
            self.assertIn(result.promoted_learner_id, snapshot.enrolled)
            self.assertNotIn(result.promoted_learner_id, snapshot.waitlist)
        for learner_id in result.removed_ineligible_ids:
            self.assertNotIn(learner_id, snapshot.enrolled)
            self.assertNotIn(learner_id, snapshot.waitlist)

    def assert_enroll(self, service, learner_id, expected_result, expected_snapshot, *, unchanged=False):
        before = service.snapshot()
        result = service.enroll(learner_id)
        after = service.snapshot()
        self.assertEqual(result, expected_result)
        self.assertEqual(after, expected_snapshot)
        self.assert_state_invariants(before, expected_snapshot.capacity)
        self.assert_state_invariants(after, expected_snapshot.capacity)
        self.assert_transition_invariants(before, after, unchanged=unchanged)

    def assert_drop(self, service, learner_id, expected_result, expected_snapshot, *, unchanged=False):
        before = service.snapshot()
        result = service.drop(learner_id)
        after = service.snapshot()
        self.assertEqual(result, expected_result)
        self.assertEqual(after, expected_snapshot)
        self.assert_state_invariants(before, expected_snapshot.capacity)
        self.assert_state_invariants(after, expected_snapshot.capacity)
        self.assert_transition_invariants(before, after, unchanged=unchanged)
        if result.status is DropStatus.DROPPED:
            self.assert_drop_agreement(after, result, learner_id)


class ConstructionContractTests(EnrollmentAssertions, unittest.TestCase):
    """Construction contract — capacity validation and fixed prerequisites."""

    def test_given_invalid_capacity_when_constructed_then_value_error(self):
        for capacity in (0, -1, True, False, 1.5, "2", None):
            with self.subTest(capacity=capacity):
                with self.assertRaises(ValueError):
                    EnrollmentService(capacity, (), {})

    def test_given_caller_changes_requirements_when_learner_enrolls_then_original_set_applies(self):
        required = {"P1"}
        service = EnrollmentService(1, required, {"A": {"P1"}, "B": {"P2"}})
        required.clear()
        required.add("P2")

        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.PREREQUISITE_NOT_MET),
            EnrollmentSnapshot(1, frozenset(), ()), unchanged=True,
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )


class AvailableCapacityTests(EnrollmentAssertions, unittest.TestCase):
    """AC1 — available seats, the capacity boundary, and re-enrollment."""

    def test_given_two_seats_when_three_eligible_learners_apply_then_only_two_enroll(self):
        service = EnrollmentService(2, {"P"}, {"A": {"P"}, "B": {"P"}, "C": {"P"}})

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(2, frozenset({"A"}), ()),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(2, frozenset({"A", "B"}), ()),
        )
        self.assert_enroll(
            service, "C", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(2, frozenset({"A", "B"}), ("C",)),
        )

    def test_given_empty_waitlist_when_enrolled_learner_drops_then_seat_opens_and_learner_can_reapply(self):
        """AC1 / AC3 — dropping with an empty waitlist opens a seat for re-enrollment."""
        service = EnrollmentService(1, (), {})
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )
        self.assert_drop(
            service, "A", DropResult(DropStatus.DROPPED, None, ()),
            EnrollmentSnapshot(1, frozenset(), ()),
        )

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )

    def test_given_drop_filled_by_promotion_when_learner_reapplies_then_joins_queue_tail(self):
        service = EnrollmentService(1, (), {})
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"A"}), ("B",)),
        )
        self.assert_enroll(
            service, "C", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"A"}), ("B", "C")),
        )
        self.assert_drop(
            service, "A", DropResult(DropStatus.DROPPED, "B", ()),
            EnrollmentSnapshot(1, frozenset({"B"}), ("C",)),
        )

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"B"}), ("C", "A")),
        )


class FullCapacityAndDuplicateTests(EnrollmentAssertions, unittest.TestCase):
    """AC2 — waitlist insertion order and non-mutating duplicate requests."""

    def test_given_full_offering_when_eligible_learners_apply_then_waitlist_is_fifo(self):
        service = EnrollmentService(1, {"P"}, {"Owner": {"P"}, "Z": {"P"}, "A": {"P"}})
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )

        self.assert_enroll(
            service, "Z", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z",)),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z", "A")),
        )

    def test_given_active_enrollment_when_learner_retries_then_returns_already_enrolled(self):
        service = EnrollmentService(1, {"P"}, {"A": {"P"}})
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ALREADY_ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()), unchanged=True,
        )

    def test_given_waitlist_position_when_learner_retries_then_preserves_position(self):
        service = EnrollmentService(1, (), {})
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B")),
        )

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ALREADY_WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B")), unchanged=True,
        )


class DropAndFifoPromotionTests(EnrollmentAssertions, unittest.TestCase):
    """AC3 — immediate FIFO promotion and accurate drop results."""

    def test_given_three_waiters_when_owner_drops_then_first_promoted_and_suffix_preserved(self):
        service = EnrollmentService(1, (), {})
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "Z", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z",)),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z", "B")),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z", "B", "A")),
        )

        self.assert_drop(
            service, "Owner", DropResult(DropStatus.DROPPED, "Z", ()),
            EnrollmentSnapshot(1, frozenset({"Z"}), ("B", "A")),
        )


class PrerequisiteAndRemovalTests(EnrollmentAssertions, unittest.TestCase):
    """AC4 — prerequisite checks and removal of ineligible waitlist entries."""

    def test_given_missing_or_partial_completions_when_learner_applies_then_request_is_rejected(self):
        completions = {"NoneCompleted": set(), "Partial": {"P1"}, "Owner": {"P1", "P2"}}
        service = EnrollmentService(1, {"P1", "P2"}, completions)

        for learner_id in ("NoneCompleted", "Partial", "Unknown"):
            with self.subTest(learner_id=learner_id, offering="open"):
                self.assert_enroll(
                    service, learner_id, EnrollResult(EnrollStatus.PREREQUISITE_NOT_MET),
                    EnrollmentSnapshot(1, frozenset(), ()), unchanged=True,
                )
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        for learner_id in ("NoneCompleted", "Partial", "Unknown"):
            with self.subTest(learner_id=learner_id, offering="full"):
                self.assert_enroll(
                    service, learner_id, EnrollResult(EnrollStatus.PREREQUISITE_NOT_MET),
                    EnrollmentSnapshot(1, frozenset({"Owner"}), ()), unchanged=True,
                )

    def test_given_no_required_courses_when_unlisted_learner_applies_then_enrolls(self):
        service = EnrollmentService(1, (), {})

        self.assert_enroll(
            service, "Unlisted", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Unlisted"}), ()),
        )

    def test_given_ineligible_entries_around_eligible_waiter_when_drop_then_only_prefix_removed(self):
        completions = {"Owner": {"P"}, "A": {"P"}, "B": {"P"}, "C": {"P"}}
        service = EnrollmentService(1, {"P"}, completions)
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B")),
        )
        self.assert_enroll(
            service, "C", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B", "C")),
        )
        completions["A"].clear()
        completions["C"].clear()

        self.assert_drop(
            service, "Owner", DropResult(DropStatus.DROPPED, "B", ("A",)),
            EnrollmentSnapshot(1, frozenset({"B"}), ("C",)),
        )
        self.assert_drop(
            service, "B", DropResult(DropStatus.DROPPED, None, ("C",)),
            EnrollmentSnapshot(1, frozenset(), ()),
        )

    def test_given_two_leading_waiters_lose_completions_when_drop_then_both_removed_in_order(self):
        completions = {"Owner": {"P"}, "Z": {"P"}, "A": {"P"}, "B": {"P"}}
        service = EnrollmentService(1, {"P"}, completions)
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "Z", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z",)),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z", "A")),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("Z", "A", "B")),
        )
        del completions["Z"]
        completions["A"].clear()

        self.assert_drop(
            service, "Owner", DropResult(DropStatus.DROPPED, "B", ("Z", "A")),
            EnrollmentSnapshot(1, frozenset({"B"}), ()),
        )

    def test_given_no_waiter_remains_eligible_when_drop_then_next_eligible_request_takes_seat(self):
        completions = {"Owner": {"P"}, "A": {"P"}, "B": {"P"}, "Next": {"P"}}
        service = EnrollmentService(1, {"P"}, completions)
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B")),
        )
        completions["A"].clear()
        completions["B"].clear()

        self.assert_drop(
            service, "Owner", DropResult(DropStatus.DROPPED, None, ("A", "B")),
            EnrollmentSnapshot(1, frozenset(), ()),
        )
        self.assert_enroll(
            service, "Next", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Next"}), ()),
        )

    def test_given_removed_learner_regains_eligibility_when_seat_is_open_then_enrolls(self):
        completions = {"Owner": {"P"}, "A": {"P"}}
        service = EnrollmentService(1, {"P"}, completions)
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)),
        )
        completions["A"].clear()
        self.assert_drop(
            service, "Owner", DropResult(DropStatus.DROPPED, None, ("A",)),
            EnrollmentSnapshot(1, frozenset(), ()),
        )
        completions["A"].add("P")

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )

    def test_given_removed_learner_regains_eligibility_when_full_then_rejoins_at_tail(self):
        completions = {"Owner": {"P"}, "A": {"P"}, "B": {"P"}, "C": {"P"}}
        service = EnrollmentService(1, {"P"}, completions)
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B")),
        )
        self.assert_enroll(
            service, "C", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B", "C")),
        )
        completions["A"].clear()
        self.assert_drop(
            service, "Owner", DropResult(DropStatus.DROPPED, "B", ("A",)),
            EnrollmentSnapshot(1, frozenset({"B"}), ("C",)),
        )
        completions["A"].add("P")

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"B"}), ("C", "A")),
        )


class InputPrecedenceAndUnsuccessfulDropTests(EnrollmentAssertions, unittest.TestCase):
    """AC5 — input validation, exact IDs, decision precedence, and rejected drops."""

    def test_given_invalid_ids_when_enrolling_then_invalid_input_takes_precedence(self):
        service = EnrollmentService(1, {"P"}, {"Owner": {"P"}, "A": {"P"}})
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)),
        )

        for learner_id in (None, "", "   ", 123, ["a"]):
            with self.subTest(learner_id=learner_id):
                self.assert_enroll(
                    service, learner_id, EnrollResult(EnrollStatus.INVALID_INPUT),
                    EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)), unchanged=True,
                )

    def test_given_invalid_ids_when_dropping_then_invalid_input_takes_precedence(self):
        service = EnrollmentService(1, (), {})
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )

        for learner_id in (None, "", "   ", 123, ["a"]):
            with self.subTest(learner_id=learner_id):
                self.assert_drop(
                    service, learner_id, DropResult(DropStatus.INVALID_INPUT, None, ()),
                    EnrollmentSnapshot(1, frozenset({"A"}), ()), unchanged=True,
                )

    def test_given_enrolled_learner_loses_prerequisite_when_retrying_then_already_enrolled(self):
        completions = {"A": {"P"}}
        service = EnrollmentService(1, {"P"}, completions)
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )
        completions["A"].clear()

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ALREADY_ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()), unchanged=True,
        )

    def test_given_waitlisted_learner_loses_prerequisite_when_retrying_then_already_waitlisted(self):
        completions = {"Owner": {"P"}, "A": {"P"}, "B": {"P"}}
        service = EnrollmentService(1, {"P"}, completions)
        self.assert_enroll(
            service, "Owner", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ()),
        )
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A",)),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B")),
        )
        completions["A"].clear()

        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ALREADY_WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"Owner"}), ("A", "B")), unchanged=True,
        )

    def test_given_ids_differ_in_case_or_spacing_when_enrolling_and_dropping_then_match_exactly(self):
        completions = {"L1": {"P"}, " L1 ": {"P"}, "l1": {"P"}}
        service = EnrollmentService(3, {"P"}, completions)
        self.assert_enroll(
            service, "L1", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(3, frozenset({"L1"}), ()),
        )
        self.assert_enroll(
            service, " L1 ", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(3, frozenset({"L1", " L1 "}), ()),
        )
        self.assert_enroll(
            service, "l1", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(3, frozenset({"L1", " L1 ", "l1"}), ()),
        )

        self.assert_drop(
            service, " L1 ", DropResult(DropStatus.DROPPED, None, ()),
            EnrollmentSnapshot(3, frozenset({"L1", "l1"}), ()),
        )

    def test_given_unknown_or_waitlisted_learner_when_dropping_then_not_enrolled_without_change(self):
        service = EnrollmentService(1, (), {})
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(1, frozenset({"A"}), ("B",)),
        )

        for learner_id in ("Unknown", "B"):
            with self.subTest(learner_id=learner_id):
                self.assert_drop(
                    service, learner_id, DropResult(DropStatus.NOT_ENROLLED, None, ()),
                    EnrollmentSnapshot(1, frozenset({"A"}), ("B",)), unchanged=True,
                )

    def test_given_learner_already_dropped_when_repeating_drop_then_not_enrolled_without_change(self):
        service = EnrollmentService(1, (), {})
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(1, frozenset({"A"}), ()),
        )
        self.assert_drop(
            service, "A", DropResult(DropStatus.DROPPED, None, ()),
            EnrollmentSnapshot(1, frozenset(), ()),
        )

        self.assert_drop(
            service, "A", DropResult(DropStatus.NOT_ENROLLED, None, ()),
            EnrollmentSnapshot(1, frozenset(), ()), unchanged=True,
        )


class SnapshotAndInvariantTests(EnrollmentAssertions, unittest.TestCase):
    """AC6 / NFRs — detached snapshots and state invariants across operations."""

    def test_given_saved_snapshots_when_enrollment_and_promotion_change_state_then_values_stay_fixed(self):
        service = EnrollmentService(2, (), {})
        initial = service.snapshot()
        self.assertEqual(initial, EnrollmentSnapshot(2, frozenset(), ()))
        self.assert_state_invariants(initial, 2)
        self.assert_enroll(
            service, "A", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(2, frozenset({"A"}), ()),
        )
        self.assert_enroll(
            service, "B", EnrollResult(EnrollStatus.ENROLLED),
            EnrollmentSnapshot(2, frozenset({"A", "B"}), ()),
        )
        self.assert_enroll(
            service, "C", EnrollResult(EnrollStatus.WAITLISTED),
            EnrollmentSnapshot(2, frozenset({"A", "B"}), ("C",)),
        )
        full_with_waiter = service.snapshot()
        self.assertEqual(full_with_waiter, EnrollmentSnapshot(2, frozenset({"A", "B"}), ("C",)))

        self.assert_drop(
            service, "A", DropResult(DropStatus.DROPPED, "C", ()),
            EnrollmentSnapshot(2, frozenset({"B", "C"}), ()),
        )
        self.assert_drop(
            service, "B", DropResult(DropStatus.DROPPED, None, ()),
            EnrollmentSnapshot(2, frozenset({"C"}), ()),
        )

        self.assertEqual(initial, EnrollmentSnapshot(2, frozenset(), ()))
        self.assertEqual(full_with_waiter, EnrollmentSnapshot(2, frozenset({"A", "B"}), ("C",)))
