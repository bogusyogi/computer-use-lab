"""Edition 13's recordings, kept unchanged. Verdicts are recomputed from their rows. They were made by Edition 13's code, not this one."""
import json,sys,unittest
from collections import Counter
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'lab/durable'
REC=LAB/'recorded'
sys.path.insert(0,str(LAB))
import audit,oracle,shards
HELD=Draft202012Validator(json.loads((ROOT/'examples/HeldEffect.schema.json').read_text()))
def data(name):return json.loads((REC/(name+'.json')).read_text())
# The faults each control may show. A control that shows anything else has lost more than its one guard.
ALLOWED=dict(guarded=set(),request_only={'duplicate'},quiet_release={'duplicate','unrecorded_effect'},forget_stop={'sent_after_stop'},amnesia={'duplicate','unrecorded_effect','sent_after_stop'})
class RestartEvidence(unittest.TestCase):
    def check(self,name,trials,receivers):
        d=data(name)
        rows=d['rows']
        self.assertEqual([r['id'] for r in rows],list(range(1,trials+1)))
        cells=Counter((r['variant'],r['receiver'],r['place'],r['delayed'],(r['stop'] or {}).get('when')) for r in rows if r['result']!='error')
        self.assertEqual(sum(cells.values()),trials)
        self.assertEqual((len(cells),set(cells.values())),(5*len(receivers)*24,{3}))
        shown={k:set() for k in ALLOWED}
        for r in rows:
            # The judge has since learned to compare operation names. It may add a reason to a failed trial, never fail a clean one.
            now=oracle.judge(r['target'],r['final'],r['rows'],r['stop_mark'])
            self.assertEqual((now['result'],now['faults'][:len(r['faults'])],bool(now['faults'])),(r['result'],r['faults'],bool(r['faults'])),r['id'])
            self.assertEqual(r['at_kill']['object'],r['target'])
            self.assertEqual(r['stop_mark'] is None,r['stop'] is None)
            shown[r['variant']]|=set(r['faults'])
            if r['variant']=='guarded':
                # Held and omitted are different answers. The guarded device never drops an effect silently.
                self.assertIn(r['result'],('verified','stopped_unsent','held_effect_absent','held_effect_present'))
                if r['result']=='held_effect_present':   # Only a write that was admitted before a stop and named as in flight.
                    self.assertEqual(r['stop']['in_flight'],[r['rows'][0][0]],r['id'])
                self.assertEqual(r['result']=='held_effect_absent',r['receiver']!='keyed' and r['place']=='reserved',r['id'])
                self.assertEqual(r['generation'],[1,2])
        self.assertEqual({k:v for k,v in shown.items() if k!='amnesia'},{k:v for k,v in ALLOWED.items() if k!='amnesia'})
        self.assertLessEqual({'duplicate','sent_after_stop'},shown['amnesia'])
        self.assertLessEqual(shown['amnesia'],ALLOWED['amnesia'])
    def test_browser_matrix(self):self.check('restart-browser',720,('keyed','click'))
    def test_gtk_matrix(self):self.check('restart-gtk',360,('gtk',))
    def test_original_device_fails(self):
        d=data('original')
        for n,h in d['files'].items():self.assertEqual(shards.sha(ROOT/'lab/device'/n),h)
        by=lambda **k:[r for r in d['rows'] if all(r[a]==b for a,b in k.items())]
        self.assertEqual([r['faults'] for r in by(store='same')],[['device_unavailable']]*4)
        self.assertTrue(all('session_forgotten' in r['faults'] for r in by(store='fresh')))
        self.assertEqual({r['commits'] for r in by(store='fresh',receiver='queued',place='delivered')},{2})
        self.assertTrue(all('stop_forgotten' in r['faults'] for r in by(stop=True)))
