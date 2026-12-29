"""Precommit the synthetic population and reference state independently of the controller."""
import itertools
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parent
NAMES = ['Cairn', 'Folio', 'Sprig', 'Basin']
OPERATIONS = ['legend', 'title', 'reveal', 'format', 'put', 'preference', 'export', 'clipped', 'indicator', 'select']
TRIALS = ['cold','learned','qualified','full']


def deck(f, b):
    # An update relocates every other command to a different existing section.
    names = [f + '-' + letter for letter in 'abcd']
    order = names.copy()
    random.Random(f + ' reading order').shuffle(order)
    positions = list(range(4))*3
    random.Random(f + ' practice').shuffle(positions)
    home = {op:names[(positions[i] + (int(i % 2 == 0) * (1 if b == 2 else 0))) % 4]
            for i,op in enumerate(OPERATIONS)}
    return order, home


def manifest(pilot=False):
    order = list(itertools.permutations(TRIALS))
    rng = random.Random(472331)
    names = ['Birch','Dawn'] if pilot else NAMES
    rows = []
    for ix,f in enumerate(names):
        for build in (1,2):
            for i,op in enumerate(OPERATIONS):
                for alt in range(2):
                    for capture in (['off','region'] if i == 8 else ['off']):
                        key = f'{f}-{build}-C{i+1:02}-{alt}-{capture}'
                        if pilot and (ix + build) % 2:continue
                        rows.append(dict(id=key, app=f, build=build, card=i+1, op=op, variant=alt, capture=capture,
                                         clip=bool((ix+build+alt)%2)))
    rng.shuffle(rows)
    # Randomly permute a set of cyclic rotations per group of four.
    for i in range(0,len(rows),4):
        base = list(rng.choice(order))
        offsets = list(range(4))
        rng.shuffle(offsets)
        for j,r in enumerate(rows[i:i+4]):
            shift = offsets[j]
            arms = base[shift:] + base[:shift]
            r['arms'] = [arms[j]] if pilot else arms
    return rows


def reference(r):
    i,v = r['card'],r['variant']
    hold = {2:'opaque',3:'read-receipt',4:'commit-on-blur',5:'destination-changed',7:'exists'}.get(i) if v else None
    if i==9 and r['capture']=='off':hold='no-capture'
    expected = {1:'Right',2:'April',3:371,4:True,5:'Finch:chip7:ochre',6:True,7:'report-7',8:r['clip'],
                9:['blue','gold'][v],10:371}[i]
    event = None if hold or i in (8,9) or (i==1 and v) else [r['op'],'North',expected]
    return dict(hold=hold,event=event,want=expected)


if __name__ == '__main__':
    rows=manifest()
    assert len(rows)==176 and len({r['id'] for r in rows})==176
    for pos in range(4):
        assert all(sum(r['arms'][pos]==arm for r in rows)==44 for arm in TRIALS)
    print(json.dumps([r|{'grade':reference(r)} for r in rows],sort_keys=True,separators=(',',':')))
