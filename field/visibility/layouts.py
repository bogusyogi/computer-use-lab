"""Reconstruct layout metadata only. No rendering and no input to any application."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import random
import sys

ROOT = Path(__file__).resolve().parents[2]


def offline(event, args):
    if event in ("socket.connect", "socket.bind", "socket.getaddrinfo", "subprocess.Popen", "os.system"):
        raise RuntimeError("layout replay is offline")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def judge(row):
    """The site recorded a hit. Silence is not evidence the caller abstained."""
    if row["case"] == "there":
        return dict(right="useful", nothing="no_hit", wrong="wrong_target")[row["result"]]
    return "quiet" if row["result"] == "nothing" else "hit_" + row["case"]


def main():
    src = ROOT / "sight/sight.py"
    final = ROOT / "results/final/sight.json"
    records = json.loads(final.read_bytes())
    assert records["source"] == digest(src)
    sys.addaudithook(offline)
    sys.path.insert(0, str(src.parent))
    import sight
    assert Path(sight.__file__).resolve() == src
    grouped = defaultdict(dict)
    for row in records["rows"]:
        by_arm = grouped[row["seed"]]
        assert row["arm"] not in by_arm
        by_arm[row["arm"]] = row
    assert len(grouped) == 480
    counts = defaultdict(lambda: defaultdict(Counter))
    potential = defaultdict(Counter)
    pairs = defaultdict(lambda: defaultdict(Counter))
    hints = defaultdict(lambda: defaultdict(Counter))
    rendered = set()
    kinds = Counter()
    cases = Counter()
    for seed, arms in grouped.items():
        assert set(arms) == set(sight.ARMS)
        key, = {(r["kind"], r["case"], r["style"], r["want"]) for r in arms.values()}
        kind, case, style, want = key
        cases[kind, case, style] += 1
        kinds[kind] += 1
        target, layout = sight.screen(random.Random(5000000+seed), kind, case, style)
        assert want == target
        keydata = dict(layout)
        if style != "busy":
            del keydata["seed"]
        rendered.add(json.dumps(keydata, sort_keys=True))
        matches = [b for b in layout["items"] if b["text"] == want]
        visible = [b for b in matches if not b["painted"]]
        assert len(matches) == dict(there=1, absent=0, twice=2, half_covered=1)[case]
        n = str(len(visible))
        potential[kind][case + "_" + n] += 1
        for arm, r in arms.items():
            counts[kind][arm][judge(r)] += 1
            pairs[kind][arm][judge(arms["tree"]) + "/" + judge(r)] += 1
            if kind == "mixed":
                hints[case + "_" + n][arm][r["result"]] += 1
    assert len(cases) == 48 and set(cases.values()) == {10}
    pilots = {}
    for filename in ("round1", "round2"):
        p = ROOT / ("results/pilots/sight/" + filename + ".json")
        old = json.loads(p.read_bytes())
        first = {r["seed"]: r for r in old["rows"] if r["arm"] == "tree"}
        pilots[filename] = dict(rows=len(old["rows"]), seeds=len(first), source=old["source"],
            sha256=digest(p), same_source=old["source"] == records["source"],
            same_seed=sum(i in grouped for i in first),
            shared_key=sum(i in grouped and all(r[k] == grouped[i]["tree"][k] for k in ("want", "case", "kind"))
                           for i, r in first.items()))
    return dict(matched_layouts=len(grouped), distinct_layouts=len(rendered), by_surface=kinds,
                input_sha256=digest(final), source=records["source"], original=counts, versus_tree=pairs,
                exposed_matches=potential, mixed_by_exposed_matches=hints, pilots=pilots)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, indent=1))
