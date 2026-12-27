"""After inspecting results.json, challenge sparse jitter using interleaved rows.
The sensors, their stop rules and the scoring logic remain frozen.
"""
import argparse
import json
import random
import sys

from sense import COLORS, fixture, run


def stripes(family, seed, twin):
    assert family == "stripes"
    html,_,name,_,box = fixture("bands",seed,twin)
    n = box[2]
    g = random.Random(seed + 39000)
    lead,other = g.sample(["red","blue"], 2)
    phase = g.randrange(10)
    if twin:
        lead,other = other,lead
    # Repeated cycles of 6 leading rows, 4 opposite. Every size is a multiple of 10.
    patches = [(COLORS[lead if (y+phase)%10 < 6 else other],0,y,n,1) for y in range(n)]
    areas = {lead: 6*n*n//10, other: 4*n*n//10}
    return html, patches, name, areas, box


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    args=parser.parse_args()
    out=run(args.chromium, families=("stripes",), generate=stripes, run_seed=830211)
    json.dump(out,sys.stdout,separators=(",",":"))
    print()
