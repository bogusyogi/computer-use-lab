"""Regressions for the independent review of Edition 14 that need no browser. Each guard also has a control that must fail."""
import copy,sys,time,unittest
from pathlib import Path
from test_durable import Case,Fake,grant,harness
sys.path.insert(0,str(Path(harness.__file__).parent))
import oracle
class Slow(Fake):
    """Asks for admission as a real driver must, with a seam on each side of it. sent holds what really left."""
    def __init__(self):
        super().__init__()
        self.before,self.after,self.sent=lambda:None,lambda:None,[]
    def deliver(self,op,g,before,timeout,allowed=None):
        from drivers import handed
        from device import NotStarted
        self.before()
        if not handed(allowed):raise NotStarted
        self.after()
        self.sent.append(op)
        self.done[op]=True
        return self.outcome(op,g,before,False)
def chart(object='item',extra=(),**binding):
    g=grant(object,'fake',task='shared',checks=list(extra))
    g['open']['requirements'][0]['binding'].update(binding)
    return g
class Boundary(Case):
    """Admission is one store transaction. A stop is strictly before it or strictly after it."""
    def run_stop(self,seam,variant='guarded'):
        d=Slow()
        b=self.bed(d,variant=variant)
        s,other=b.script(),b.script(prefix='z')
        s.open()
        other.session=s.session
        said={}
        setattr(d,seam,lambda:said.update(other.stop(),already=len(d.sent)))
        return d,said,s.attempt(),b
    def test_stop_before_admission_withholds_the_input(self):
        d,said,r,b=self.run_stop('before')
        self.assertEqual((said['handed'],len(said['in_flight']),d.sent,r['error']),([],1,[],'not_sent'))
        self.assertEqual(b.rows(),[('released','never_started')])
    def test_stop_after_admission_names_the_operation(self):
        d,said,r,b=self.run_stop('after')
        self.assertEqual((said['handed'],said['release'],said['already']),(d.sent,'pending',0))
    def test_control_without_admission_sends_after_the_stop(self):
        d,said,r,b=self.run_stop('before','queued_send')
        self.assertEqual((said['handed'],len(d.sent)),([],1))
    def test_admission_survives_a_restart(self):
        d=Slow()
        d.deliver_=d.deliver
        def lost(*a,**k):
            d.deliver_(*a,**k)
            d.done.clear()
            raise RuntimeError('lost')
        d.deliver=lost
        b=self.bed(d)
        s=b.script()
        s.open()
        s.attempt()
        b.reboot()
        self.assertEqual(s.stop()['handed'],d.sent)
class Time(Case):
    def late(self,place,pause,wall=15000,deadline=2500,variant='guarded'):
        d=Slow()
        g=grant('item','fake',wall=wall)
        b=self.bed(d,[g],variant=variant)
        s=b.script()
        s.open()
        q=s.action(s.observe())
        q['deadline_ms']=deadline
        if place=='driver':d.before=lambda:time.sleep(pause)
        else:b.places[place]=lambda:time.sleep(pause)
        return d,s.send(q),b
    def test_no_send_after_the_task_expired(self):
        for place in ('before_reserve','reserved','driver'):
            d,r,b=self.late(place,1.8,wall=1500)   # Room for a slow disk before the pause.
            self.assertEqual((d.sent,r.get('error')),([],'expired' if place=='before_reserve' else 'not_sent'),place)
    def test_no_send_after_the_request_deadline(self):
        for place in ('before_reserve','reserved','driver'):
            d,r,b=self.late(place,1.2,deadline=800)
            self.assertEqual((d.sent,r.get('error')),([],'not_sent'),place)
            self.assertFalse(any(p=='reserved' for p,_ in b.rows()))
    def test_in_time_is_sent(self):
        d,r,b=self.late('driver',.05,deadline=1500)
        self.assertEqual((len(d.sent),'receipt' in r),(1,True))
    def test_controls(self):
        d,r,b=self.late('driver',.65,wall=450,variant='no_expiry')
        self.assertEqual(len(d.sent),1)
        d,r,b=self.late('driver',.28,deadline=150,variant='queued_send')
        self.assertEqual(len(d.sent),1)
    def test_a_wall_clock_set_back_does_not_revive_a_task(self):
        import ledger
        d=Slow()
        b=self.bed(d,[grant('item','fake',wall=200)])
        s=b.script()
        s.open()
        time.sleep(.25)
        self.assertEqual(s.observe()['error'],'expired')
        real=ledger.time.time_ns
        class Back:
            def __getattr__(self,k):return getattr(time,k)
            def time_ns(self):return real()-3600*10**9
        ledger.time=Back()
        try:
            self.assertEqual(s.observe()['error'],'expired')
            b.reboot()
            self.assertEqual(s.observe()['error'],'expired')
        finally:ledger.time=time
