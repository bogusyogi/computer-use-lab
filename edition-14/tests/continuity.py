"""Small non-actuating checks for local records and context handoff.

All inputs have already been authenticated and schema-validated by the caller.
Only the device ledger may update grants, effects, approvals or prompt balances.
"""
from dataclasses import dataclass


def projection(detail, operation, count):
    """Apply after DriverDetail schema validation, using trusted schedule data."""
    members = detail['members']
    fault = detail['fault_index']
    if detail['operation'] != operation or type(count) is not int or not 1 <= count <= 64:
        raise ValueError('schedule_mismatch')
    if len(members) != count or (fault is not None and not 0 <= fault < count):
        raise ValueError('schedule_mismatch')
    states = {m['state'] for m in members}
    release = 'released' if detail['cleanup'] == 'released' else 'unknown'
    if ('uncertain' in states or detail['cleanup'] == 'unknown'
            or detail['code'] == 'delivery_uncertain'):
        return 'unknown', release
    if states == {'not_sent'}:
        if release != 'released':
            raise ValueError('unexplained_cleanup')
        return 'not_sent', release
    return 'sent', release


@dataclass(frozen=True)
class Binding:
    session: str
    task: str
    controller_epoch: int
    intent_rev: int
    policy_rev: str
    qualification: str
    tools_rev: str
    disclosure_rev: str


@dataclass(frozen=True)
class Checkpoint:
    binding: Binding
    cursor: int
    pending: tuple[str, ...] = ()


class Candidate:
    """Metadata only. Device compares and promotes under the controller lock.

    Replay source is the permitted, ordered journal projection. No model can
    issue checkpoints. Each cursor step is a record, including a redacted one.
    """
    def __init__(self, checkpoint):
        self.base = checkpoint
        self.cursor = checkpoint.cursor
        self.closed = bool(checkpoint.pending)

    def catch_up(self, item):
        if (self.closed or item.binding != self.base.binding or item.pending
                or item.cursor != self.cursor + 1):
            self.closed = True
            return False
        self.cursor = item.cursor
        return True

    def promote(self, live, *, at_boundary, permitted, current, within_budget):
        ready = (not self.closed and live.binding == self.base.binding
                 and self.cursor == live.cursor and not live.pending
                 and all(x is True for x in (at_boundary, permitted, current, within_budget)))
        self.closed = True
        return ready


def continuation(*, local, qualified, prefix_matches, parser_reset, boundary, authorized):
    """Both paths invalidate all former tool fragments. Neither emits an action."""
    if authorized is not True:
        return 'hold'
    return 'recompute_suffix' if all(v is True for v in
        (local, qualified, prefix_matches, parser_reset, boundary)) else 'fresh_turn'
