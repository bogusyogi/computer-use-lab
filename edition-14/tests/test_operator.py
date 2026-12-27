"""An operator may close a held write. The decision is never device proof and never makes a second write possible."""
import json,socket,sqlite3,threading,unittest
from test_durable import Case,Fake,grant
import attention,harness
from link import service

OPERATORS=dict(olga=harness.token_hash('olga'),oscar=harness.token_hash('oscar'))
def task(name,authorization,operators=('olga',)):
    g=grant('item','fake',task=name,authorization=authorization,operators=list(operators))
    return g
class Settle(Case):
    def held(self,variant='guarded',mode='unknown',authorizations=('A','B')):
        b=self.bed(Fake(mode),[task(f't{i}',a) for i,a in enumerate(authorizations)],variant=variant,operators=OPERATORS)
        s=b.script(prefix='a',task=0)
        s.open()
        act=s.action(s.observe())
        self.assertEqual(s.send(act)['error'],'uncertain_check_status')
        self.until(lambda:b.d.operator('olga',dict(verb='held'))['held'][0]['basis']!='not_checked')
        return b,s,act
    def look(self,b,who='olga'):return b.d.operator(who,dict(verb='held'))['held']
    def decide(self,b,who='olga',decision='not_applied',**change):
        h=(self.look(b) or [dict(operation='none',saw=0)])[0]
        q=dict(verb='settle',operation=h['operation'],saw=h['saw'],decision=decision,evidence=dict(kind='inspection',statement='The counter still reads zero on the screen.'))
        q.update(change)
        return b.d.operator(who,q)
    def attempt(self,b,i,prefix):
        s=b.script(prefix=prefix,task=i)
        s.open()
        return s.attempt().get('error','sent')
    def decisions(self,b):return [dict(r) for r in b.d.ledger.db.execute('select * from settlement')]

    def test_decision_is_recorded_apart_and_is_not_proof(self):
        b,s,act=self.held()
        self.assertEqual(self.decide(b,decision='applied').get('recorded'),True)
        row,=self.decisions(b)
        self.assertEqual((row['operator'],row['decision'],json.loads(row['evidence'])['kind']),('olga','applied','inspection'))
        self.assertGreater(row['ms'],0)
        self.assertEqual(b.rows(),[('attested_applied','operator_decision')])
        st=s.status(act['request_id'])
        self.assertNotIn('receipt',st)
        self.assertEqual((st['goal']['state'],st['goal']['satisfied']),('unverified',[]))
        self.assertEqual(b.d.call('alice',act)['error'],'operator_decided')
        b.reboot()
        self.assertEqual((self.decisions(b),self.look(b)),([row],[]))
    def test_authorization_stays_spent_and_object_waits_for_proof(self):
        b,s,act=self.held()
        self.decide(b)
        b.driver.mode='applied'
        self.assertEqual(self.attempt(b,1,'b'),'object_suspect')
        b.reboot()
        self.assertEqual(self.attempt(b,1,'c'),'object_suspect')
        b.driver.instance='i2'   # The target restarted. Input queued in the old one is gone.
        self.assertEqual(self.attempt(b,1,'d'),'sent')
        self.assertEqual(len(b.driver.log),2)
    def test_a_new_instance_unblocks_only_if_the_driver_says_it_rules_out_late_input(self):
        for variant,fences,want in (('guarded',False,'object_suspect'),('guarded',True,'sent'),('trusting_instance',False,'sent')):
            b,s,act=self.held(variant)
            self.decide(b)
            b.driver.mode,b.driver.instance,b.driver.restart_fences='applied','i2',fences
            self.assertEqual(self.attempt(b,1,'b'),want,(variant,fences))
    def test_drivers_declare_no_fence_unless_they_can_show_one(self):
        from drivers import Driver,FileCounter,Page
        a,b=dict(instance='x',browser='1'),dict(instance='y',browser='1')
        self.assertFalse(Driver.fences(None,a,b))
        self.assertFalse(FileCounter('p',False).fences(a,b))
        click=Page.__new__(Page)
        click.keyed=False
        self.assertFalse(click.fences(a,b))                        # A reload is not enough for raw input.
        self.assertTrue(click.fences(a,dict(b,browser='2')))       # A new browser process is.
        click.keyed=True
        self.assertTrue(click.fences(a,b))                         # The receiver itself checks the page instance.
    def test_same_authorization_is_never_reissued(self):
        b,s,act=self.held(authorizations=('A','A'))
        self.decide(b)
        b.driver.mode,b.driver.instance='applied','i2'
        self.assertEqual(self.attempt(b,1,'b'),'occupied')
        self.assertEqual(len(b.driver.log),1)
    def test_late_landing_is_recorded_as_a_contradiction(self):
        b,s,act=self.held()
        self.decide(b)
        b.driver.done[b.driver.log[0]]=True   # The original write lands after the operator said it had not.
        self.until(lambda:self.look_contradicted(b))
        c,=self.look_contradicted(b)
        self.assertEqual((c['decision'],c['found']),('not_applied','applied'))
        self.assertEqual(b.rows(),[('attested_not_applied','operator_decision')])
        self.assertEqual(len(b.driver.log),1)
        self.assertNotIn('receipt',s.status(act['request_id']))
        b.driver.mode='applied'
        self.assertEqual(self.attempt(b,1,'b'),'sent')   # The old input is accounted for.
    def look_contradicted(self,b):return b.d.operator('olga',dict(verb='held'))['contradicted']
    def test_stale_decision_is_refused(self):
        b,s,act=self.held()
        old=self.look(b)[0]
        self.assertEqual(self.decide(b,saw=old['saw']-1)['error'],'stale')
        b.reboot()
        self.until(lambda:self.look(b)[0]['saw']>old['saw'])
        self.assertEqual(self.decide(b,saw=old['saw'])['error'],'stale')
        self.assertEqual((b.rows()[0][0],self.decisions(b)),('reserved',[]))
    def test_foreign_decision_is_refused(self):
        b,s,act=self.held()
        op=self.look(b)[0]
        self.assertEqual(self.look(b,'oscar'),[])
        for who in ('oscar','alice',None):
            self.assertEqual(self.decide(b,who=who,operation=op['operation'],saw=op['saw'])['error'],'scope',who)
        for bad in (dict(evidence=dict(kind='inspection',statement='no')),dict(decision='verified'),dict(extra=1)):
            self.assertEqual(self.decide(b,**bad)['error'],'malformed',bad)
        self.assertEqual(self.decisions(b),[])
    def test_write_still_in_flight_cannot_be_settled(self):
        b=self.bed(Fake('unknown'),[task('t0','A')],operators=OPERATORS)
        b.driver.block=threading.Event()
        s=b.script()
        s.open()
        t=threading.Thread(target=s.attempt)
        t.start()
        self.until(lambda:b.driver.log)
        self.assertEqual(self.decide(b)['error'],'in_flight')
        b.driver.block.set()
        t.join(5)
    def test_proof_wins_over_a_decision(self):
        b,s,act=self.held()
        h=self.look(b)[0]
        b.d.closing.set()   # Stop the janitor so the decision is what discovers the proof.
        b.d.janitor.join(5)
        b.driver.done[b.driver.log[0]]=True
        self.assertEqual(self.decide(b,operation=h['operation'],saw=h['saw'])['error'],'superseded_by_proof')
        self.assertEqual((b.rows(),self.decisions(b)),([('consumed','receiver_record')],[]))
    def test_database_refuses_forged_or_edited_decisions(self):
        b,s,act=self.held()
        db=b.d.ledger.db
        with self.assertRaises(sqlite3.DatabaseError):db.execute("update operation set phase='attested_applied',basis='operator_decision'")
        self.decide(b)
        for sql in ("update settlement set operator='oscar'","delete from settlement"):
            with self.assertRaises(sqlite3.DatabaseError,msg=sql):db.execute(sql)

    def test_the_socket_keeps_callers_and_operators_apart(self):
        b,s,act=self.held()
        path=b.tmp.name+'/d.sock'
        with service(b.d,path):
            for first,q,want in ((dict(operator_token='olga'),dict(verb='held'),'held'),(dict(token='olga'),dict(verb='held'),'error'),
                                 (dict(operator_token='alice'),dict(verb='held'),'error'),(dict(token='alice'),dict(verb='held'),'error'),(dict(token='alice',operator_token='olga'),dict(verb='held'),'error')):
                with socket.socket(socket.AF_UNIX) as c:
                    c.settimeout(3)
                    c.connect(path)
                    c.sendall(json.dumps(first).encode()+b'\n'+json.dumps(q).encode()+b'\n')
                    self.assertIn(want,json.loads(c.makefile().readline()),first)

    # Controls. Each removes one guard and must fail on it.
    def test_control_stale_ok(self):
        b,s,act=self.held('stale_ok')
        self.assertTrue(self.decide(b,saw=0).get('recorded'))
    def test_control_any_operator(self):
        b,s,act=self.held('any_operator')
        h=self.look(b)[0]
        self.assertTrue(self.decide(b,who='oscar',operation=h['operation'],saw=h['saw']).get('recorded'))
    def test_control_no_suspect(self):
        b,s,act=self.held('no_suspect')
        self.decide(b)
        b.driver.mode='applied'
        self.assertEqual(self.attempt(b,1,'b'),'sent')
    def test_control_reissue(self):
        b,s,act=self.held('reissue',authorizations=('A','A'))
        self.decide(b)
        b.driver.mode,b.driver.instance='applied','i2'
        self.assertEqual(self.attempt(b,1,'b'),'sent')
    def test_control_forged_receipt(self):
        b,s,act=self.held('forged_receipt')
        self.decide(b,decision='applied')
        self.assertIn('receipt',s.status(act['request_id']))
if __name__=='__main__':unittest.main()
