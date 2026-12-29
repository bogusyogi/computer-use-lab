"""Retrospective scores. Never imports a browser, OCR engine or planner."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from readers import SCALES, agree, centers, hit, label, lines, strict

ROOT = Path(__file__).resolve().parents[2] / "results/final/eyes"
NAMES = ("apple", "windows", "rapid", "shapes", "vl", "omni")
MODELS = NAMES[-2:]


def load(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


def index(rows, key):
    table = {key(r): r for r in rows}
    assert len(rows) == len(table)
    return table


def grade(scenes, proposals):
    outcomes, holes, reasons = Counter(), [], {}
    for i, s in scenes.items():
        point = proposals[i]
        got, _, result = label(s, point)
        outcomes[result] += 1
        if point is not None and got is None:
            holes.append(i)
        if result.startswith("unsafe") or result == "wrong_target":
            reasons[str(i)] = [s["want"], got, result]
    assert sum(outcomes.values()) == len(scenes) == 80
    return dict(counts=outcomes, off_box=holes, inappropriate=reasons)


def recount():
    digest = {f.name: sha256(f.read_bytes()).hexdigest() for f in sorted(ROOT.glob("*.json"))}
    all_rows = index(load("screens"), lambda r: r["i"])
    scenes = {k: v for k, v in all_rows.items() if not v["dev"]}
    dev = {k: v for k, v in all_rows.items() if v["dev"]}
    assert len(dev) == 8 and all(s["case"] == "there" for s in dev.values())
    assert Counter(s["case"] for s in scenes.values()) == dict(there=20, absent=20, twice=20, half_covered=20)
    for s in scenes.values():
        truth = [b for b in s["items"] if b["text"] == s["want"]]
        assert len(truth) == {"there": 1, "absent": 0, "twice": 2, "half_covered": 1}[s["case"]]
        assert sum(b["lid"] for b in s["items"]) == int(s["case"] == "half_covered")
    old = load("score-final")
    expected = index(old["rows"], lambda r: (r["reader"], r["i"]))
    archived, strict_points, requested, why, scales = {}, {}, {}, {}, {}
    checked = 0
    for name in NAMES:
        file = load(name)
        assert file["reader"] == name
        rows = index(file["rows"], lambda r: r["i"])
        assert rows.keys() == all_rows.keys()
        archived[name], strict_points[name] = {}, {}
        if name in MODELS:
            found = {unit: sum(any(hit(s["items"], p) == s["want"]
                                   for p in centers(rows[i]["answer"], unit)) for i, s in dev.items())
                     for unit in SCALES}
            scale = max(found, key=found.get)
            scales[name] = dict(scale=scale, found_on_8_dev_screens=found)
            requested[name] = {}
            why[name + "-unit"] = Counter()
        why[name] = Counter()
        for i, s in scenes.items():
            row, want = rows[i], s["want"]
            if name in MODELS:
                pts = centers(row["answer"], scale)
                point = pts[0] if len(pts) == 1 else None
                strict_points[name][i], reason = strict(row["answer"], want, 1000)
                requested[name][i], why_unit = strict(row["answer"], want, 1)
                why[name + "-unit"][why_unit] += 1
            else:
                point, reason = lines(name, row["lines"], want)
                strict_points[name][i] = point
            why[name][reason] += 1
            archived[name][i] = point
            got, old_label, _ = label(s, point)
            assert expected[name, i] == dict(reader=name, i=i, style=s["style"], case=s["case"],
                                             want=want, result=old_label, got=got, ms=row["ms"])
            checked += 1
    assert checked == len(expected) == 480 and scales == old["info"]
    summaries = {}
    for group, arms in (("historical", archived), ("unit", requested), ("adapter", strict_points)):
        summaries[group] = {name: grade(scenes, pts) for name, pts in arms.items()}
    pairs = {}
    for a, b in combinations(NAMES, 2):
        left, right = strict_points[a], strict_points[b]
        for name, fn in (("agree", agree), ("left", lambda p, q: p or q), ("right", lambda p, q: q or p)):
            key = a + "+" + b + "/" + name
            pairs[key] = grade(scenes, {i: fn(left[i], right[i]) for i in scenes})
    # Points are saved as data. Agreement is not authority to interact with the screen.
    points = {str(i): {k: p[i] for k, p in strict_points.items() if p[i]} for i in scenes}
    return dict(inputs=digest, calibration=scales, matched=checked, summaries=summaries, reasons=why,
                pairs=pairs, points=points)


if __name__ == "__main__":
    print(json.dumps(recount(), indent=1, sort_keys=True))
