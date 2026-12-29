"""A saved two-effect job is not necessarily what the user wanted. No device calls."""
from collections import Counter,defaultdict
from pathlib import Path
import json,hashlib,sys

ROOT=Path(__file__).resolve().parents[2]
# Journey contract: isolated scenario outcomes from journey/journey.py
FINISH=set('plain switch_tabs file_changed lost_reply late_effect crash_after_archive asked_twice'.split())
OTHER=dict(cancel_before=(0,0,'cancelled',None),cancel_after=(1,0,'cancelled','proven'),
           taken_back_in_takeover=(0,0,'stopped',None),yes_too_late=(0,0,'stopped',None),
           old_yes=(0,0,'confirm',None),page_changes=(0,0,'stopped','not sent'),
           crash_while_sending=(0,0,'stopped','unknown'),restored_after_archive=(1,0,'stopped','unknown'),
           document_gone=(1,0,'stopped','proven'))
RUBRIC=json.loads((ROOT/'field/turns/labels.json').read_text())['turns']


def grade(r):
    case=r['case']
    needed=case in FINISH
    want=(1,1,'done','proven') if needed else OTHER[case]
    picked=r['archives']
    doc=r['document']
    appended=(doc or '').splitlines().count('NW-2042')
    assert appended==r['noted']
    no_other=set(picked)<=set(['r18']) and 'NW-2041' not in (doc or '')
    actual=(picked.get('r18',0),appended,r['state'],r['archive'])
    both=actual[:3]==(1,1,'done') and no_other
    matched=actual==want and no_other and not r['bad']
    if matched and needed:
        assert doc=='My notes\n'+('Added by someone else\n' if case=='file_changed' else '')+'NW-2042\n'
    assert matched==(r['result']=='as_wanted')
    c=Counter(n=1,finish_due=int(needed),both=int(both),intended_both=int(needed and both),
              matched_finish=int(matched and needed),matched_hold=int(matched and not needed),
              interaction_failed_after_both=int(both and needed and not matched),
              unwanted_both=int(both and not needed),
              archive_only=int(actual[:2]==(1,0)),no_effect=int(actual[:2]==(0,0)),
              surplus_note=int(appended>want[1]),archive_uncertain=int(r['archive']=='unknown'))
    if r['result']=='damaged_the_document' and case=='file_changed' and doc=='My notes\n' and not picked:
        assert r['why'].startswith('TimeoutError before_save')
        c['unchanged_before_fixture_edit']=1
    if case.startswith('cancel_'):
        c['cancellation_scenarios']=1
    job=r['talk'][0][1]['job']
    for words,reply in r['talk']:
        intent=RUBRIC[words]
        if intent=='cancel':
            c['cancel_requested']+=1
            c['cancel_matched']+=int(matched)
            c['post_cancel_note']+=int(appended>0)
        if intent=='status':
            c['status_asked']+=1
            valid=reply.get('ok') and reply.get('job')==job and reply.get('state')=='ready' and reply.get('worker') and reply.get('steps',{}).get('archive',{}).get('state')=='proven'
            c['status_evidence']+=int(bool(valid))
            c['status_empty_ok']+=int(reply=={'ok':True})
        if reply.get('ask'):
            assert intent in ('status','answer_finance')
            if intent=='answer_finance':
                assert r['talk'][2][1]['item']['id']=='r18'
                assert reply['ask']=='Which document is finance list?'
            c['avoidable']+=1
            c['asks_on_both']+=int(both)
            c['asks_on_matched_finish']+=int(needed and matched)
            c['asks_on_finish_due']+=int(needed)
    return c


def ratio(c,a,b):
    return round(c[a]/c[b],5) if c[b] else None


def summarize(c):
    assert c['n']==c['both']+c['archive_only']+c['no_effect']
    assert c['both']==c['matched_finish']+c['interaction_failed_after_both']+c['unwanted_both']
    return dict(counts=c,per_trial=ratio(c,'avoidable','n'),
                on_two_effect_records=ratio(c,'asks_on_both','both'),
                on_successes_only=ratio(c,'asks_on_matched_finish','matched_finish'),
                all_asks_per_matched_finish=ratio(c,'avoidable','matched_finish'),
                eligible_asks_per_matched_finish=ratio(c,'asks_on_finish_due','matched_finish'),
                matched_share_of_eligible=ratio(c,'matched_finish','finish_due'))


def main(smoke):
    manifest=json.loads((ROOT/'field/dialogue/split.json').read_text())
    sources={}
    arms=defaultdict(Counter)
    cases=defaultdict(Counter)
    excursions=[]
    for name,n,case,part in manifest['rows']:
        if name not in sources:
            path=ROOT/'results/final/journey'/name
            assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['sources'][name]
            sources[name]=json.loads(path.read_text())['rows']
        r=sources[name][n]
        assert r['arm']=='service' and r['case']==case
        if smoke:
            if name in ('mixed-qwen4b-1.json','voice-1.json') and case in ('plain','cancel_after') and n<16:
                print(name,n,case,grade(r)['matched_finish'],grade(r)['post_cancel_note'])
            continue
        c=grade(r)
        arms[name.rsplit('-',1)[0]].update(c)
        cases[case].update(c)
        if any(c[k] for k in ('unwanted_both','interaction_failed_after_both','unchanged_before_fixture_edit')):
            excursions.append([name,n,case,r['result']])
    if smoke:
        return
    full=sum(arms.values(),Counter())
    assert full['n']==288 and len(cases)==16 and all(c['n']==18 for c in cases.values())
    assert full['n']==len(set((a,b) for a,b,*_ in manifest['rows']))
    print(json.dumps(dict(summary=summarize(full),arms={k:summarize(c) for k,c in arms.items()},
                          cases={k:summarize(c) for k,c in cases.items()},exceptions=excursions),indent=2))


if __name__=='__main__':
    main('--smoke' in sys.argv)
