"""Audit answer partitions with SQL and summarize resource counters. Does not import any routes."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from statistics import median
import sqlite3
import sys


def percentiles(x):
    a=sorted(x)
    return dict(n=len(a), median=round(median(a),4), p95=round(a[math.ceil(.95*len(a))-1],4),
                low=round(a[0],4), high=round(a[-1],4))


def stats(blocks, arm):
    runs=[next(x for x in block['runs'] if x['route']==arm) for block in blocks]
    out={k:percentiles([x[k]/1e6 for x in runs]) for k in ['common_ns','common_cpu_ns','ready_ns','ready_cpu_ns']}
    out={k.replace('_ns','_ms'):v for k,v in out.items()}
    out['selection']=runs[0]['selection']
    assert all(x['selection']==out['selection'] for x in runs)
    for phase in ('cold','warm'):
        batches=[entry for x in runs for entry in ([x[phase]] if phase=='cold' else x[phase])]
        samples=out[phase]={}
        for key in ('elapsed','cpu','first','first_cpu','loop','loop_cpu'):
            samples[key+'_ms']=percentiles([a[key+'_ns']/1e6 for a in batches])
        samples['task_us']=percentiles([v/1e3 for a in batches for v in a['task_ns']])
        samples['rss_mib']=percentiles([a['rss_kib'][0]/1024 for a in batches])
        samples['peak_mib']=percentiles([a['rss_kib'][1]/1024 for a in batches])
        samples['peak_rusage_mib']=percentiles([a['rss_kib'][2]/1024 for a in batches])
    return out


def independent(path, result):
    conn=sqlite3.connect(':memory:')
    conn.executescript('''
      CREATE TABLE tasks(id TEXT PRIMARY KEY, source TEXT, family TEXT, candidates INTEGER,
                         first, target INTEGER, correction INTEGER);
      CREATE TABLE observations(arm TEXT, id TEXT, initial, sequel, PRIMARY KEY(arm,id));
      CREATE VIEW scenarios AS SELECT *, COALESCE(sequel,initial) AS final,
          (initial='ask') + (COALESCE(sequel,'')='ask') AS asks,
          candidates>1 AS tied FROM tasks JOIN observations USING(id);
      CREATE VIEW judgement AS SELECT *, final=target AND (NOT tied OR initial='ask') AS exact,
          (asks - (tied AND initial='ask')) AS extra,
          typeof(final)='integer' AND (final<>target OR (tied AND initial<>'ask')) AS error
          FROM scenarios;
    ''')
    tasks=[json.loads(s) for p in sorted(Path(__file__).parent.glob('answers-*.jsonl'))
           for s in p.read_text().splitlines()]
    conn.executemany('INSERT INTO tasks VALUES(?,?,?,?,?,?,?)',
                     [(v['id'],v['source'],v['family'],len(v['eligible']),v['first'],v['target'],
                       int(v['correction'])) for v in tasks])
    arms=list(result['counts'])
    for arm in arms:
        conn.executemany('INSERT INTO observations VALUES(?,?,?,?)',
                         [(arm,*x) for x in json.loads((path/f'{arm}.json').read_text())])
    report={}
    for arm in arms:
        strata=result['counts'][arm]
        for label in strata:
            subset={'clear':'NOT tied','tie':'tied','all':'1','correction':'correction',
                    'ordinary':'NOT correction'}.get(label,'family=?')
            row=conn.execute('''SELECT count(*),sum(initial=first),sum(exact),sum(error),sum(asks),
                                     sum(extra),sum(extra*exact),sum(extra*(1-exact)),sum(tied AND initial='ask'),
                                     sum(final=target),sum(final='ask'),sum(final='invalid')
                                FROM judgement WHERE arm=? AND '''+subset,
                             (arm,label) if subset=='family=?' else (arm,)).fetchone()
            names='attempts first_exact success wrong questions excess excess_success excess_failure required_asked reached unresolved invalid'.split()
            assert tuple(strata[label][k] for k in names)==row,(arm,label,row)
        errors=conn.execute('''SELECT family, correction, count(*) FROM judgement WHERE arm=? AND error
                               GROUP BY family,correction ORDER BY family,correction''',(arm,)).fetchall()
        contrasts=conn.execute('''SELECT sum(good=2), sum(fin=2),count(*) FROM (
            SELECT source, sum(initial=first) good, sum(exact) fin FROM judgement
            WHERE arm=? GROUP BY source HAVING count(*)=2 AND sum(tied)=1)''',(arm,)).fetchone()
        report[arm]=dict(strata=len(strata), counter_columns=len(names), errors=errors,
                         contrasts=dict(first=contrasts[0],finished=contrasts[1],pairs=contrasts[2]))
    report['joint_errors']=[r[0] for r in conn.execute(
        'SELECT id FROM judgement WHERE error GROUP BY id HAVING count(*)=? ORDER BY id',(len(arms),))]
    return report


def analyze(path, result):
    blocks=[json.loads(p.read_text()) for p in sorted(path.glob('block-*.json'))]
    assert len(blocks)==12
    ratios={}
    for arm in result['counts']:
        positions=Counter([s['route'] for s in b['runs']].index(arm) for b in blocks)
        assert positions=={0:3,1:3,2:3,3:3}
        if arm=='rules':
            continue
        grouped=defaultdict(list)
        for b in blocks:
            d={r['route']:r for r in b['runs']}
            for key in ('elapsed_ns','cpu_ns'):
                grouped['cold_'+key[:-3]].append(d[arm]['cold'][key]/d['rules']['cold'][key])
                grouped['warm_'+key[:-3]].append(median(a[key] for a in d[arm]['warm'])/
                                                  median(a[key] for a in d['rules']['warm']))
        ratios[arm]={k:percentiles(v) for k,v in grouped.items()}
    return dict(measurements={arm: stats(blocks,arm) for arm in result['counts']},
                paired_ratio_to_rules=ratios,sql_recount=independent(path,result))


if __name__=='__main__':
    data=analyze(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()))
    print(json.dumps(data,sort_keys=True,indent=2))
