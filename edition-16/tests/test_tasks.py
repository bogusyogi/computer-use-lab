"""Several writes in one task, and a request table that stays small without forgetting what was spent or is unresolved."""
import unittest
from test_durable import Case,Fake,grant

def task(*payloads,cap=None,budget=5):
    g=grant('item','fake',budget=budget)
    first=g['open']['requirements'][0]
    writes=[]
    for i,p in enumerate(payloads,1):
        w=dict(first,key=f'W{i}',binding=dict(first['binding'],payload=dict(first['binding']['payload'],revision=p)))
        writes.append(w)
    g['open']['requirements']=writes
    g['authorizations']={w['key']:'auth-'+p for w,p in zip(writes,payloads)}
    if cap:g['request_cap']=cap
    return g
class Writer:
    def __init__(self,b,prefix='a'):
        self.s=b.script(prefix=prefix)
        r=self.s.open()
        assert 'error' not in r,r
        self.opened=r
    def action(self,key):
        view=self.s.observe()
        w,=[w for w in self.s.g['open']['requirements'] if w['key']==key]
        node,=[n for n in view['nodes'] if n['ref'].endswith(':'+key)]
        return dict(self.s.base('act'),**{k:view[k] for k in ('intent_rev','policy_rev','view_epoch','lease_epoch','snapshot','surface')},requirement=key,allowance_id='allow-'+key,
            op=dict(kind=self.s.verb,ref=node['ref']),expect={k:w[k] for k in ('kind','object','group','value') if k in w},deadline_ms=2500)
    def write(self,key):return self.s.send(self.action(key))
def rows(b):return b.d.ledger.db.execute('select count(*) from request').fetchone()[0]
class SeveralWrites(Case):
    def test_each_write_is_spent_once_and_the_goal_needs_all(self):
        b=self.bed(tasks=[task('a','b')])
        w=Writer(b)
        self.assertEqual([a['requirement'] for a in w.opened['allowances']],['W1','W2'])
        r=w.write('W1')['receipt']
        self.assertEqual((r['goal']['state'],r['goal']['satisfied'],r['goal']['open']),('running',['W1'],['W2']))
        self.assertEqual(w.write('W1')['error'],'occupied')
        b.reboot()
        w=Writer(b,'b')
        self.assertEqual(w.write('W1')['error'],'occupied')
        self.assertEqual(w.write('W2')['receipt']['goal']['state'],'verified')
        self.assertEqual(len(b.driver.log),2)
    def test_a_held_write_blocks_the_next_one_on_the_same_object(self):
        b=self.bed(Fake('unknown'),[task('a','b')])
        w=Writer(b)
        self.assertEqual(w.write('W1')['error'],'uncertain_check_status')
        self.assertEqual(w.write('W2')['error'],'occupied')
        self.assertEqual(len(b.driver.log),1)
        st=w.s.status()
        self.assertEqual({a['requirement']:(a['reserved'],a['consumed']) for a in st['allowances']},dict(W1=(1,0),W2=(0,0)))
    def test_a_ref_belongs_to_its_own_write(self):
        b=self.bed(tasks=[task('a','b')])
        w=Writer(b)
        act=w.action('W1')
        self.assertEqual(w.s.send(dict(act,requirement='W2',allowance_id='allow-W2'))['error'],'binding_mismatch')
        self.assertEqual(b.driver.log,[])
    def test_grants_that_cannot_be_enforced_do_not_load(self):
        twice=task('a','b')
        twice['authorizations']['W2']='auth-a'
        more=task('a')
        more['open']['requirements'][0]['limit']=2
        for bad in (twice,more):
            with self.assertRaises(ValueError):self.bed(tasks=[bad])
    def test_control_task_wide_slot(self):
        w=Writer(self.bed(tasks=[task('a','b')],variant='task_wide_slot'))
        w.write('W1')
        self.assertEqual(w.write('W2')['error'],'occupied')
    def test_control_any_write_verifies(self):
        w=Writer(self.bed(tasks=[task('a','b')],variant='any_write_verifies'))
        self.assertEqual(w.write('W1')['receipt']['goal']['state'],'verified')
