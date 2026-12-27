"""Regressions for the additional, device-only evidence checks."""
from dataclasses import replace
from itertools import product
import unittest

from evidence import Scope, Route, Subject, Closure, admit, release_possible, majority, Piece

bound = Scope("op1", "fileA", "rev1", 3)
channels = frozenset({"storage", "network"})


class EvidenceTests(unittest.TestCase):
    def check(self, route, decision='allow', hard=True):
        return admit(decision, bound, route, requires_subject=True, require_exclusion=hard)

    def test_never_override(self):
        r = Route(bound, Subject.ADDRESSED, channels, channels)
        for d in ("deny", "hand_over", "ask", "investigate", "hold"):
            self.assertEqual(self.check(r, d), d)

    def test_impossible_to_repair_selection_with_egress_controls(self):
        for subject, inventory, forced in product(Subject, [None, channels],
                                                  [frozenset(), {"storage"}, {"network"}, channels]):
            route = Route(bound, subject, inventory, frozenset(forced))
            self.assertEqual(self.check(route) == 'allow',
                             subject != Subject.AMBIENT and inventory == forced)
            self.assertEqual(self.check(route, hard=False) == 'allow', subject != Subject.AMBIENT)

    def test_scope_changes_and_fence_order(self):
        good = Closure(bound, True, True, True)
        route = Route(bound, Subject.EXCLUSIVE, channels, channels)
        for k, v in dict(epoch=4, object_id='fileB', revision='rev2', operation='op2').items():
            other = replace(bound, **{k:v})
            self.assertFalse(release_possible(bound, replace(good, scope=other)))
            self.assertEqual(self.check(replace(route, scope=other)), 'reobserve')
        self.assertFalse(release_possible(bound, None))
        for bits in product([False, True], repeat=3):
            self.assertEqual(release_possible(bound, Closure(bound, *bits)), all(bits))


    def test_moving_minority(self):
        mid = Piece('A', 'view', 2, 8, 40, 20)
        top = Piece('B', 'view', 0, 2, 20, 0)
        # This intentionally bad attribution reproduces a fabricated majority.
        self.assertEqual(majority(10, 10, [mid, replace(top, frame='A')]), 'red')
        for changed in (top, replace(top, frame='A', transform='resized'),
                        replace(top, frame='A', start=2, end=4)):
            self.assertEqual(majority(10, 10, [mid, changed]), 'unknown')
        self.assertEqual(majority(10, 10, [replace(x, frame=None) for x in (mid,top)]), 'unknown')
        self.assertEqual(majority(10, 10, [Piece(None, 'view', 0, 10, 40, 60)]), 'blue')

    def test_exhaustive_three_by_three(self):
        for bits in product((0,1),repeat=9):
            for mask in range(8):
                pieces = [Piece('A','view',i,i+1,red,3-red) for i in range(3)
                          if (mask >> i) & 1 for red in [sum(bits[i*3:i*3+3])]]
                answer = majority(3,3,pieces)
                if answer != 'unknown' or mask == 7:
                    self.assertEqual(answer, 'red' if sum(bits)>4 else 'blue')
        self.assertEqual(majority(2,2,[Piece(None,'v',0,2,2,2)]),'tie')
        self.assertEqual(majority(2,2,[Piece(None,'v',0,2,3,2)]),'unknown')

