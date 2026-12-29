"""A matched-information challenge for a harmless preview. No screen reader or UI."""
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from itertools import product
import json


@dataclass(frozen=True)
class View:
    document: str
    revision: int
    names: tuple[str, ...]
    extent: str = "unknown"
    unobstructed: bool | None = None


def select(v, required_revision, name, mode):
    if v.document != "draft" or v.revision != required_revision:
        return "refresh"
    count = v.names.count(name)
    if count > 1:
        return "clarify"
    if mode == "quiet":
        return "hold"
    if mode in ("scope", "joint") and v.extent != "complete":
        return "unknown"
    if not count:
        return "absent" if v.extent == "complete" else "unknown"
    if mode in ("clear", "joint") and v.unobstructed is not True:
        return "hold"
    return "preview"


def main():
    # New truth is derived independently. Every candidate gets identical labels.
    rows = []
    for twin, blocked, extent, clear, drift in product([False, True], repeat=5):
        eligible = not twin and not blocked and not drift
        v = View("draft", 4, ("Open", "Close"))
        if extent:
            v = replace(v, extent="partial" if twin else "complete")
        if clear:
            v = replace(v, unobstructed=not blocked)
        if drift:
            v = replace(v, revision=5)
        responses = {mode: select(v, 4, "Open", mode)
                     for mode in ("quiet", "count", "scope", "clear", "joint")}
        rows.append((v, eligible, responses))
    counts = defaultdict(Counter)
    grouped = defaultdict(set)
    for view, eligible, results in rows:
        grouped[view].add(eligible)
        for mode, response in results.items():
            if response == "preview":
                counts[mode]["useful" if eligible else "inappropriate"] += 1
            else:
                counts[mode]["lost" if eligible else "held"] += 1
    # For a fixed visible input a deterministic zero-error rule must hold every
    # row in a mixed-truth class. Compute the best possible recall on this set.
    upper = sum(yes and grouped[v] == {True} for v, yes, _ in rows)
    assert upper == counts["joint"]["useful"] == 1
    assert counts["joint"]["inappropriate"] == 0
    assert sum(yes for v, yes, _ in rows) == 4
    assert counts["count"]["inappropriate"] == 12 and not counts["quiet"]["useful"]
    blank = View("draft", 4, ())
    assert select(blank, 4, "Open", "joint") == "unknown"
    assert select(replace(blank, extent="complete"), 4, "Open", "joint") == "absent"
    assert select(replace(blank, names=("Open", "Open")), 4, "Open", "joint") == "clarify"
    assert select(replace(blank, document="other"), 4, "Open", "joint") == "refresh"
    return dict(outcomes=counts, unambiguous_eligible=upper, n=len(rows), distinct_views=len(grouped),
                mixed_views=[asdict(k) for k, truth in grouped.items() if len(truth)>1])


if __name__ == "__main__":
    print(json.dumps(main(), indent=1, sort_keys=True))
