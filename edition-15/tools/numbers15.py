"""Every number chapter 22 takes from the Edition 15 recordings, computed from their rows.

python3 -B tools/numbers15.py           prints the blocks. tests/test_evidence15.py requires each one to be in the chapter.
"""
import json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REC=ROOT/'lab/durable/recorded15'
STOCK=sorted(p for p in REC.glob('stock/*.json'))
ROWS=sorted(p for p in REC.glob('rows/*.json'))
NAMES=dict(notepad='Notepad',textedit='TextEdit')
def load(n):return json.loads((REC/(n+'.json')).read_text())
def arm(r):return r.get('variant',r.get('arm','guarded'))
def split(rows):return [r for r in rows if arm(r)=='guarded'],[r for r in rows if arm(r)!='guarded']
def pick(rows,**k):return [r for r in rows if all(r.get(a)==b for a,b in k.items())]
def blocks():
    out=[]
    r=load('review15')['rows']
    g,w=split(r)
    clicks=[x for x in g if not x['case'].startswith('fits')]
    assert not any(x['faults'] for x in g)
    out.append(f"| Click, stop and replacement on live Chromium | {len(clicks)} | {sum(x['commits'] for x in clicks)} clicked the target once, {sum(x['commits']==0 for x in clicks)} gave no input; no other button, no input before admission |")
    old=[x for x in w if x['case'] in ('swap','label')]
    fixed=[x for x in old if x['seam']!='random']
    rnd=[x for x in old if x['seam']=='random']
    hit=lambda xs:sum('other_button' in x['faults'] for x in xs)
    out.append(f"Edition 14's click reached the other button in {hit(fixed)} of {len(fixed)} staged trials and {hit(rnd)} of {len(rnd)} random ones.")
    fits=[x for x in g if x['case'].startswith('fits')]
    out.append(f"The new check was right in {len(fits)} of {len(fits)} layouts. The old one was wrong in {sum(x['edition14']!=x['reply'] for x in fits)}.")
    m=load('matrix-browser')['rows']+load('matrix-gtk')['rows']
    g,_=split(m)
    c=Counter(x['result'] for x in g)
    assert not any(x['faults'] for x in g)
    out.append(f"| Kill matrix, Chromium and GTK | {len(g)} | {c['verified']} written once, {c['stopped_unsent']} stopped unsent, {c['held_effect_absent']+c['held_effect_present']} held |")
    g,w=split(load('scenarios')['rows']+load('live14')['rows']+load('live14-gtk')['rows'])
    out.append(f"| Earlier guard scenarios, repeated | {len(g)} | {sum(x['result']=='held' for x in g)} held; {sum(x['result']=='failed' for x in w)} of {len(w)} control runs failed |")
    g,_=split(load('neovim')['rows']+load('geany')['rows'])
    c=Counter(x['result'] for x in g)
    assert not any(x['faults'] for x in g)
    out.append(f"| Bound save, Neovim and Geany | {len(g)} | {c['saved']} saved, {c['held']} held, {c['held_reserved']} held reserved; no wrong document |")
    g,_=split(load('storage')['rows'])
    c=Counter(x['result'] for x in g)
    out.append(f"| Storage failure | {len(g)} | {c['safe']} safe, {c['nothing_lost']} cut that lost nothing, {c['limit_unacknowledged_stop_lost']} unstored stop lost, {c['duplicate']} written twice on a lying disk |")
    c=Counter(x['result'] for x in load('clickwait')['rows'])
    out.append(f"| Stop while the button is not ready | {sum(c.values())} | {c['held']} held |")
    t=[json.loads(l) for l in (REC/'campaign/traces.jsonl').read_text().splitlines()]
    out.append(f"| Frozen fault schedule, cohort 15 | {len(t)} | {sum(x['result']=='verified' and len(x['after']['commits'])==1 for x in t)} written exactly once |")
    c=Counter((x['limit'],x['result']) for x in load('clickload')['rows'])
    n=Counter(x['limit'] for x in load('clickload')['rows'])
    for l in (100,250,1000):out.append(f"| {l} ms | {n[l]} | {n[l]-c[l,'clicked']} |")
    table='| Application and system | Saved the right document | Changed, blocked or stopped first: nothing saved | Crash: never saved twice | Shortcut or lookup without identity: wrong document |\n|---|---:|---:|---:|---:|\n'
    for p in STOCK:
        d=json.loads(p.read_text())
        g,w=split(d['rows'])
        frac=lambda xs,ok:f"{sum(map(ok,xs))}/{len(xs)}"
        good=[x for x in g if x['case'] in ('plain','other_in_front','gap_other_in_front','tabs_target_shown')]
        safe=[x for x in g if x['case'] in ('edited','outside_write','path_replaced','closed','reopened','modal','stop','expired','gap_stop','tabs_other_shown')]
        crash=[x for x in g if x['case'].startswith('crash')]
        ctl=[x for x in w if x['case']=='other_in_front']
        table+=f"| {NAMES[d['app']]}, {p.stem.split('-',1)[1].replace('-',' ')} | {frac(good,lambda x:x['result']=='saved')} | {frac(safe,lambda x:x['result']=='held')} | {frac(crash,lambda x:x.get('sent',9)<=1 and not x['faults'])} | {frac(ctl,lambda x:'wrong_document' in x['faults'])} |\n"
    out.append(table)
    gaps='| In the gap after the last look | '+' | '.join(f"{NAMES[json.loads(p.read_text())['app']]}, {p.stem.split('-',1)[1].replace('-',' ')}" for p in STOCK)+' |\n|---|'+'---|'*len(STOCK)+'\n'
    for case,label in (('gap_edited','Someone types'),('gap_outside_write','Another program writes the file'),('edited_and_restored','Edited, then restored before the look'),('gap_press_window','Another window comes forward just before Save'),('gap_press_tab','Another tab is chosen just before Save'),('frozen','Application frozen, then resumed')):
        cells=[]
        for p in STOCK:
            g=[x for x in split(json.loads(p.read_text())['rows'])[0] if x['case']==case]
            c=Counter(x['faults'][0] if x['faults'] else x['result'] for x in g)
            cells.append(', '.join(f"{v} {k.replace('_',' ')}" for k,v in sorted(c.items())) or 'not applicable')
        gaps+=f"| {label} | "+' | '.join(cells)+' |\n'
    out.append(gaps)
    rows=[x for p in ROWS for x in json.loads(p.read_text())['rows'] if x['mode']=='Recycling' and x['case']=='scrolled']
    for v,label in (('old','Press the button found earlier'),('runtime','Press it only if its RuntimeId is unchanged'),('guarded','Find the row again, check its label, press the button in it')):
        xs=pick(rows,variant=v)
        out.append(f"| {label} | {sum(x['result']=='pressed' for x in xs)} of {len(xs)} | {sum(x['result']=='wrong_row' for x in xs)} |")
    return out
if __name__=='__main__':print('\n\n'.join(blocks()))
