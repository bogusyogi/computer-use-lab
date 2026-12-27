"""Offline checks on metadata, edge accounting and timed-motion reports."""
from dataclasses import replace
import unittest

from driver_guards import (EdgeBook, FrameFence, FrameRef, FrameScope, Motion,
                           MotionState, Release, Submission, motion_report)


class FrameTests(unittest.TestCase):
    def setUp(self):
        self.scope = FrameScope("s1", "a", 3, 9, 7, 320, 240)
        self.frame = FrameRef(self.scope, 10, 100, 4)
        self.fence = FrameFence(self.scope, 4, max_age_ns=20, capacity=2)

    def admit(self, f, now=105, **flags):
        args = dict(capture_live=True, protection_live=True)
        return self.fence.admit(f, now, **{**args, **flags})

    def test_buffered_before_exclusion_never_enters_ring(self):
        prior = replace(self.frame, seq=9, iteration=3)
        self.assertFalse(self.admit(prior))
        self.assertTrue(self.admit(self.frame))
        self.assertFalse(self.fence.fresh(prior, 106, self.scope))
        self.assertTrue(self.fence.fresh(self.frame, 106, self.scope))

    def test_missing_or_later_revision_requires_new_fence(self):
        for iteration in (None, 5, True, -1):
            fence = FrameFence(self.scope, 4, 20)
            self.assertFalse(fence.admit(replace(self.frame, iteration=iteration), 101,
                                         capture_live=True, protection_live=True))
            self.assertFalse(fence.admit(self.frame, 102, capture_live=True, protection_live=True))

    def test_revoked_capture_or_protection_invalidates_buffer(self):
        for flag in ("capture_live", "protection_live"):
            self.fence = FrameFence(self.scope, 4, 20)
            self.assertTrue(self.admit(self.frame))
            self.assertFalse(self.admit(replace(self.frame, seq=11), **{flag: False}))
            self.assertFalse(self.fence.fresh(self.frame, 106, self.scope))
            self.assertFalse(self.admit(replace(self.frame, seq=12), 107))

    def test_each_live_scope_change_flushes_prior_references(self):
        for key, value in dict(session="s2", surface="b", generation=4, epoch=10,
                               layout=8, width=640, height=480).items():
            self.fence = FrameFence(self.scope, 4, 20)
            self.assertTrue(self.admit(self.frame))
            changed = replace(self.scope, **{key: value})
            self.assertFalse(self.fence.fresh(self.frame, 106, changed), key)
            self.assertFalse(self.fence.fresh(self.frame, 107, self.scope), key)

    def test_ring_eviction_mutation_and_reordering(self):
        self.assertTrue(self.admit(self.frame))
        self.assertFalse(self.admit(self.frame))
        self.assertFalse(self.admit(replace(self.frame, seq=9)))
        self.assertFalse(self.fence.fresh(replace(self.frame, captured_ns=101), 105, self.scope))
        for seq in (11, 12):
            self.assertTrue(self.admit(replace(self.frame, seq=seq)))
        self.assertFalse(self.fence.fresh(self.frame, 105, self.scope))

    def test_gap_and_human_change_fence_in_flight_frames(self):
        self.assertTrue(self.admit(self.frame))
        self.fence.video_gap(16)
        self.fence.video_gap(12)
        self.assertFalse(self.fence.fresh(self.frame, 105, self.scope))
        self.assertFalse(self.admit(replace(self.frame, seq=16)))
        newer = replace(self.frame, seq=17)
        self.assertTrue(self.admit(newer))
        self.fence.user_input(106)
        self.fence.user_input(105)
        self.assertFalse(self.fence.fresh(newer, 107, self.scope))
        self.assertFalse(self.admit(replace(newer, seq=18, captured_ns=106), 107))
        self.assertTrue(self.admit(replace(newer, seq=19, captured_ns=107), 108))

    def test_time_bounds_and_clock_reset(self):
        self.assertFalse(self.admit(replace(self.frame, captured_ns=106)))
        self.assertTrue(self.admit(self.frame))
        self.assertTrue(self.fence.fresh(self.frame, 120, self.scope))
        self.assertFalse(self.fence.fresh(self.frame, 121, self.scope))
        self.assertFalse(self.fence.fresh(self.frame, 110, self.scope))
        self.assertFalse(self.admit(replace(self.frame, captured_ns=125, seq=11), 126))


