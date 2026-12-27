"""Offline driver examples. No capture, OS injection or network access.

The device owns the current session, grants, monotonic clock and effect ledger.
A driver passes trusted metadata to these guards, never raw frames or handles.
Each EdgeBook is for one exclusive input lease. Its callbacks model bounded,
synchronous decisions and delivery observations without performing actual input.
"""
from collections import deque
from dataclasses import dataclass
from enum import Enum
from threading import Event, Lock


def _uint(v):
    return type(v) is int and 0 <= v < 2**64


@dataclass(frozen=True)
class FrameScope:
    session: str
    surface: str
    generation: int
    epoch: int
    layout: int  # changes with viewport, transform, DPI or display changes
    width: int
    height: int

    def __post_init__(self):
        if not all(type(v) is str and v for v in (self.session, self.surface)):
            raise ValueError("invalid_scope")
        if not all(_uint(v) for v in (self.generation, self.epoch, self.layout,
                                      self.width, self.height)) or not self.width or not self.height:
            raise ValueError("invalid_geometry")


@dataclass(frozen=True)
class FrameRef:
    scope: FrameScope
    seq: int
    captured_ns: int  # mapped into the device clock before admission
    iteration: int | None


class FrameFence:
    """Single-owner metadata ring for one capture generation requiring exclusion.

    Arm only after proving acquisition is permissible and temporary protection
    is active. Drop the whole generation on reconfiguration. A buffered frame
    may only be consumed after the exact active exclusion revision is observed.
    Freshness grants no authority to capture, disclose or dispatch.
    """
    def __init__(self, scope, required_iteration, max_age_ns, capacity=8):
        if (not isinstance(scope, FrameScope) or not _uint(required_iteration)
                or not _uint(max_age_ns) or not max_age_ns or not _uint(capacity)
                or not 1 <= capacity <= 64):
            raise ValueError("invalid_fence")
        self._scope = scope
        self._iteration = required_iteration
        self._age = max_age_ns
        self._ring = deque(maxlen=capacity)
        self._last_seq = self._change = self._clock = -1
        self._closed = False

    def invalidate(self):
        """Call on capture revocation, reconnect, layout or exclusion change."""
        self._ring.clear()
        self._closed = True

    def video_gap(self, through_seq):
        self._ring.clear()
        if not _uint(through_seq):
            self.invalidate()
        else:
            self._last_seq = max(self._last_seq, through_seq)

    def user_input(self, at_ns):
        self._ring.clear()
        if not _uint(at_ns):
            self.invalidate()
        else:
            self._change = max(self._change, at_ns)

    def _matches(self, frame, now_ns):
        if not _uint(now_ns) or now_ns < self._clock:
            self.invalidate()
            return False
        self._clock = now_ns
        return (not self._closed and frame.scope == self._scope
                and _uint(frame.seq) and _uint(frame.iteration) and frame.iteration == self._iteration
                and _uint(frame.captured_ns) and frame.captured_ns > self._change
                and 0 <= now_ns - frame.captured_ns <= self._age)

    def admit(self, frame, now_ns, *, capture_live, protection_live):
        """Post-acquisition metadata check. It cannot authorize an initial read."""
        if capture_live is not True or protection_live is not True:
            self.invalidate()
            return False
        if frame.scope != self._scope or not _uint(frame.iteration) or frame.iteration > self._iteration:
            self.invalidate()
            return False
        if not self._matches(frame, now_ns) or frame.seq <= self._last_seq:
            return False
        self._last_seq = frame.seq
        self._ring.append(frame)
        return True

    def fresh(self, frame, now_ns, live_scope):
        if live_scope != self._scope:
            self.invalidate()
            return False
        return self._matches(frame, now_ns) and frame in self._ring


class Submission(Enum):
    SENT = "sent"
    NOT_SENT = "not_sent"
    UNKNOWN = "unknown"


class Release(Enum):
    RELEASED = "released"
    FAILED = "cleanup_failed"
    CONFLICT = "ownership_conflict"
    UNKNOWN = "unknown"


def _allows(check, *args):
    try:
        return check(*args) is True
    except Exception:
        return False


def _submit(send, control, down):
    try:
        outcome = send(control, down)
    except Exception:
        return Submission.UNKNOWN
    return outcome if isinstance(outcome, Submission) else Submission.UNKNOWN