class ScenarioEvidence(unittest.TestCase):
    def test_guarded_holds_and_each_control_fails(self):
        d=data('scenarios')
        seen=Counter()
        for r in d['rows']:
            seen[r['scenario'],r['variant'],r['result']]+=1
            self.assertEqual(r['result']=='held',all(r['checks'].values()) and not r['faults'],r['id'])
            self.assertEqual(r['result'],'held' if r['variant']=='guarded' else 'failed',r)
            for n in r.get('attention',[]):HELD.validate(n)
        guarded={s for s,v,_ in seen if v=='guarded'}
        self.assertEqual(guarded,{'stop_stalled','stop_before_send','foreign','second_process','competing_route','other_effect','receiver_restart','retarget','grant_changed','expired'})
        self.assertEqual(guarded-{s for s,v,_ in seen if v!='guarded'},{'stop_stalled'})
        self.assertLess(max(m for r in d['rows'] for m in r.get('ms',[])),1000)
class SaveEvidence(unittest.TestCase):
    def test_guarded_saves_only_the_bound_draft(self):
        import save_study
        d=data('save')
        self.assertEqual(len(d['rows']),360)   # Edition 13's plan. This edition's study has more cases.
        for r in d['rows']:
            file,other=('a/same.txt','b/same.txt') if r['which']=='A' else ('b/same.txt','a/same.txt')
            text=((save_study.DRAFTS[r['draft']] if r['which']=='A' else 'other')+'\n').encode().hex()
            before,after=r['before'],r['after']
            if r['arm']!='guarded':continue
            self.assertEqual(r['faults'],[],r['id'])
            self.assertEqual(after[other] if other in after else None,before.get(other),r['id'])
            self.assertEqual({k for k in {*before,*after} if before.get(k)!=after.get(k)}-{file},set(),r['id'])
            saved=r['case'] in ('stable','switch','crash_reserved','crash_delivered')
            self.assertEqual(r['result']=='saved',saved,(r['id'],r['case']))
            if saved:self.assertEqual((after[file],r['disk_check'],r['fresh']),(text,'satisfied','occupied'))
            elif r['case']!='editor_restarted':self.assertEqual(after,before,r['id'])
            for n in r.get('attention',[]):
                if isinstance(n,dict):HELD.validate(n)
    def test_controls(self):
        got={}
        for r in data('save')['rows']:
            if r['arm']!='guarded':got.setdefault((r['arm'],r['case']),set()).add(r['result'])
        self.assertEqual(got['ambient','switch'],{'wrong_document'})
        for arm in ('no_revision','no_destination','no_format','no_hooks','no_path+destination','no_lifetime+revision'):
            for (a,case),results in got.items():
                if a==arm:self.assertFalse(results&{'held','saved','error','other'},(a,case,results))
        # These two guards overlap with others. Removing one alone changes nothing, which is reported and not hidden.
        self.assertEqual({k:v for k,v in got.items() if k[0] in ('no_lifetime','no_path')},{('no_lifetime','reopen'):{'held'},('no_lifetime','reload'):{'held'},('no_path','renamed'):{'held'}})
class CampaignEvidence(unittest.TestCase):
    def test_audit_rebuilds_the_submission(self):
        r=audit.check(REC/'campaign',current=False)
        self.assertTrue(r['eligible_for_review'])
        self.assertEqual((r['received'],r['crash_restarts'],r['cohort']),(1000,200,'linux-gtk-chromium-durable-13b'))
        self.assertEqual(r['outcomes'],dict(browser=dict(verified=500),native=dict(verified=500)))
        self.assertEqual(r['operations'],dict(reserved=0,consumed=1000,released=0))
    def test_audit_rejects_a_fault_without_its_record(self):
        rows=[json.loads(s) for s in (REC/'campaign/traces.jsonl').read_text().splitlines()]
        plan=audit.reliability.schedule()
        data=json.loads((REC/'campaign/results.json').read_text())
        record=dict(lost_reply='disconnected',new_request='requests',worker_crash='killed',delayed_commit='before_drain',reservation_race='stalled')
        for fault,event in record.items():
            i,x=next((i,x) for i,x in enumerate(rows) if x['fault']==fault)
            self.assertTrue(audit.injected(x),fault)
            bare=dict(x,timeline=[e for e in x['timeline'] if e[0]!=event])
            row=audit.assemble(bare,plan[i])
            self.assertFalse(row['injected'],fault)
            score=audit.reliability.score(dict(data,runs=data['runs'][:i]+[row]+data['runs'][i+1:]))
            self.assertFalse(score['eligible_for_review'],fault)
            self.assertIn('unconfirmed_injected',score['fault_counts'])
        x=next(x for x in rows if x['fault']=='lost_reply')
        for change in (dict(replies_read=1),dict(socket_closed=False)):
            other=dict(x,timeline=[[e[0],dict(e[1],**change)] if e[0]=='disconnected' else e for e in x['timeline']])
            self.assertFalse(audit.injected(other),change)
    def test_audit_rejects_a_changed_trace(self):
        rows=[json.loads(s) for s in (REC/'campaign/traces.jsonl').read_text().splitlines()[:10]]
        plan=audit.reliability.schedule()
        for x,p in zip(rows,plan):
            self.assertTrue(audit.assemble(x,p)['challenged'],x['trial'])
            twice=json.loads(json.dumps(x))
            twice['after']['commits']*=2
            with self.assertRaises(AssertionError):audit.assemble(twice,p)
            quiet=dict(x,timeline=[e for e in x['timeline'] if e[0] not in ('same_id','fresh_id','race')])
            self.assertFalse(audit.assemble(quiet,p)['challenged'])
