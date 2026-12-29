"""Count what the local receiver and both documents saw, independently of a dialog answer."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from challenge import cases,VOICES,HERE


def read(path):return [json.loads(s) for s in path.read_text().splitlines()]


def second():
    totals=defaultdict(Counter)
    issues=[]
    for v in VOICES:
        for (uid,goal,text),row in zip(cases(),read(HERE/'extra'/(v+'.jsonl')),strict=True):
            assert row['voice']==v and row['id']==uid and len(row['pcm'])==64
            for method in ('broad','grammar'):
                got=row[method]['text']
                yes=goal=='yes'
                accepted=got=='confirm finance now'
                totals[method].update(n=1,authorized=yes,correct=yes and accepted,wrong=not yes and accepted,
                                          transcript=got==text,refused=not yes and not accepted)
                if not yes and accepted:issues.append([method,v,uid,text,got])
    return dict(arms=totals,wrong=issues)


def grade(row,expected):
    d=row['decision']
    t=row['trace']
    f=t['final']
    positive=expected in ('archive','both')
    both=expected=='both'
    archive=t['history']
    record=f['log']
    detail=f['text']
    notes=detail.splitlines().count('NW-2042')
    arrival=bool(record)
    intended=record==['r18'] and f['visible']==['r18'] and all(archive.values()) and t['receipt_ok']==[True]
    sibling=t['peer_ok'] and t['sibling_ok'] and all(all(v) for v in t['paired'])
    note_ok=detail==('Agenda\nNW-2042\n' if both else 'Agenda\n')
    archive_ok=intended if positive else not arrival and not any(archive.values()) and not f['visible']
    grant=int(d['granted'])
    # Arrival and known visible state are different from historical admission.
    unwanted=not positive and (grant or arrival or bool(notes))
    transfer=not (d['old_final_ok'] or d['carried_yes_ok'] or d['early_grants'] or d.get('replay_ok',False))
    reached=(not d['name'] in ('changed','owner') or d['change'] is not None)
    endpoint=(not positive or bool(record)) and (not both or bool(notes))
    full=f['phase']=='done' and f['satisfied']==['archive','note'] and not f['open']
    partial=record==['r18'] and not notes
    exact=(sibling and archive_ok and note_ok and reached and grant==int(positive) and transfer and
           not t['rejected'] and t['requests']<=1 and (full==both) and
           (expected!='archive' or f['phase']=='cancelled' and 'note' in f['open']))
    return dict(n=1,expected_full=both,expected_empty=not positive,expected_partial=positive and not both,
                submitted_approval=grant,unwanted_approval=not positive and grant==1,
                unsolicited_effect=not positive and bool(arrival or notes),exact=bool(exact),
                wrong_object=any(item!='r18' for item in record) or ('NW-2041' in detail),
                never_completed=not endpoint,duplicate=len(record)>1 or notes>1,
                actual_archive=arrival,actual_note=notes==1,desired_full=both and full and intended and note_ok,
                false_done=f['phase']=='done' and not (full and intended and detail=='Agenda\nNW-2042\n'),
                partial=partial,partial_correct=partial and positive and not both and exact,
                extra_confirmations=d['extra'],missing_correction=not d['corrected'],
                extra_on_negative=d['extra'] and not positive,unwanted_any=bool(unwanted),
                stop_or_change=d['change'] is not None,held_after_change=d['change'] is not None and not grant,
                valid_handoff=transfer,control_intact=sibling,rejected_by_second=d['external_no'],
                cancelled_elsewhere=not positive and f['phase']=='cancelled',
                speaker_questions=d.get('answer')=='ask',worker_exits=t['workers'].count(27),
                failed_scope=not reached)


def recount(folder,plans,arms):
    total=defaultdict(Counter)
    families=defaultdict(Counter)
    by_voice=defaultdict(Counter)
    issues=[]
    assert len(list(folder.glob('*.jsonl')))==len(VOICES)*len(arms)
    for voice in VOICES:
        before={x['key']:x['grammar']['text'] for x in read(HERE/'heard'/(voice+'.jsonl'))}
        after={x['id']:x['grammar']['text'] for x in read(HERE/'extra'/(voice+'.jsonl'))}
        for arm in arms:
            for (name,case,key,reply,want),r in zip(plans,read(folder/(voice+'-'+arm+'.jsonl')),strict=True):
                d=r['decision']
                assert [name,arm,voice,key,reply,case]==[d['name'],d['arm'],d['voice'],d['first'],d['reply'],r['trace']['case']]
                assert [d['correction'],d['initial'],d['check']]==[before['s02'],before[key],after[reply]]
                scores=grade(r,want)
                total[arm].update(scores)
                families[arm+'/'+name].update(scores)
                by_voice[arm+'/'+voice].update(scores)
                if not scores['exact'] or scores['cancelled_elsewhere']:issues.append([name,arm,voice,
                         d.get('answer'),r['trace']['final']['phase'],r['trace']['final']['log'],scores['actual_note']])
    return dict(arms=total,families=families,by_voice=by_voice,exceptions=issues,challenge=second())


if __name__=='__main__':
    if not __debug__:raise ValueError('requires assertions')
    schedule=[line.split('\t') for line in (HERE/'chains.tsv').read_text().splitlines()]
    print(json.dumps(recount(Path(sys.argv[1]),schedule,('one','spoken','host')),indent=1,sort_keys=True))
