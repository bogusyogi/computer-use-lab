"""A deliberately narrow Protocol 3 device. One host-created task per instance.
No arbitrary URL, filesystem access, evaluator, model or privilege negotiation on the wire.
"""
from copy import deepcopy
import json,sqlite3,threading,time,secrets
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT=Path(__file__).resolve().parents[2]
SCHEMA=json.loads((ROOT/'examples/Core.schema.json').read_text())['$defs']
METHODS=dict(open='Opened',observe='View',act='ActResult',check='Checked',status='Status',stop='Stopped')
VALIDATORS={k:Draft202012Validator({'$defs':SCHEMA,'$ref':'#/$defs/'+k}) for k in ['Request','Error',*METHODS.values()]}
REQUESTS=json.loads((ROOT/'examples/Requests.json').read_text())
OPEN=deepcopy(REQUESTS[0])
OPEN.update(operating_profile='strict',perception=dict(profile='strict',ceiling='off',remote_images=False))
OPEN['budget']['max_prompts']=0
REQ=OPEN['requirements'][0]
BINDING=REQ['binding']
EXPECT={k:v for k,v in REQ.items() if k in ('kind','object','group','value')}
LIMITS={k:OPEN[k] for k in ('operating_profile','perception','placement','interaction','disclosure','budget')}
SURFACE=REQUESTS[1]['surface']
SCOPE=OPEN['scope']
FENCES=['intent_rev','lease_epoch','policy_rev','surface','view_epoch','snapshot']
METER=dict(screen_captures=0,local_pixel_reads=0,model_image_inputs=0,remote_image_bytes=0,remote_derived_fields=0)

def reject_duplicates(pairs):
    r={}
    for k,v in pairs:
        if k in r:raise ValueError('duplicate field')
        r[k]=v
    return r
def decode(raw):
    def invalid(_):raise ValueError('not finite')
    if len(raw)>16384:raise ValueError('size')
    return json.loads(raw,object_pairs_hook=reject_duplicates,parse_constant=invalid)
def failure(id,reason):
    return dict(v=3,request_id=id if isinstance(id,str) and 0<len(id)<=512 else 'invalid',error=reason)

