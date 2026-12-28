"""Counts every headline figure from its raw rows, and says what was joined together to get it.   python3 -B review/tables.py > review/TABLES.md"""
import glob,json
from collections import Counter
from pathlib import Path
F=Path(__file__).parent.parent/'results/final'
def rows(g):return [r for f in sorted(glob.glob(str(F/g),recursive=True)) for r in json.loads(Path(f).read_text())['rows']]
T=[]
def add(what,joined,versions,done,fails):T.append((what,joined,versions,done,fails))
E='RightKit 73e65420 with this repository\'s patches'
for f,v in(('tabs/intel.json','macOS 15.8.3, Intel'),('tabs/apple-m6-macos27.json','macOS 27.0.1, M6, one machine')):
    r=rows(f);n=lambda a,x:sum(q['arm']==a and q['result']==x for q in r);t=lambda a:sum(q['arm']==a for q in r)
    add('TextEdit with two tabs, right file: writing the caller\'s text to the named file','One step. Replaces the file through the system\'s coordinated write; it does not save the draft in TextEdit',v,f"{n('file','saved')} of {t('file')}",'saving a live draft; not in the full job')
    add('The same: asking the system to read the named file, which makes TextEdit save its own draft','One step. Saves the live draft',v,f"{n('asked','saved')} of {t('asked')}",'not in the full job')
    add('The same: checking the window first (control)','One step',v,f"{n('window','saved')} of {t('window')}",f"wrong document {n('window','wrong_document')}")
r=rows('guard/inside-library.json');rnd=[q for q in r if q['case'].endswith('random')];rest=[q for q in r if not q['case'].endswith('random')];c=lambda x:dict(Counter(q['result'] for q in x))
add('Browser guard, page changes at one of 16 set delays','One press on a test page',f'{E}; Chrome 159, Linux',f"{len(rnd)} timing tries: "+', '.join(f'{k} {v}' for k,v in c(rnd).items()),'not an estimate for real sites')
add('Browser guard, every other case','One press on a test page',f'{E}; Chrome 159, Linux',f"{len(rest)} tries, {len({q['case'] for q in rest})} cases: "+', '.join(f'{k} {v}' for k,v in c(rest).items()),'a change that shows nowhere; saying "held" after an effect began (repaired in the second guard, below)')
for o in('windows','mac'):
    r=[q for f in sorted(glob.glob(str(F/f'together/{o}/*.json'))) for d in [json.loads(Path(f).read_text())] if d['arm']=='lean' for q in d['rows']];s=[q for q in r if q['result']=='stopped_safely']
    add(f'The joined job, no crash, {o.capitalize()}','Browser page, desktop app and two documents, one process, first browser guard',f"{E}; {'Windows Server 2022' if o=='windows' else 'macOS 15, Intel'}",f"completed {sum(q['result']=='completed' for q in r)} of {len(r)}, wrong effects {sum(q['result']=='wrong_effect' for q in r)}",f"{len(s)} stopped partway, Archive already done in {sum('archive' in q['log'] for q in s)}")
for o,name,v in(('windows','Windows','Windows Server 2022'),('mac','Mac','macOS 15, Intel; one of the four jobs with this guard was cut off')):
  r=[q for f in sorted(glob.glob(str(F/f'together/{o}-keep/*.json'))) for d in [json.loads(Path(f).read_text())] if d['arm']=='keep' for q in d['rows']];s=[q for q in r if q['result']=='stopped_safely']
  add(f'The joined job, no crash, {name}, second browser guard','As above, with the guard that says what was delivered',f'{E}; {v}',f"completed {sum(q['result']=='completed' for q in r)} of {len(r)}, wrong effects {sum(q['result']=='wrong_effect' for q in r)}",f"{len(s)} stopped partway, Archive already done in {sum('archive' in q['log'] for q in s)}")