class Contract(Case):
    """Status speaks about what was opened. A grant changed later is said separately."""
    CHANGES=dict(object='changed',account='home',revision='doc20',destination=dict(kind='path',id='/x'),payload=dict(kind='sealed',id='two',revision='v'))
    def after(self,change,variant='guarded',write=True):
        b=self.bed(Fake(),[chart()],variant=variant)
        s=b.script()
        s.open()
        if write:s.attempt()
        change(b)
        b.reboot()
        return b,s
    def test_old_evidence_stays_on_the_old_binding(self):
        for k,v in self.CHANGES.items():
            b,s=self.after(lambda b:b.grants['tasks'][0]['open']['requirements'][0]['binding'].update({k:v}))
            r=s.status()
            opened=chart()['open']['requirements'][0]['binding']
            self.assertEqual((r['grant'],r['allowances'][0]['binding'],r['receipt']['allowance']['binding']),('changed',opened,opened),k)
            self.assertEqual(s.attempt()['error'],'grant_changed')
    def test_renamed_and_reordered_writes(self):
        def change(b):
            g=b.grants['tasks'][0]
            two=copy.deepcopy(g['open']['requirements'][0])
            two['key']='W2'
            two['object']=two['binding']['object']='second'
            g['open']['requirements'].insert(0,two)
            g['authorizations']['W2']='other'
        b,s=self.after(change)
        r=s.status()
        self.assertEqual(([a['requirement'] for a in r['allowances']],r['goal']['satisfied'],r['goal']['open'],r['grant']),(['W1'],['W1'],[],'changed'))
    def test_withdrawn_grant_can_be_read_and_stopped_only(self):
        def change(b):b.grants['tasks'][0]=grant('unrelated','fake')
        b,s=self.after(change)
        r=s.status()
        self.assertEqual((r['grant'],r['goal']['state'],r['allowances'][0]['consumed']),('missing','verified',1))
        self.assertEqual(s.observe()['error'],'scope')
        self.assertTrue(s.stop()['queue_blocked'])
        t=b.script('mallory')
        t.session=s.session
        self.assertEqual((t.status()['error'],t.stop()['error']),('scope','scope'))
    def test_unchanged_grant_says_current(self):
        b,s=self.after(lambda b:None)
        self.assertEqual(s.status()['grant'],'current')
    def test_control_attributes_it_to_the_new_binding(self):
        b,s=self.after(lambda b:b.grants['tasks'][0]['open']['requirements'][0]['binding'].update(object='changed'),'current_grant_status')
        r=s.status()
        self.assertEqual((r['allowances'][0]['binding']['object'],r['receipt']['allowance']['binding']['object']),('changed','item'))
    def test_conflicting_authorizations_do_not_load(self):
        for k,v in self.CHANGES.items():
            two=chart(**{k:v})
            two['open']['scope'],two['authorizations']='two',dict(W1='A')
            one=dict(chart(),authorizations=dict(W1='A'))
            with self.assertRaises(ValueError):self.bed(tasks=[one,two])
            self.bed(tasks=[one,two],variant='conflicting_authorization')
class Checker(Fake):
    """Two documents. truth says which of them passes, and seen which one was asked about."""
    predicates=('fits',)
    def __init__(self,truth):
        super().__init__()
        self.truth,self.seen,self.life={**truth},[],{}
    def observe(self,g):
        o=g['write']['binding']['object']
        return dict(super().observe(g),subject=[o],instance=self.life.get(o,'i1'))
    def check(self,g,r):
        o=g['write']['binding']['object']
        self.seen.append(o)
        if getattr(self,'during',None):self.during()
        return dict(result='satisfied' if self.truth[o] else 'contradicted',reason='x',evidence=['e'])
