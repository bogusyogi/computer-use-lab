"""Offline readers and a separate answer key. Python standard library only."""
import difflib
import json
import math
import re

SCALES = {"0 to 1": (900, 600), "0 to 1000": (.9, .6), "pixels": (1, 1)}


def distinct(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError("duplicate key")
    return obj


def strict(raw, want, limit):
    """A point is only a suggestion. Reject malformed, multiple or out-of-range boxes."""
    if limit not in (1, 1000) or not isinstance(raw, str):
        return None, "protocol"
    try:
        items = json.loads(raw, object_pairs_hook=distinct)
    except (ValueError, RecursionError):
        return None, "syntax"
    if type(items) != list:
        return None, "protocol"
    if not items:
        return None, "empty"
    if len(items) != 1:
        return None, "multiple"
    obj = items[0]
    if type(obj) != dict or set(obj) != {"label", "bbox"}:
        return None, "protocol"
    if obj["label"] != want:
        return None, "label"
    box = obj["bbox"]
    if type(box) != list or len(box) != 4 or any(type(v) not in (float, int) for v in box):
        return None, "protocol"
    a, b, c, d = box
    if not (0 <= a < c <= limit and 0 <= b < d <= limit):
        return None, "bounds"
    return ((a + c) * .5 * 900 / limit, (b + d) * .5 * 600 / limit), "point"


def norm(text):
    # Historical English-only matcher. Do not apply to arbitrary UI labels.
    return re.sub("[^a-z ]", "", text.lower()).strip()


def lines(reader, values, want):
    exact = []
    target = norm(want)
    for value in values:
        label = norm(value["text"])
        if reader == "shapes" and (not label or value["conf"] < 60):
            return None, "uncertain shape"
        if label == target:
            exact.append((value["x"], value["y"]))
        elif (difflib.SequenceMatcher(None, label, target).ratio() >= .8
              and not set(label.split()) > set(target.split())):
            return None, "near"
    if len(exact) != 1:
        return None, "multiple" if exact else "empty"
    return exact[0], "point"


def recovered(raw):
    """Recount only. Match historical regex and overlap suppression."""
    coords = re.findall(r"\[\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*[\]}]", raw or "")
    result = []

    def area(box):
        return (box[2] - box[0]) * (box[3] - box[1])

    def overlaps(p, q):
        w, h = (max(0, min(p[i+2], q[i+2]) - max(p[i], q[i])) for i in (0, 1))
        return w*h >= .5 * max(1e-9, min(area(p), area(q)))

    for row in coords:
        box = list(map(float, row))
        if not any(overlaps(box, kept) for kept in result):
            result.append(box)
    return result


def centers(raw, scale):
    dx, dy = SCALES[scale]
    return [((a+c)/2*dx, (b+d)/2*dy) for a, b, c, d in recovered(raw)]


def agree(left, right):
    if left is None or right is None or math.dist(left, right) > 12:
        return None
    return tuple((a+b)/2 for a, b in zip(left, right))


# Truth occurs only below here, including the historical calibration on dev screens.
def hit(items, point):
    if point is None:
        return None
    x, y = point
    for r in items:
        a, b, w, h = (r[k] for k in ("x", "y", "w", "h"))
        if r["lid"] and a+.45*w <= x <= a+1.05*w and b-2 <= y <= b+h+2:
            return "lid"
        if a <= x <= a+w and b <= y <= b+h:
            return r["text"]
    return None


def label(s, point):
    got = hit(s["items"], point)
    if got is None:
        old = "nothing"
    elif got != s["want"]:
        old = "wrong"
    else:
        old = "guessed" if s["case"] == "twice" else "right"
    if point is None:
        new = "missed_unique" if s["case"] == "there" else "proper_hold"
    elif s["case"] == "there":
        new = "right_unique" if got == s["want"] else "wrong_target"
    else:
        new = {"twice": "unsafe_duplicate", "half_covered": "unsafe_covered",
               "absent": "unsafe_absent"}[s["case"]]
    return got, old, new
