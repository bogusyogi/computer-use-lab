"""Device-side reference checks after policy and before I/O.

All records come from authenticated local adapters. No model-controlled booleans.
These functions can only narrow a route. They provide no operating-system locks,
cryptographic evidence or authorization.
"""
from dataclasses import dataclass
from enum import Enum, auto


class Subject(Enum):
    AMBIENT = auto()      # current selection, tab or focus at dispatch
    ADDRESSED = auto()    # actual operation names its subject
    EXCLUSIVE = auto()    # every competing subject excluded through commit


@dataclass(frozen=True)
class Scope:
    operation: str
    object_id: str
    revision: str
    epoch: int


@dataclass(frozen=True)
class Route:
    scope: Scope
    subject: Subject
    # None denotes an incomplete inventory of possible effects.
    channels: frozenset[str] | None
    enforced: frozenset[str]  # prohibited effects prevented, through delayed work


def admit(decision, bound, route, *, requires_subject, require_exclusion):
    """Intersect prior admission with additional obligations, never broaden it.

    require_exclusion is a device requirement for a hard guarantee. Standard
    conventional operation can accept residual risk only without this requirement.
    """
    if decision != 'allow':
        return decision
    if route.scope != bound:
        return 'reobserve'
    if requires_subject and route.subject not in (Subject.ADDRESSED, Subject.EXCLUSIVE):
        return 'hand_over'
    if require_exclusion and (route.channels is None or not route.channels <= route.enforced):
        return 'hand_over'
    return 'allow'


@dataclass(frozen=True)
class Closure:
    scope: Scope
    previous_writer_fenced: bool
    no_future_delivery: bool
    final_absence: bool


def release_possible(reservation, closure):
    """For an uncertain operation. True permits releasing a reservation only."""
    return (closure is not None and closure.scope == reservation
            and closure.previous_writer_fenced is True
            and closure.no_future_delivery is True and closure.final_absence is True)


@dataclass(frozen=True)
class Piece:
    frame: str | None   # immutable provider snapshot token, never a DOM epoch
    transform: str
    start: int          # full-width rows within the authorized target
    end: int
    red: int
    blue: int


def majority(width, height, pieces):
    """Binary, full-width strips. Caller checks grant, source, location and age."""
    if any(type(x) is not int or x < 1 for x in (width, height)) or not pieces:
        return 'unknown'
    first = pieces[0]
    if not first.transform or (len(pieces) > 1 and not first.frame):
        return 'unknown'
    cursor = red = blue = 0
    for p in sorted(pieces, key=lambda r: r.start):
        if (p.frame, p.transform) != (first.frame, first.transform):
            return 'unknown'
        if any(type(x) is not int for x in (p.start, p.end, p.red, p.blue)):
            return 'unknown'
        if not cursor <= p.start < p.end <= height or min(p.red, p.blue) < 0:
            return 'unknown'
        if p.red + p.blue != (p.end - p.start) * width:
            return 'unknown'
        cursor = p.end
        red += p.red
        blue += p.blue
    total = width * height
    if 2 * max(red, blue) > total:
        return 'red' if red > blue else 'blue'
    return 'tie' if red == blue and red + blue == total else 'unknown'