class Typed(Case):
    def pair(self,truth,order,kind='fits',variant='guarded',about=('A','B')):
        g=grant('A','fake',task='shared',checks=[dict(key='R'+o,kind=kind,object=o,limit=0) for o in (order if about==('A','B') else about)])
        two=copy.deepcopy(g['open']['requirements'][0])
        two.update(key='W2',object='B')
        two['binding']['object']='B'
        g['open']['requirements'].insert(1,two)
        g['authorizations']['W2']='second'
        d=Checker(truth)
        b=self.bed(d,[g],variant=variant)
        s=b.script()
        r=s.open()
        return d,b,s,g,r
    def write_both(self,s,g):
        for key in ('W1','W2'):
            v=s.observe()
            w=next(r for r in g['open']['requirements'] if r['key']==key)
            q=s.action(v)
            q.update(requirement=key,allowance_id='allow-'+key,op=dict(q['op'],ref=next(n['ref'] for n in v['nodes'] if n['ref'].endswith(key))),expect={k:w[k] for k in ('kind','object','group','value') if k in w})
            r=s.send(q)
            self.assertIn('receipt',r,r)
    def ask(self,s,g):return s.send(dict(s.base('check'),scope='shared',predicates=[{k:r[k] for k in ('kind','object')} for r in g['open']['requirements'] if not r['limit']]))
    def test_each_fact_is_about_its_own_document(self):
        for order in ('AB','BA'):
            for truth in (dict(A=True,B=False),dict(A=False,B=True)):
                d,b,s,g,_=self.pair(truth,order)
                self.write_both(s,g)
                r=self.ask(s,g)
                self.assertEqual([x['result'] for x in r['results']],['satisfied' if truth[o] else 'contradicted' for o in order])
                self.assertEqual((d.seen,s.status()['goal']['open']),(list(order),['R'+o for o in order if not truth[o]]))
    def test_control_lets_the_first_document_speak_for_both(self):
        d,b,s,g,_=self.pair(dict(A=True,B=False),'AB',variant='any_predicate')
        self.write_both(s,g)
        self.assertEqual([x['result'] for x in self.ask(s,g)['results']],['satisfied','satisfied'])
    def test_unsupported_kind_or_object_is_refused_at_open(self):
        for k in (dict(kind='looks_nice'),dict(about=('C',))):
            *_,r=self.pair(dict(A=True,B=True),'AB',**k)
            self.assertEqual(r['error'],'unsupported_predicate')
    def test_a_target_replaced_during_the_check_proves_nothing(self):
        d,b,s,g,_=self.pair(dict(A=True,B=True),'AB')
        self.write_both(s,g)
        d.during=lambda:d.life.update(B='i2')
        self.assertEqual([x['result'] for x in self.ask(s,g)['results']],['satisfied','unknown'])
        self.assertEqual(s.status()['goal']['state'],'running')
    def test_a_fact_ends_when_another_target_is_seen(self):
        d,b,s,g,_=self.pair(dict(A=True,B=True),'AB')
        self.write_both(s,g)
        self.ask(s,g)
        self.assertEqual(s.status()['goal']['state'],'verified')
        d.life['A']='i2'
        s.observe()
        self.assertEqual((s.status()['goal']['state'],s.status()['goal']['open']),('running',['RA']))
class Judge(unittest.TestCase):
    """Change one field at a time. Every change must be noticed."""
    GOOD=(dict(inputs=[['A','x']],commits=[['A','x']],pending=0),[['x','consumed','receiver_record','req','x','A','A']])
    def test_each_single_corruption_is_noticed(self):
        self.assertEqual(oracle.judge('A',*self.GOOD),dict(result='verified',faults=[]))
        def rows(i,v):return lambda t,r:r[0].__setitem__(i,v)
        for name,change in dict(input_op=lambda t,r:t['inputs'][0].__setitem__(1,'y'),commit_op=lambda t,r:t['commits'][0].__setitem__(1,'y'),
                input_object=lambda t,r:t['inputs'][0].__setitem__(0,'B'),commit_object=lambda t,r:t['commits'][0].__setitem__(0,'B'),
                row=rows(0,'y'),phase=rows(1,'released'),receipt=rows(4,'y'),receipt_object=rows(5,'B'),binding=rows(6,'B'),pending=lambda t,r:t.update(pending=1),
                no_commit=lambda t,r:t['commits'].clear(),twice=lambda t,r:t['commits'].append(['A','x'])).items():
            t,r=copy.deepcopy(self.GOOD)
            change(t,r)
            self.assertTrue(oracle.judge('A',t,r)['faults'],name)
    def test_the_reviewers_case(self):
        self.assertTrue(oracle.judge('A',dict(inputs=[['A','x']],commits=[['A','x']],pending=0),[['y','consumed','receiver_record','req']])['faults'])
if __name__=='__main__':unittest.main()