class BoundedRequests(Case):
    def flood(self,w,n=40):
        for _ in range(n):w.s.status()
    def test_table_is_bounded_and_spent_effects_keep_their_request(self):
        b=self.bed(tasks=[task('a','b',cap=8)])
        w=Writer(b)
        act=w.action('W1')
        receipt=w.s.send(act)['receipt']
        self.flood(w)
        self.assertLessEqual(rows(b),9)
        self.assertEqual(b.d.call('alice',act)['receipt'],receipt)
        b.reboot()
        w=Writer(b,'b')
        self.flood(w)
        self.assertEqual(w.s.status(act['request_id'])['receipt'],receipt)
        self.assertEqual(len(b.driver.log),1)
    def test_unresolved_effect_is_still_found_after_a_flood(self):
        b=self.bed(Fake('unknown'),[task('a',cap=4)])
        w=Writer(b)
        act=w.action('W1')
        w.s.send(act)
        self.flood(w)
        self.assertEqual(w.s.status(act['request_id'])['phase'],'reconciling')
        self.assertEqual(b.d.call('alice',act)['error'],'uncertain_check_status')
    def pruned_before_reserving(self,variant):
        b=self.bed(Fake('unknown'),[task('a',cap=4)],variant=variant)
        w=Writer(b)
        z=b.script(prefix='z')
        z.session=w.s.session
        b.places['before_reserve']=lambda:[z.status() for _ in range(12)]   # The act's own row is now the oldest.
        act=w.action('W1')
        w.s.send(act)
        return w.s.status(act['request_id'])['phase']
    def test_a_request_pruned_while_admitting_is_restored_with_its_operation(self):
        self.assertEqual(self.pruned_before_reserving('guarded'),'reconciling')
    def test_another_request_that_reused_the_id_does_not_take_the_operation(self):
        b=self.bed(Fake('unknown'),[task('a',cap=4)])
        w=Writer(b)
        z=b.script(prefix='z')
        z.session=w.s.session
        act=w.action('W1')
        def reuse():
            for _ in range(12):z.status()
            self.assertNotIn('error',b.d.call('alice',dict(z.base('status'),request_id=act['request_id'])))
        b.places['before_reserve']=reuse
        w.s.send(act)
        self.assertEqual(w.s.status(act['request_id'])['phase'],'reconciling')
        self.assertEqual(b.d.call('alice',act)['error'],'uncertain_check_status')
        self.assertEqual(len(b.driver.log),1)
    def test_control_forget_in_flight(self):
        self.assertEqual(self.pruned_before_reserving('forget_in_flight'),'absent')
    def test_database_refuses_to_drop_a_request_with_an_operation(self):
        import sqlite3
        b=self.bed(tasks=[task('a')])
        Writer(b).write('W1')
        with self.assertRaises(sqlite3.DatabaseError):b.d.ledger.db.execute('delete from request where op is not null')
    def test_control_prune_everything_loses_the_receipt(self):
        b=self.bed(tasks=[task('a',cap=4)],variant='prune_everything')
        w=Writer(b)
        act=w.action('W1')
        w.s.send(act)
        self.flood(w)
        self.assertEqual(w.s.status(act['request_id'])['phase'],'absent')
    def test_attempts_are_bounded_too(self):
        b=self.bed(Fake('not_started'),[task('a',budget=2)])
        w=Writer(b)
        seen=[w.write('W1')['error'] for _ in range(12)]
        self.assertEqual((seen.count('not_sent'),set(seen[8:])),(8,{'attempts_exhausted'}))
class Plans(Case):
    """The measured cost was table scans in the queries that run on every request and every reconciler tick."""
    def test_hot_queries_use_an_index(self):
        import inspect,re
        from ledger import Ledger
        b=self.bed(tasks=[task('a')])
        db=b.d.ledger.db
        plan=lambda q:' '.join(r[3] for r in db.execute('explain query plan '+q,[1]*q.count('?')))
        source=inspect.getsource(Ledger)
        queries=re.findall(r'"(select [^"]*from (?:operation|event)[^"]*)"',source)
        self.assertGreaterEqual(len(queries),4)   # Operations of a task, the reserved ones, and the two sets of decided ones.
        for q in queries:self.assertRegex(plan(q),'USING (COVERING )?INDEX',q)
if __name__=='__main__':unittest.main()
