"""Competing active surfaces. Bind an utterance to its owner before interpreting a target."""
from collections import Counter
from dataclasses import dataclass
import json
import re
import sys
from sources import BASE, ROOT, load, offline, point, tally
from fixture import run, Voice, GuardedPlanner
from contextual import Contextual
from evaluate import readout, prepare

ARMS={'Voice':Voice,'GuardedPlanner':GuardedPlanner,'prior_router':None,'Contextual':Contextual}


@dataclass(frozen=True)
class Anchor:
    domain:str
    surface:str
    revision:int
    question:int


def resolve(words,start,end,active):
    # A trusted event origin is stronger than foreground focus. Never infer identity
    # from a candidate label or use the answer key to infer a domain.
    if not start or start!=end or start not in active:
        return 'ask_scope'
    if start.domain in ('report','screen'):
        return start.domain
    return 'ask_scope'


def from_words(words):
    # A weaker lexical comparison when there is no reliable event origin.
    w=words.casefold()
    screen=bool(re.search(r'\b(tab|button|image|picture|photo|video|link|result|file|email|message|click|press|tap|thumbnail)s?\b',w))
    report=bool(re.search(r'\b(job|report|finance|sales|archive|approval|narration|task)\b',w))
    if screen==report:
        return 'ask_scope'
    return 'screen' if screen else 'report'


def collision(rows):
    stats={}
    for name,cls in ARMS.items():
        out=Counter()
        changes=[]
        categories={}
        for r in rows:
            desk,reply=run(cls,'sales',r['said'])
            result=readout(desk,reply)
            ops=[op for op,args in desk.trace]
            category=('report_change' if any(op!='status' for op in ops) else
                      'model' if result=='unavailable' else
                      'question' if result=='ask' else 'ignored' if result=='ignore' else 'report_answer')
            out[category]+=1
            out['looked_at_report']+=int('status' in ops)
            out['refused']+=int(bool(desk.holds))
            if category=='report_change':
                changes.append([r['id'],result])
            g=categories.setdefault(r.get('category','pointing'),Counter())
            g[category]+=1
        assert len(rows)==sum(out[k] for k in ('report_change','model','question','ignored','report_answer'))
        stats[name]=dict(n=len(rows),counts=out,by_category=categories,proposals=changes)
    return stats


def hints(rows,domain):
    out=Counter()
    errors=[]
    for r in rows:
        guessed=from_words(r['said'])
        out[guessed]+=1
        if guessed not in ('ask_scope',domain):
            errors.append(r['id'])
    return dict(n=len(rows),counts=out,wrong_domain=errors)


def matrix(rows,domain):
    owner=Anchor(domain,'X',1,3)
    rival=Anchor('report' if domain=='screen' else 'screen','Y',1,3)
    result={}
    # These states are injected, not sensed. Focus is incidental after a captured utterance.
    conditions={
        'current':(owner,owner,(owner,rival),owner),
        'focus_elsewhere':(owner,owner,(owner,rival),rival),
        'unassigned':(None,None,(owner,rival),rival),
        'origin_changed':(owner,rival,(owner,rival),rival),
        'reopened':(owner,Anchor(domain,'X',2,3),(owner,rival),owner),
        'new_question':(owner,Anchor(domain,'X',1,4),(owner,rival),owner),
        'closed':(owner,owner,(rival,),rival),
        'mislabelled_origin':(rival,rival,(owner,rival),owner)}
    for case,(start,end,active,front) in conditions.items():
        expected=domain if case in ('current','focus_elsewhere','mislabelled_origin') else 'ask_scope'
        arm={}
        for strategy in ('focus','owner'):
            picks=[resolve(r['said'],start,end,active) if strategy=='owner' else front.domain for r in rows]
            arm[strategy]=dict(expected=expected,correct=sum(p==expected for p in picks),
                               held=picks.count('ask_scope'),wrong=sum(p not in (expected,'ask_scope') for p in picks))
        result[case]=arm
    return result


def requests():
    rows=[]
    for line in (ROOT/'requests'/'heldout.tsv').read_text().splitlines():
        uid,_,said,y=line.split('\t')
        typ=json.loads(y)[0][0]
        rows.append(dict(id=uid,said=said,category=typ if typ in ('nothing','agent') else 'task'))
    assert len(rows)==160
    return rows


def report_rows():
    return [dict(id='B'+str(i),said=r[3]) for i,r in enumerate(prepare('B'),1)]


if __name__=='__main__':
    sys.addaudithook(offline)
    if sys.argv[1]=='smoke':
        samples=load('point')[0][:4]
        print(collision(samples))
        print(matrix(samples,'screen')['origin_changed'])
    else:
        sets=['point3'] if sys.argv[1]=='reserved' else ['point','point2']
        out={}
        for name in sets:
            xs=load(name)[0]
            out[name]=dict(last_job=collision(xs),lexical=hints(xs,'screen'),matrix=matrix(xs,'screen'))
        if 'point3' not in sets:
            out['desktop']=dict(last_job=collision(requests()))
            out['report']=dict(lexical=hints(report_rows(),'report'),matrix=matrix(report_rows(),'report'))
        print(json.dumps(out,separators=(',',':')))
