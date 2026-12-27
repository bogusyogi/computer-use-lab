"""Every number chapter 21 takes from the Edition 14 recordings, computed from their rows.

python3 -B tools/numbers14.py    prints the blocks. tests/test_evidence14.py requires each one to be in the chapter.
"""
import json,statistics
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REC=ROOT/'lab/durable/recorded14/final'
def load(n):return json.loads((REC/(n+'.json')).read_text())
def arms(rows,good):
    g=[r for r in rows if r['variant']=='guarded']
    w=[r for r in rows if r['variant'] not in ('guarded','ambient')]
    return g,w,sum(r['result'] in good for r in g),len(g)
def blocks():
    out=[]
    m=load('matrix-browser-g')['rows']+load('matrix-gtk-g')['rows']
    g=Counter(r['result'] for r in m if r['variant']=='guarded')
    out.append(f"| Kill matrix, Chromium and GTK | {sum(g.values())} | {g['verified']} written once, {g['stopped_unsent']} stopped unsent, {g['held_effect_absent']+g['held_effect_present']} held |")
    landed=sum(r.get('landed_after_stop',0)>0 for r in m if r['variant']=='guarded')
    out.append(f"In {landed} guarded matrix trials a write admitted before the stop took effect after it.")
    for name,label,good in (('scenarios-g','Guard scenarios',('held',)),):
        rows=load(name)['rows']
        gg,w,ok,n=arms(rows,good)
        out.append(f"| {label} | {n} | {ok} held; {sum(r['result']=='failed' for r in w)} of {len(w)} control runs failed |")
    for name,label in (('live14-browser-g','New rules, Chromium'),('live14-gtk-g','New rules, GTK')):
        gg,w,ok,n=arms(load(name)['rows'],('held',))
        out.append(f"| {label} | {n} | {ok} held; {sum(r['result']=='failed' for r in w)} of {len(w)} control runs failed |")
    for name,label in (('neovim-g','Bound save, Neovim'),('geany-g','Bound save, Geany')):
        rows=load(name)['rows']
        c=Counter(r['result'] for r in rows if r['variant']=='guarded')
        out.append(f"| {label} | {sum(c.values())} | {c['saved']} saved, {c['held']} held, {c['held_reserved']} held reserved; no wrong document, extra file or late write |")
        assert not any(r['faults'] for r in rows if r['variant']=='guarded')
    s=load('storage-g')['rows']
    c=Counter(r['result'] for r in s if r['variant']=='guarded')
    out.append(f"| Storage failure | {sum(c.values())} | {c['safe']} safe, {c['nothing_lost']} cut that lost nothing, {c['limit_unacknowledged_stop_lost']} unstored stop lost, {c['duplicate']} written twice on a lying disk, {c['error']} harness error |")
    camp=[json.loads(l) for l in (REC/'campaign/traces.jsonl').read_text().splitlines()]
    out.append(f"| Frozen fault schedule, cohort 14 | {len(camp)} | {sum(r['result']=='verified' for r in camp)} verified, {sum(r['fault']=='worker_crash' for r in camp)} process kills |")
    lc=load('late-checks-g')['rows']
    n=sum(r['variant']=='guarded' for r in lc)
    out.append(f"| Busy page and covering button after the last wait | {n} | {sum(r['variant']=='guarded' and r['result']=='held' for r in lc)} gave no input; {sum(r['variant']!='guarded' and r['result']=='failed' for r in lc)} of {len(lc)-n} control runs gave one |")
    cw=load('clickwait-g')['rows']
    c=Counter(r['result'] for r in cw)
    out.append(f"| Stop while the button is not ready | {len(cw)} | {c['held']} held, {c['failed']} failed, {c['error']} errors |")
    out.append(f"With {c['failed']} failures in {c['held']+c['failed']} runs, the 95% upper limit on the failure rate is about {300/max(1,c['held']+c['failed']):.2f}%." if not c['failed'] else f"{c['failed']} of {len(cw)} runs failed.")
    table='| Receiver | Check to return, median | 95th percentile | Longest | When the target is busy |\n|---|---:|---:|---:|---|\n'
    for part,keys in (('browser',('click','keyed')),('gtk',('gtk',)),('neovim',('neovim',)),('geany',('geany',))):
        rows=load(f'window-{part}-g')['rows']
        for k in keys:
            v=rows[k]['normal']
            busy=rows[k]['busy']
            text='not measured' if not busy else f"still acted {max(b['ms'] for b in busy)/1000:.1f} s later, {sum(b['took_effect_after_the_stop'] for b in busy)}/{len(busy)}"
            names=dict(click='Chromium button, real clicks',keyed='Chromium page with operation IDs',gtk='GTK button over AT-SPI',neovim='Neovim',geany='Geany')
            table+=f"| {names[k]} | {v['median_ms']:.1f} ms | {v['p95_ms']:.1f} ms | {v['max_ms']:.1f} ms | {text} |\n"
    out.append(table)
    before={(r['finished'],r['held']):r for r in json.loads((ROOT/'lab/durable/recorded14/perf-before.json').read_text())['rows']}
    after={(r['finished'],r['held']):r for r in load('perf-g')['rows']}
    perf='| Finished operations | Admission to receipt, before | After | Status, before | After | Restart, after |\n|---:|---:|---:|---:|---:|---:|\n'
    for n in (0,1000,10000,50000):
        b,a=before[n,0],after[n,0]
        assert abs(statistics.median(a['act_to_receipt']['samples_ms'])-a['act_to_receipt']['median_ms'])<.01
        perf+=f"| {n:,} | {b['act_to_receipt']['median_ms']} ms | {a['act_to_receipt']['median_ms']} ms | {b['status']['median_ms']} ms | {a['status']['median_ms']} ms | {a['boot']['median_ms']} ms |\n"
    out.append(perf)
    return out
if __name__=='__main__':print('\n\n'.join(blocks()))
