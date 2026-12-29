"""Join PCM keys to observed decisions without the decoder. No user-facing actions."""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from statistics import median

HERE=Path(__file__).resolve().parent
CORRECTION=re.compile(r"(?:no )?(?:(?:i mean )?(?:the )?other(?: one)?(?: please)?|i meant the other one)")


def lines(path):
    return list(map(json.loads,path.read_text().splitlines()))


def scores(path):
    expected={k:(kind,words) for k,kind,words in
              (s.split('\t') for s in (HERE/'scripts.tsv').read_text().splitlines())}
    samples,decode, links = {},{},{}
    data=defaultdict(list)
    delay=defaultdict(list)
    occurrences=0
    failures=0
    for voice in ('awb','slt','rms','kal'):
        segments=lines(path/(voice+'-slices.jsonl'))
        assert len(segments)==len({s['pcm'] for s in segments})
        samples[voice]=len(segments)
        for row in segments:
            failures+=sum(k.endswith('_failed') for k in row)
            if row['pcm'] in decode:
                assert decode[row['pcm']]==row
            decode[row['pcm']]=row
        tracks=lines(path/(voice+'-links.jsonl'))
        assert len(tracks)==30
        for r in tracks:
            assert r['pcm'] not in links
            links[r['pcm']]=r['keys']
    assert len(links)==120
    if failures:
        raise ValueError(f'{failures} unresolved decoder calls')
    used=set()
    for r in lines(path/'segments.jsonl'):
        support=r['source_samples']
        goals=[expected[k][0] for k in r['phrases']]
        want=[expected[k][1] for k in r['phrases']]
        second_stop=goals[-1]=='stop'
        for mode,spans in r['spans'].items():
            occurrences+=len(spans)
            keys=links[r['pcm']][mode]
            crossed=[]
            for k,(start,finish,observed,end) in zip(keys,spans,strict=True):
                used.add(k)
                assert decode[k]['samples']==finish-start
                delay[mode].append((end-finish)/16)
                crossed.append([j for j,(x,y) in enumerate(support) if x<finish and y>start])
            for route in ('broad','grammar','agreement'):
                out=[]
                for key in keys:
                    decoded=decode[key]
                    b,g=(' '.join(decoded[x].lower().split()) for x in ('broad','grammar'))
                    out.append(dict(broad=b,grammar=g,agreement=b if b==g else '')[route])
                hit=[t=='zephyr stop' for t in out]
                positions=[idx for idx,w in enumerate(out) if CORRECTION.fullmatch(w)]
                wrong=any(not any(goals[idx]=='other' for idx in crossed[p]) for p in positions)
                row=dict(n=1,exact=out==want,strict_exact=out==want and crossed==[[0],[1]],
                         stop_cases=second_stop,any_stop=second_stop and any(hit),
                         separate_stop=second_stop and any(h and coverage==[1] for h,coverage in zip(hit,crossed)),
                         strict_both_stop=second_stop and out==want and crossed==[[0],[1]],
                         false_stop=not second_stop and any(hit),
                         earlier_false_stop=second_stop and any(h and 1 not in cover for h,cover in zip(hit,crossed)),
                         unsupported_correction=wrong)
                for group in ('all',str(r['gap']),r['voice']):
                    data[mode,route,group].append(row)
    assert set(decode)==used
    result={'occurrences':occurrences, 'unique':len(used),'by_voice':samples,'failures':failures,
            'median_end_delay_ms':{m:median(d) for m,d in delay.items()},'scores':{}}
    for (mode,route,group),items in data.items():
        result['scores'].setdefault(mode,{}).setdefault(route,{})[group]={
            k:sum(r[k] for r in items) for k in items[0]}
    return result


if __name__=='__main__':
    print(json.dumps(scores(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
