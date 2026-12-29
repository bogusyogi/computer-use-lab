"""Read the event ledger and receipt columns independently of the delivery harness."""
from collections import Counter
import json
from itertools import product
from pathlib import Path
import sys


def grade(rows):
    arms=['single','conditional']
    expected={'race':set(product(arms,['cold','archive','note'],range(6))),
              'quota':set(product(arms,['archive','note'],['admission','release','receipt','confirmation'],[False,True])),
              'budget':{('archive',),('note',)},
              'stop':set(product(['archive','note'],[False,True],['admitted','released','committed','none']))}
    issues=[]
    scores=Counter()
    release=Counter()
    for number,row in enumerate(rows,1):
        arm=row.get('arm','conditional')
        typ=row['test']
        stage=row.get('stage','')
        before=[1,0] if stage=='note' else [0,0]
        want=[1,1]
        finished=True
        if typ=='race':
            trial=(arm,row['prior'],row['index'])
            if row['exits']!=[0]*4 or row['ready']!=4:
                issues.append([number,'worker or barrier failure'])
            if arm=='single' and row['prior']!='cold':
                want=[0,0] if row['prior']=='archive' else [1,0]
                finished=False
            release[arm+' '+row['prior']+' '+str(sum(r['attempts'] or 0 for r in row['records']))]+=1
        if typ=='quota':
            trial=(arm,stage,row['event'],row['large'])
            expected_code=13 if row['large'] else 0
            if row['sqlite_code']!=expected_code:
                issues.append([number,'quota',expected_code,row['sqlite_code']])
            previous=[len(r['events']) for r in row['before']['records']]
            if not row['large'] or row['event']=='confirmation':
                before[int(stage=='note')]=1
            if before!=previous:
                issues.append([number,'early effect',before,previous])
            if row['large'] and arm=='single' and row['event'] in ('release','receipt'):
                want=before
                finished=False
            scores['sqlite_full']+=row['sqlite_code']==13
            scores[arm+' quota '+('large' if row['large'] else 'small')+' verified']+=row['verified']
        if typ=='budget':
            trial=(stage,)
            if row['issued']!=[1,2,None]:
                issues.append([number,'release cap'])
            want=before
            finished=False
        if typ=='stop':
            trial=(stage,row['cooperative'],row['cut'])
            if row['cut']!='none':
                want=before
                finished=False
                if row['cut']=='committed' or (row['cut']=='released' and not row['cooperative']):
                    want[int(stage=='note')]=1
            if row['cut']=='released':
                scores['late with receiver' if row['cooperative'] else 'late host only']+=len(
                    row['records'][int(stage=='note')]['events'])
        expected[typ].remove(trial)
        got=[len(r['events']) for r in row['records']]
        if got!=want or row['verified']!=finished:
            issues.append([number,'outcome',want,got,finished,row['verified']])
        for r,op,value in zip(row['records'],['archive','note'],['marked:41','reference:41'],strict=True):
            n=len(r['events'])
            if (n>1 or any(v!=value for _,v in r['events']) or r['lines']!=[value]*n or
                    r['receipt']!=[op]*n or r['charge']!=1 or (r['attempts'] or 0)>(1 if arm=='single' else 2)):
                issues.append([number,'receiver or charge',op])
            scores['repeated_events']+=max(0,n-1)
            scores['incorrect_claims']+=r['status']=='accepted' and not n
        if row['verified'] and got!=[1,1]:
            issues.append([number,'false finish'])
        scores[typ+' cases']+=1
        scores[typ+' verified']+=row['verified']
    assert not any(expected.values())
    return dict(rows=len(rows),scores=scores,release_histogram=release,issues=issues)


if __name__=='__main__':
    print(json.dumps(grade(list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))),indent=2,sort_keys=True))