class EdgeTests(unittest.TestCase):
    def setUp(self):
        self.book = EdgeBook()
        self.events = []

    def send(self, control, down):
        self.events.append((control, down))
        return Submission.SENT

    def edge(self, control, down, **checks):
        args = dict(permit=lambda *_: True, operator_free=lambda _: True, submit=self.send)
        return self.book.edge(control, down, **{**args, **checks})

    def stop(self, permit=lambda _: True, send=None):
        return self.book.stop(cleanup_permit=permit, submit=send or self.send)

    def test_per_edge_permit_with_reverse_cleanup_only_for_live_downs(self):
        def permit(control, down):
            self.events.append(("permit", control, down))
            return True
        for control, down in (("a", True), ("a", False), ("b", True), ("button", True)):
            self.assertIs(self.edge(control, down, permit=permit), Submission.SENT)
            self.assertEqual(self.events[-2:], [("permit", control, down), (control, down)])
        self.assertIs(self.stop(), Release.RELEASED)
        self.assertIs(self.stop(), Release.RELEASED)
        self.assertIs(self.edge("d", True), Submission.NOT_SENT)
        self.assertEqual(self.events[8:], [("button", False), ("b", False)])

    def test_valid_frame_does_not_grant_dispatch_and_cancel_wins_before_send(self):
        scope = FrameScope("s", "a", 0, 0, 0, 20, 20)
        fence = FrameFence(scope, 2, 10)
        frame = FrameRef(scope, 1, 40, 2)
        self.assertTrue(fence.admit(frame, 41, capture_live=True, protection_live=True))
        def permit(*_):
            self.book.cancel()
            return fence.fresh(frame, 42, scope)
        self.assertIs(self.edge("a", True, permit=permit), Submission.NOT_SENT)
        self.assertIs(self.stop(), Release.RELEASED)
        self.assertEqual(self.events, [])

    def test_human_keys_are_never_claimed_or_blindly_released(self):
        self.assertIs(self.edge("a", True), Submission.SENT)
        self.assertIs(self.edge("b", True, operator_free=lambda _: False), Submission.NOT_SENT)
        self.assertIs(self.stop(lambda _: False), Release.CONFLICT)
        self.assertEqual(self.events, [("a", True)])

    def test_rejection_before_and_at_submission_creates_no_down(self):
        for overrides in [dict(permit=lambda *_: False), dict(submit=lambda *_: Submission.NOT_SENT)]:
            self.book = EdgeBook()
            self.assertIs(self.edge("k", True, **overrides), Submission.NOT_SENT)
            self.assertIs(self.stop(), Release.RELEASED)
            self.assertEqual(self.events, [])

    def test_failure_and_ambiguous_edges_do_not_trigger_blind_retries(self):
        def lost(*_):
            raise TimeoutError("private observation")
        self.assertIs(self.edge("a", True, submit=lost), Submission.UNKNOWN)
        self.assertIs(self.stop(), Release.UNKNOWN)
        self.assertEqual(self.events, [])
        self.book = EdgeBook()
        self.assertIs(self.edge("b", True), Submission.SENT)
        self.assertIs(self.edge("b", False, submit=lost), Submission.UNKNOWN)
        self.assertIs(self.stop(), Release.UNKNOWN)
        self.assertEqual(self.events, [("b", True)])

    def test_failed_cleanup_is_reported_and_not_retried(self):
        self.edge("k", True)
        self.assertIs(self.stop(send=lambda *_: Submission.NOT_SENT), Release.FAILED)
        self.assertIs(self.stop(), Release.FAILED)
        self.assertEqual(self.events, [("k", True)])


class MotionTests(unittest.TestCase):
    def test_individual_outcomes_not_inferred_from_fault_index(self):
        late = Motion(2, MotionState.DONE, 500)
        blocked = Motion(0, MotionState.NOT_SENT)
        items, fault = motion_report(3, [late, blocked], fault_index=0)
        self.assertEqual(items, (blocked, Motion(1, MotionState.UNCERTAIN), late))
        self.assertEqual(fault, 0)

    def test_invalid_or_unbounded_reports(self):
        row = Motion(0, MotionState.DONE)
        for n, rows, fault in [(0, [], None), (65, [], None), (1, [row, row], None),
                               (1, [row], 1), (1, [replace(row, late_ns=-1)], None),
                               (2, [replace(row, index=2)], 0)]:
            with self.assertRaises(ValueError):
                motion_report(n, rows, fault_index=fault)
