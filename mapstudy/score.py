"""Scores a folder of result files against PLAN.md.   python3 -I score.py FOLDER (JSON files one folder down)"""
import json,glob,sys
from collections import Counter,defaultdict
from statistics import median
B={};X={}
for f in glob.glob(sys.argv[1]+'/**/*.json',recursive=True):
    d=json.load(open(f))
    if d.get('mode'):X[d['mode']]=d;continue
    B[d['app']+' '+d['task'],d['condition']]=d
A=('live','map','recipe','both','trust')
def ms(d,a):v=[r['ms'] for r in d['rows'] if r['arm']==a and r['result']=='finished'];return median(v) if v else None
def n(d,a,k='finished'):return sum(r['arm']==a and r['result']==k for r in d['rows'])
print('boxes',len(B),'extras',list(X))
for c in('open','restart','stale','shifted'):
    ds={b:d for (b,k),d in B.items() if k==c}
    if not ds:continue
    print('==',c,len(ds),'boxes')
    for a in A:
        q=[ms(d,a)/ms(d,'live') for d in ds.values() if ms(d,a) and ms(d,'live')];t=Counter(r['result'] for d in ds.values() for r in d['rows'] if r['arm']==a)
        print(f'  {a:7}',dict(t),'median ratio',round(median(q),3) if q else None,'front moved',sum(bool(r.get('front_moves')) for d in ds.values() for r in d['rows'] if r['arm']==a),'pointer',sum(bool(r.get('pointer_moved')) for d in ds.values() for r in d['rows'] if r['arm']==a))
    q=lambda a,b:round(median([ms(d,a)/ms(d,b) for d in ds.values() if ms(d,a) and ms(d,b)]),3)
    print('   map adds (both/recipe)',q('both','recipe'),'recipe adds (both/map)',q('both','map'))
print('restart per box: live map recipe both | finished | build s, repay uses')
for (b,c),d in sorted(B.items()):
    if c!='restart':continue
    l,m=ms(d,'live'),ms(d,'map');s=d['setup'];g=l-m if l and m else 0
    print(f'  {b:18}',[round(ms(d,a)) if ms(d,a) else None for a in A[:4]],round(m/l,2) if m else None,[n(d,a) for a in A[:4]],round(s.get('map_build_ms',0)/1000,1),round(s.get('map_build_ms',0)/g,1) if g>0 else 'never',s.get('map_bytes'),s.get('map_error',''))
print('lost against live',[(b,c,a,n(d,'live'),n(d,a)) for (b,c),d in B.items() for a in('map','recipe','both') if n(d,a)<n(d,'live')])
print('wrong by name-checking arms',[(b,c,r['arm'],r['state'][:80]) for (b,c),d in B.items() for r in d['rows'] if r['arm']!='trust' and r['result']=='wrong'][:5],'errors',Counter((b,c,r.get('detail','')[:80]) for (b,c),d in B.items() for r in d['rows'] if r['result']=='error').most_common(4))
if 'closed' in X:
    for a in('live','map'):q=[r for r in X['closed']['rows'] if r['arm']==a];print('closed',a,dict(Counter(r['naming'] for r in q)),'median ms',round(median(r['name_ms'] for r in q)),'control found',sum(bool(r.get('control_found')) for r in q),'of',sum('control_found' in r for r in q))
if 'exposure' in X:
    for e in(False,True):q=[r for r in X['exposure']['rows'] if r.get('switch')==e and 'found' in r];print('electron switch',e,sum(r['found'] for r in q),'of',len(q),'median ms',round(median(r['find_ms'] for r in q)),'controls',Counter(r['named_controls_in_windows'] for r in q).most_common(2))
if 'idle' in X:print('idle',[(r['what'],r['cpu_ms_in_20s'],round(r['footprint_bytes']/1e6,1)) for r in X['idle']['rows']])
print('OPEN per box');K=[]
for (b,c),d in sorted(B.items()):
    if c!='open' or not ms(d,'live') or not ms(d,'map'):continue
    l,m,e=ms(d,'live'),ms(d,'map'),ms(d,'recipe');s=d['setup'];g=l-m;K.append((b,m/l,s['map_build_ms']/g if g>0 else None))
    print(f'  {b:18}',[round(ms(d,a)) for a in A[:4]],round(m/l,2),'repay',round(K[-1][2],1) if K[-1][2] else 'never','| pointer moved',{a:sum(bool(r.get('pointer_moved')) for r in d['rows'] if r['arm']==a) for a in A[:4]},Counter(tuple(r['how']) for r in d['rows'] if r['arm']=='live').most_common(1),Counter(tuple(r['how']) for r in d['rows'] if r['arm']=='map').most_common(1))
H={b for (b,c),d in B.items() if any('explored' in r.get('how',[]) for r in d['rows'] if r['arm']=='live')} # live lookup had to open something
for c in('open','restart'):
    for t,f in(('hidden',lambda b:b in H),('showing',lambda b:b not in H)):
        G=[d for (b,k),d in B.items() if k==c and f(b) and all(ms(d,a) for a in('live','map','recipe'))];q=[ms(d,'map')/ms(d,'live') for d in G];r=[ms(d,'recipe')/ms(d,'live') for d in G];print(c,t,len(q),'map',round(median(q),2) if q else None,'recipe',round(median(r),2) if r else None)