class Device:
    def __init__(self,target,store,hook=None):
        self.target=target
        self.hook=hook
        self.sid='lab-'+secrets.token_hex(8)
        self.base=dict(v=3,session=self.sid,task=SCOPE)
        self.lock=threading.RLock()
        self.serial=threading.Lock()
        self.db=sqlite3.connect(store,isolation_level=None,check_same_thread=False)
        self.db.execute("pragma synchronous=full")
        self.db.execute("create table slot(task text primary key,phase text,receipt text)")
        self.db.execute("insert into slot values(?,'free',NULL)",(SCOPE,))
        self.ids=set()
        self.seq=0
        self.epoch=0
        self.lease=1
        self.snapshot=self.subject=self.original=None
        self.opened=self.revoked=False
        self.geometry=None
        self.expires=0
    def phase(self):
        return self.db.execute('select phase from slot').fetchone()[0]
    def allowance(self,phase=None):
        phase=phase or self.phase()
        return dict(id='lab-unit',requirement='R2',authorized=1,reserved=int(phase=='reserved'),
                    consumed=int(phase=='consumed'),pending=['op1'] if phase=='reserved' else [],
                    binding=deepcopy(BINDING))
    def goal(self,phase=None):
        phase=phase or self.phase()
        met=['R2'] if phase=='consumed' else []
        if self.geometry is True:met+=['R3']
        pending=['R2'] if phase=='reserved' else []
        return dict(state='stopped' if self.revoked else 'reconciling' if pending else 'verified' if len(met)==2 else 'running',
                    satisfied=met,open=[n for n in ('R2','R3') if n not in met+pending],uncertain=pending)
    def versions(self):
        return dict(intent_rev=1,policy_rev='chart-1',lease_epoch=self.lease)
    def view(self,rid,source):
        self.epoch+=1
        self.subject,selected=source
        snap=self.snapshot='v'+str(self.epoch)
        return dict(**self.base,request_id=rid,**self.versions(),view_epoch=self.epoch,snapshot=snap,
                    scope=SCOPE,surface=SURFACE,complete=False,projection='matches_only',
                    coverage=[dict(scope='Right radio',complete=True),dict(scope='geometry',complete=False,reason='not_requested')],
                    nodes=[dict(ref=snap+':right',role='radio',group='Legend position',name=dict(state='known',value='Right'),
                       selected=dict(state='known',value=selected),actions=['select'] if not selected and self.phase()=='free' else [],source='browser_ax')],
                    more=['geometry'])
    def call(self,q):
        if type(q)!=dict or not VALIDATORS['Request'].is_valid(q):return failure(q.get('request_id') if type(q)==dict else None,'malformed')
        rid=q['request_id']
        m=q['method']
        # The stop path never waits for the model, browser, or serialized action queue.
        if m in ('stop','status'):
            with self.lock:result=self.dispatch(q,rid,m)
        else:
            with self.serial:result=self.dispatch(q,rid,m)
        VALIDATORS['Error' if 'error' in result else METHODS[m]].validate(result)
        return result
    def dispatch(self,q,rid,m):
        head=dict(**self.base,request_id=rid)
        def no(error):return failure(rid,error)
        with self.lock:
            if m!='open' and (not self.opened or q['session']!=self.sid or q['task']!=SCOPE):return no('scope')
            if rid in self.ids:return no('duplicate_use_status')
            self.ids.add(rid)
            self.seq+=1
            if m=='open':
                if self.opened or q!=dict(OPEN,request_id=rid):return no('unsupported_profile')
                self.opened=True
                self.expires=time.monotonic()+OPEN['budget']['wall_ms']/1000
                return dict(**head,**self.versions(),requirements=['R2','R3'],capabilities=[*METHODS,'select'],
                       limits=deepcopy(LIMITS),planner=dict(kind='host',reason='direct_script'),allowances=[self.allowance()])
            if m=='stop':
                if not self.revoked:self.lease+=1
                self.revoked=True
                self.snapshot=None
                pending=self.allowance()['pending']
                return dict(**head,lease_epoch=self.lease,queue_blocked=True,release='pending' if pending else 'released',in_flight=pending)
            if m=='status':
                phase,stored=self.db.execute('select phase,receipt from slot').fetchone()
                match=(q.get('original_request_id',self.original)==self.original and
                       ('operation' not in q or (self.original is not None and q['operation']=='op1')))
                r=dict(**head,seq=self.seq,goal=self.goal(),allowances=[self.allowance()],reservations=self.allowance()['pending'],
                      phase='absent' if not match else 'settled' if stored else 'dispatching' if phase=='reserved' else 'task')
                if stored and match:r.update(receipt=json.loads(stored),evidence=['ax-after']+(['bounds'] if self.geometry!=None else []))
                return r
            if self.revoked:return no('stopped')
            if time.monotonic()>self.expires:return no('expired')
            if m=='observe' and q!=dict(REQUESTS[1],**head):return no('unsupported_projection')
            if m=='check' and q!=dict(REQUESTS[3],**head):return no('unsupported_predicate')
            if m=='act':
                snap=self.snapshot
                self.snapshot=None
                if self.phase()!='free':return no('occupied')
                if not snap:return no('observe_first')
                expected=dict(REQUESTS[2],**head,**self.versions(),view_epoch=self.epoch,snapshot=snap,
                      allowance_id='lab-unit',op=dict(kind='select',ref=snap+':right'),expect=EXPECT)
                if q!=expected:return no('binding_mismatch')
                bound=self.subject
        if m=='observe':
            data=self.target.run(self.target.observe)
            with self.lock:return no('stopped') if self.revoked else self.view(rid,data)
        if m=='check':
            valid=self.target.run(self.target.fits)
            with self.lock:
                if self.revoked:return no('stopped')
                if self.phase()!='consumed':return no('select_first')
                self.geometry=valid
                return dict(**head,results=[dict(result='satisfied' if valid else 'contradicted',reason='layout_geometry',evidence=['bounds'])])
        assert m=='act'
        if self.hook:self.hook('before_read')
        if self.target.run(self.target.observe)!=(bound,False):return no('changed')
        if self.hook:self.hook('after_read')
        with self.lock:
            if self.revoked:return no('stopped')
            if time.monotonic()>self.expires:return no('expired')
            if self.db.execute("update slot set phase='reserved' where task=? and phase='free'",(SCOPE,)).rowcount!=1:return no('occupied')
            self.original=rid
        # At this fence the current operation is counted as in flight.
        if self.hook:self.hook('admitted')
        try:
            verdict=self.target.run(self.target.deliver,BINDING)
            after=self.target.run(self.target.observe)
        except Exception:return no('uncertain_check_status')
        with self.lock:
            if verdict=='rejected':
                self.db.execute("update slot set phase='refused'")
                return no('receiver_refused')
            if verdict!='applied' or after!=(bound,True):return no('uncertain_check_status')
            self.seq+=1
            view=self.view(rid,after) if not self.revoked else dict(state='unavailable',reason='stopped')
            receipt=dict(**head,operation='op1',requirement='R2',seq=self.seq,dispatch='sent',effect='confirmed',
                expect='satisfied',reason='observed',next='stop' if self.revoked else 'check',
                route=dict(find='browser_ax',deliver='typed',verify='browser_ax',interaction='foreground_allowed',
                           placement='current',impact_known=True,impacts=['unsaved_edits']),
                gate=dict(operating_profile='strict',risk=1,certainty='established',authority='granted',decision='allow',
                          grant='plan',policy_rev='chart-1',evidence_basis='qualified',rule='fixture.chart',rule_rev='1',
                          proof=['fixed_local_receiver','checked_binding'],prompt_kind='none'),
                interruption=dict(prompts=0,remaining=0,state='clear'),goal=self.goal('consumed'),usage=METER.copy(),
                evidence=[dict(id='ax-after',snapshot=view.get('snapshot','private-post'),source='browser_ax',field='selected',before=False,after=True)],
                allowance=self.allowance('consumed'))
            result=dict(**head,receipt=receipt,next_view=view)
            VALIDATORS['ActResult'].validate(result)
            self.db.execute("update slot set phase='consumed',receipt=? where phase='reserved'",(json.dumps(receipt),))
            return result

