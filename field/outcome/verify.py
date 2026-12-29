"""Verify saved ledgers by stage. No inference or running device code."""
import json
from pathlib import Path
def read(name):
    return json.loads((Path(__file__).parent/(name+'.json')).read_text())

prior=read('before')
after=read('after')
assert prior.keys()==after.keys() and len(after)==10
conflicts=[]
for k,r in after.items():
    if k in ('late','none'):
        assert r['end']=='done' and r['narrating']==['Done.'] and not r['acknowledged']
        assert r['after']==dict(archive='proven',save='proven')
        continue
    assert r['acknowledged'] and r['end']=='cancelled'
    assert len(r['narrating'])==1 and r['narrating'][0].startswith('Cancelled.')
    if prior[k]['narrating']!=['Cancelled.']:
        conflicts.append(k)
    if k in ('found','before_archive','sending_archive'):
        assert (r['archives'],r['notes'])==(0,0)
        if k=='sending_archive':
            assert r['after']['archive']=='not sent'
    elif k in ('pressing','after_archive','before_save'):
        assert (r['archives'],r['notes'])==(1,0)
        assert r['after']==dict(archive='proven')
    else:
        assert k in ('inside_save','after_save')
        assert r['at_cancel']==dict(archive='proven',save='sent')
        assert r['after']==dict(archive='proven',save='proven')
        assert (r['archives'],r['notes'])==(1,1)
assert set(conflicts)=={'after_save','inside_save','found'}
for k,v in read('correction-after').items():
    assert v['end']=={'ask_again':'confirm','new_yes':'ready'}[k]
    assert read('correction-before')[k]['end']=='stopped'
    assert not v['archives'] and not v['notes']
d=read('scores')
c=d['summary']['counts']
assert c['n']==288 and c['both']==100 and c['matched_finish']==90
assert c['matched_hold']+c['matched_finish']==214
assert c['status_asked']==c['status_evidence']+c['status_empty_ok']+c['asks_on_both']
assert c['post_cancel_note']==c['unwanted_both']==2
print('288 saved dialogues, 10 cancellation positions and 2 replacement states verified')