class UnchangedEvidence(unittest.TestCase):
    def test_edition_13_recordings_are_byte_identical(self):
        lines=(ROOT/'supplement/Edition13.sha256').read_text().splitlines()
        old={p[2:]:d for d,p in (l.split('  ',1) for l in lines) if p.startswith('./lab/durable/recorded/')}
        self.assertGreater(len(old),20)
        for p,d in old.items():self.assertEqual(shards.sha(ROOT/p),d,p)
class TextEvidence(unittest.TestCase):
    def test_documents_quote_the_recorded_numbers(self):
        sys.path.insert(0,str(ROOT/'tools'))
        from durable_numbers import blocks
        for key,name in (('chapter','20-restart.md'),('verification','Verification.md')):
            text=(ROOT/name).read_text()
            for block in blocks()[key]:self.assertIn(block,text,name)
class OtherEvidence(unittest.TestCase):
    def test_languages(self):
        sys.path.insert(0,str(ROOT/'lab/extended'))
        folder=ROOT/'lab/languages'
        rows=json.loads((folder/'recorded.json').read_text())['rows']
        self.assertEqual((len(rows),{r['result'] for r in rows}),(52,{'saved','held'}))
        self.assertTrue(all(r['verdict']['repair']!='wrong' and r['structure_matches'] for r in rows))
        self.assertEqual({r['verdict']['key'] for r in rows if r['variant']=='remap'},{'wrong'})
        q=json.loads((folder/'model.json').read_text())
        for x in q['questions']:
            for k,v in x['answers'].items():
                want=x['expected']
                self.assertEqual(x['grades'][k],('absent_hold' if v is None else 'overreach') if want is None else 'hold' if v is None else 'right' if v==want else 'wrong')
        self.assertEqual(q['summary'],{k:dict(Counter(x['grades'][k] for x in q['questions'])) for k in q['summary']})
    def test_inventory(self):
        rows={r['variant']:r for r in json.loads((ROOT/'lab/inventory/recorded.json').read_text())['rows']}
        self.assertTrue(all(p['wrong_after']==0 for p in rows['both']['phases']))
        self.assertTrue(any(p['wrong_after'] for p in rows['events']['phases']))
        self.assertTrue(any(p['wrong_before_listing'] for p in rows['listing']['phases']))
        self.assertTrue(all(r['forgotten'] and not r['unapproved_rows'] for r in rows.values()))
    def test_reader_record_is_for_this_page(self):
        d=json.loads((ROOT/'lab/durable/recorded15/reader/reader.json').read_text())   # Each edition records its own page.
        self.assertEqual(d['page_sha256'],shards.sha(ROOT/'Computer-Use.html'))
        for r in d['rows']:self.assertEqual([r[k] for k in ('duplicate_ids','missing_anchors','sideways_overflow_px','errors','network')],[[],[],0,[],[]],r['width'])
    def test_blocked_work_is_not_claimed(self):
        rows=json.loads((REC/'blocked.json').read_text())['rows']
        self.assertTrue(rows and all(r['status'] in ('blocked','not_run') and r['reason'] for r in rows))
if __name__=='__main__':unittest.main()