class EdgeBook:
    """Serialized record for key and button edges of one admitted gesture.

    The control is an internal stable ID. Never expose it in diagnostics.
    Only bounded local callbacks belong inside this critical section.
    """
    def __init__(self):
        self._owned = []
        self._unknown = False
        self._stopping = Event()
        self._lock = Lock()
        self._release = None

    def cancel(self):
        """Signal stop immediately. A submission past its permit may still arrive."""
        self._stopping.set()

    def edge(self, control, down, *, permit, operator_free, submit):
        with self._lock:
            if (self._stopping.is_set() or type(down) is not bool
                    or not isinstance(control, str) or not control
                    or down == (control in self._owned)
                    or not _allows(operator_free, control)):
                self.cancel()
                return Submission.NOT_SENT
            if not _allows(permit, control, down) or self._stopping.is_set():
                self.cancel()
                return Submission.NOT_SENT
            result = _submit(submit, control, down)
            if result is Submission.SENT:
                if down:
                    self._owned.append(control)
                else:
                    self._owned.remove(control)
            elif result is Submission.UNKNOWN:
                self._stopping.set()
                self._unknown = True
                if not down:
                    self._owned.remove(control)  # never replay an uncertain up
            else:
                self.cancel()
            return result

    def stop(self, *, cleanup_permit, submit):
        """Close once. Check physical ownership and cleanup scope for each up.

        Ambiguous submissions require reconciliation. A denied or failed cleanup
        stays unresolved for operator review, with no automatic second attempt.
        """
        self._stopping.set()
        with self._lock:
            if self._release is not None:
                return self._release
            failed = conflict = False
            for control in reversed(self._owned.copy()):
                if not _allows(cleanup_permit, control):
                    conflict = True
                    continue
                outcome = _submit(submit, control, False)
                if outcome is Submission.SENT:
                    self._owned.remove(control)
                elif outcome is Submission.UNKNOWN:
                    self._unknown = True
                else:
                    failed = True
            self._release = (Release.UNKNOWN if self._unknown else Release.FAILED if failed
                             else Release.CONFLICT if conflict else Release.RELEASED)
            return self._release


class MotionState(Enum):
    DONE = "done"
    UNCERTAIN = "uncertain"
    NOT_SENT = "not_sent"


@dataclass(frozen=True)
class Motion:
    index: int
    state: MotionState
    late_ns: int | None = None


def motion_report(count, observations, *, fault_index=None):
    """Only segments of one checked gesture. Return index order, never a prefix.

    A missing report means uncertain. A fault locates an anomaly and proves
    nothing about the other indices. Even all done needs effect verification.
    """
    if not _uint(count) or not 1 <= count <= 64:
        raise ValueError("invalid_count")
    if fault_index is not None and (not _uint(fault_index) or fault_index >= count):
        raise ValueError("invalid_fault")
    rows = {}
    for item in observations:
        if (not isinstance(item, Motion) or not _uint(item.index) or item.index >= count
                or item.index in rows or not isinstance(item.state, MotionState)
                or (item.late_ns is not None and not _uint(item.late_ns))):
            raise ValueError("invalid_motion")
        rows[item.index] = item
    motions = tuple(rows.get(i, Motion(i, MotionState.UNCERTAIN)) for i in range(count))
    return motions, fault_index

@dataclass(frozen=True)
class FocusIdentity:
    """Trusted logical tokens scoped to the current AX provider and session."""
    process_instance: str
    window: str
    document: str
    account: str
    element: str
    generation: int


def focus_matches(expected, actual, *, frontmost, unique, timely, modal_clear):
    """Confirmation only. OS adapter must establish every token independently of z-order."""
    def valid(x):
        return (isinstance(x, FocusIdentity) and _uint(x.generation)
                and all(type(k) is str and k for k in
                        (x.process_instance, x.window, x.document, x.account, x.element)))
    return (all(x is True for x in (frontmost, unique, timely, modal_clear))
            and valid(expected) and valid(actual) and actual == expected)


_REFUSALS = frozenset(('layout_changed', 'focus_scope', 'hit_scope', 'modifier_busy',
                       'clipboard_changed', 'frame_expired', 'authority_changed',
                       'device_refused'))


def refusal_code(candidate, *, definitely_unsent):
    """Local reason for one rejected primitive. Never format a native error object."""
    if definitely_unsent is not True:
        return 'delivery_uncertain'
    return candidate if type(candidate) is str and candidate in _REFUSALS else 'device_refused'

