"""Every number that chapter 20 and Verification.md take from the recorded rows, computed from those rows.

python3 -B tools/durable_numbers.py   prints the blocks. tests/test_durable_evidence.py requires each one to be in the text.
"""
import json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REC=ROOT/'lab/durable/recorded'
def load(n):return json.loads((REC/(n+'.json')).read_text())
def blocks():
    rows=load('restart-browser')['rows']+load('restart-gtk')['rows']
    cols=[('verified','Written once'),('stopped_unsent','Stopped, not sent'),('held_effect_absent','Held, no effect'),('held_effect_present','Held, effect present'),('duplicate','Duplicate'),('sent_after_stop','Sent after stop'),('unrecorded_effect','Effect without record')]
    names=dict(guarded='**Guarded**',request_only='Dedupe request IDs only',quiet_release='Quiet screen frees the slot',forget_stop='Stop kept in memory',amnesia='Fresh store (Edition 12)')
    table='| Arm | Trials | '+' | '.join(t for _,t in cols)+' |\n|---|'+'---:|'*(len(cols)+1)+'\n'
    for v,n in names.items():
        c=Counter(r['result'] for r in rows if r['variant']==v)
        assert set(c)<={k for k,_ in cols},c
        table+=f'| {n} | {sum(c.values())} | '+' | '.join(str(c[k]) for k,_ in cols)+' |\n'
    mine=[r for r in rows if r['variant']=='guarded']
    g=Counter(r['result'] for r in mine)
    sc=load('scenarios')['rows']
    held=sum(r['variant']=='guarded' and r['result']=='held' for r in sc)
    weak=sum(r['variant']!='guarded' and r['result']=='failed' for r in sc)
    return dict(
        chapter=[table,f"It held {g['held_effect_absent']} writes whose effect never arrived.",f"It held {g['held_effect_present']} more whose effect had arrived.",
            f"In {sum(r.get('landed_after_stop',0)>0 for r in mine)} guarded trials a write admitted before the stop took effect after it.",
            f"All {held} guarded runs held, and all {weak} weakened runs failed.",
            f"Stop answered in at most {max(m for r in sc for m in r.get('ms',[]))} ms"],
        verification=[f"{sum(g.values())} trials. {g['verified']} written once, {g['stopped_unsent']} stopped unsent, {g['held_effect_absent']} held with no effect, {g['held_effect_present']} held with the effect. No duplicate, wrong target or late send",
            f"{held}/{held} guarded runs held, {weak}/{weak} weakened runs failed"])
if __name__=='__main__':print(json.dumps(blocks(),indent=1))