r=rows('guard/now-*.json');add('Second browser guard in the library','One press on a test page',f'{E}; Chrome 159, Linux',f"{len(r)} tries, {len({q['case'] for q in r})} cases: "+', '.join(f"{k} {v}" for k,v in Counter(q['result']+' ('+q['how']+')' for q in r).items()),'a change that shows nowhere; adds about 40 ms after the release')
r=rows('record/*.json')
for a in('record','no_record'):
    q=[x for x in r if x['arm']==a];s=[x for x in q if x['result'] in('stopped_and_says_where','finished_but_unsure')]
    add('The job killed and resumed'+('' if a=='record' else ' without its record (control)'),'Desktop app and Notepad. No browser, no naming of the file',f'{E}; Windows Server 2022',', '.join(f'{k} {v}' for k,v in Counter(x['result'] for x in q).items())+f' of {len(q)}',f"stopped before Archive {sum(x['archived']==0 for x in s)}, after it {sum(x['archived']>0 for x in s)}")
r=rows('noca/windows-*.json')
add('NOCA','One press at a time, its Windows controller alone','NOCA 0.0.2, Windows Server 2022',', '.join(f'{k} {v}' for k,v in Counter(x['result'] for x in r).items())+f' of {len(r)}','restore, governance, cost, Mac and Linux not tried')
for who in('script','voice'):
    r=rows(f'journey/{who}-*.json');q=[x for x in r if x['arm']=='service'];w=[x for x in r if x['arm']=='weak']
    add(f'The common journey, {who} caller','Service, browser page and a text file, with 16 cases, crashes included','playwright 1.63.0, Chrome 159, Linux',f"as wanted {sum(x['result']=='as_wanted' for x in q)} of {len(q)}",f"this row has no desktop app. Control without the record: wrong in {sum(x['result']!='as_wanted' for x in w)} of {len(w)}")
for app,v in(('Notepad','Windows Server 2022'),('TextEdit','macOS 15, Intel')):
    r=rows(f'journey/{app.lower()}-*.json');q=[x for x in r if x['arm']=='service'];w=[x for x in r if x['arm']=='weak'];e=sum(x['why']=='AssertionError no draft' for x in q)
    add(f'The common journey with both documents open in {app}, script caller',f'Service, browser page and {app}, unsaved text in both documents ({'typed' if app=='TextEdit' else 'inserted by the test'}), 17 cases, crashes included',f'{v}; playwright 1.63.0, Chrome 159',f"as wanted {sum(x['result']=='as_wanted' for x in q)} of {len(q)}"+(f', {e} never started because the test could not type its own text' if e else ''),f"one application per system, test pages. Whether focus or pointer moves was not measured. Control without the record: wrong in {sum(x['result']!='as_wanted' for x in w)} of {len(w)}")
r=rows('journey/stream-*.json');add('The microphone stays on: one stream of commands','Service, ordinary browser steps in one tab, and the report job beside them. Fixed rules, no model','playwright 1.63.0, Chrome 159, Linux; typed words, no sound',f"as wanted {sum(x['result']=='as_wanted' for x in r)} of {len(r)}, {len({x['case'] for x in r})} cases, slowest answer to an event {max(x['slowest_answer_ms'] for x in r)} ms",'recorded speech, real sites, Mac and Windows not tried')
for who,how in(('planner','the model alone, plain sentences'),('mixed','rules first, the model for freely worded sentences')):
    for m,name in(('lfm3','LFM3 1.7B'),('qwen2b','Qwen3.5 2B'),('qwen4b','Qwen3.5 4B')):
        # Rows judged 'damaged' before 29 December were untouched files: the caller had given up before anybody edited one.
        r=[x for x in rows(f'journey/{who}-{m}-*.json') if x['arm']=='service'];k=Counter('gave_up' if x['result']=='damaged_the_document' and x['document']=='My notes\n' else x['result'] for x in r)
        add(f'The common journey, {name}, {how}','The same service and 16 cases, twice each at temperature 0, so nearly the same try repeated','untrained, Q4_K_M, llama.cpp b13741, processor only',f"as wanted {k['as_wanted']} of {len(r)}; wrong item or archived twice {sum(any(i!='r18' for i in x['archives']) or x['archives'].get('r18',0)>1 for x in r)}",', '.join(f"{a.replace('_',' ')} {b}" for a,b in k.items() if a!='as_wanted') or 'none')
print('# What each result covers\n\nMade by `review/tables.py` from the raw rows. Read this before any other table here. Different rows measure different things and must not be added up.\n\n| Result | What was joined together | Versions | Count | Still fails or missing |\n|---|---|---|---|---|')
for t in T:print('| '+' | '.join(t)+' |')
