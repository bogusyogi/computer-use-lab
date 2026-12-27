"""Compile only the typed binding source in chapter 02. No downloaded inputs."""
from pathlib import Path
import re, json, yaml
from jsonschema import Draft202012Validator
from copy import deepcopy

def compile_schema(root):
    def blocks(chapter, kind):
        source = next(root.glob(chapter+'-*.md')).read_text(encoding='utf8')
        return re.findall(r'```'+kind+r'\n(.*?)\n```',source,re.S)
    doc = yaml.safe_load(blocks('02','yaml')[0])
    view, act, bundle, optional, detail = map(json.loads, blocks('02','json'))
    inspect, result = map(json.loads, blocks('03','json'))
    local_schema = yaml.safe_load(blocks('02','yaml')[1])
    Draft202012Validator.check_schema(local_schema)
    Draft202012Validator(local_schema).validate(detail)
    cfg = yaml.safe_load(blocks('04','yaml')[0])
    receipt=bundle['receipt']
    initial=dict(receipt['allowance'],consumed=0)
    parts=doc['$defs']
    for k in ('Envelope','Context','Versioned'):
        del parts[k]
    req=parts['Request']
    for b in req['oneOf']:
        name=b['properties']['method']['const']
        allowed=set(req['required']+b['required']+optional[name])
        b['properties'].update({key:req['properties'][key] for key in sorted(allowed) if key!='method'})
        b['additionalProperties']=False
        if name=='status':
            b['not']={'required':['operation','original_request_id']}
    Draft202012Validator.check_schema(doc)
    validator=Draft202012Validator(doc)
    base=dict(v=3,session='ws7',task='chart42')
    def call(method,n,**fields):
        return dict(base,method=method,request_id='r'+str(n),**fields)
    calls=[
      dict(v=3,method='open',request_id='r79',versions=[3],operating_profile="standard",mode='direct',placement='current',
           scope='chart42',perception=dict(profile='adaptive',ceiling='region',remote_images=False),
           planner=dict(mode='auto',priority='privacy'),disclosure=[],interaction='foreground_allowed',
           requirements=[dict(key='R2',kind='selected',object='chart42',group='Legend position',value='Right',limit=1,binding=initial['binding']),
                         dict(key='R3',kind='visible_without_clipping',object='chart42.legend',limit=0)],
           budget={'dispatches':1,'wall_ms':30000,'max_prompts':2}),
      call('observe',80,surface=view['surface'],scope=view['scope']),act,
      call('check',83,scope='chart42',predicates=[{'kind':'visible_without_clipping','object':'chart42.legend'}]),
      call('status',84,original_request_id=act['request_id']),call('stop',85)]
    def answer(i, **fields):
        return dict(base,request_id=calls[i]['request_id'],**fields)
    replies=[
      answer(0,intent_rev=3,lease_epoch=8,policy_rev='p17',planner=dict(kind='host',reason='host_controls_loop'),
        requirements=['R2','R3'],
        allowances=[initial],limits={k:calls[0][k] for k in ['operating_profile','perception','placement','disclosure','interaction','budget']},
        capabilities=[*optional,'inspect','select']),
      view,bundle,
      answer(3,results=[dict(result='satisfied',reason='observed',evidence=['ev56'])]),
      answer(4,seq=186,allowances=[receipt['allowance']],phase='settled',reservations=[],receipt=receipt,evidence=['ev55','ev56'],
        goal=dict(state='verified',satisfied=['R2','R3'],open=[],uncertain=[])),
      answer(5,lease_epoch=9,queue_blocked=True,release='released',in_flight=[])]
    for c,r in zip(calls,replies):
        assert c['request_id']==r['request_id']
    for item in calls+replies:
        validator.validate(item)
    assert all(view[k]==act[k] for k in ['session','task','surface','snapshot','intent_rev','policy_rev','lease_epoch','view_epoch'])
    assert act['op']['ref']==view['nodes'][0]['ref'] and act['op']['kind'] in view['nodes'][0]['actions']
    assert receipt['request_id']==act['request_id']
    assert receipt['requirement']==act['requirement'] and act['requirement'] in receipt['goal']['satisfied']
    assert receipt['goal']['open']==[inspect['requirement']]
    assert all(receipt['evidence'][0][key]==inspect[key] for key in ('snapshot','view_epoch'))
    assert all(inspect[k]==result['evidence'][0][k] for k in ('snapshot','view_epoch','source','subject','predicate','processor'))
    assert cfg['perception']['acquisition_ceiling']=='off' and not cfg['perception']['allow_remote_images']
    assert cfg['perception']['profile']=='strict' and cfg['limits']['max_prompts']==2
    assert inspect['v']==result['v']==3 and inspect['request_id']==result['request_id']
    assert act['policy_rev']==inspect['policy_rev']==receipt['gate']['policy_rev']==replies[0]['policy_rev']
    assert receipt['interruption']['remaining']==calls[0]['budget']['max_prompts']
    rule, = map(json.loads,blocks('05','json'))
    assert (rule['rule'],rule['revision'])==(receipt['gate']['rule'],receipt['gate']['rule_rev'])
    assert rule['scope']['verb']==act['op']['kind'] and rule['scope']['role']==view['nodes'][0]['role']
    assert rule['scope']['route']==receipt['route']['deliver'] and rule['verification']==act['expect']['kind']
    key=dict(principal='operator-1',**{k:rule['scope'][k] for k in ('app','origin','surface_kind')})
    local=dict(
        RegistryEntry=rule,
        ProfileBinding=dict(key=key,revision='p17',expires_at=1893456000,perception=calls[0]['perception']),
        SamplingGrant=dict(session='motion-session',task='motion',requirement='transition',surface='player-1',
                           policy_rev='p21',region='region-7',max_fps=12,max_frames=24,expires_at=1893456000),
        LearningHint=dict(key=key,build='5.1',provider_build='156',policy_rev='p17',qualification='qualification-7',
                          topic='read_order',trials=12,verified=11,p95_ms=84,expires_at=1893456000))
    for name,row in local.items():
        Draft202012Validator({'$defs':parts,'$ref':'#/$defs/'+name}).validate(row)
        assert not validator.is_valid(row)
    def packed(r,reason):
        return dict(bundle,receipt=r,next_view=dict(state='unavailable',reason=reason))
    def refusal(reason,decision,authority,*,unknown=False,prompt='none',state='clear',prompts=0):
        gate=dict(receipt['gate'],decision=decision,authority=authority,grant='none',prompt_kind=prompt)
        if unknown:
            for k in ['rule','rule_rev','proof']:
                del gate[k]
            gate.update(risk='unknown',certainty='partial',evidence_basis='unresolved')
        task_state='needs_input' if state!='clear' else 'running' if decision=='investigate' else 'blocked'
        r=dict(receipt,dispatch='not_sent',effect='none_seen',expect='unknown',reason=reason,allowance=initial,
               gate=gate,interruption=dict(prompts=prompts,remaining=2-prompts,state=state),
               goal=dict(state=task_state,open=['R2','R3'],satisfied=[],uncertain=[]),
               next={'ask':'ask','investigate':'observe'}.get(decision,'stop'),evidence=[])
        return packed(r,'operator_control' if prompt!='none' else 'denied' if decision=='deny' else 'stopped' if decision=='hold' else 'provider_failure')
    alternatives=[
        refusal('more_evidence','investigate','undetermined',unknown=True),
        refusal('out_of_scope','deny','denied'),
        refusal('approval_required','ask','approval_required',prompt='approval',prompts=1,state='prompted'),
        refusal('choose_object','ask','undetermined',unknown=True,prompt='clarification',prompts=1,state='prompted'),
        refusal('insufficient_proof','hand_over','undetermined',unknown=True,prompt='takeover',prompts=1,state='takeover'),
        refusal('budget_hold','hold','approval_required',prompts=2,state='budget_hold')]
    for item in alternatives:
        validator.validate(item)
    cold=deepcopy(bundle)
    cg=cold['receipt']['gate']
    del cg['rule'],cg['rule_rev']
    cg.update(evidence_basis='conventional',certainty='supported',proof=['context51','prior52','verification53'])
    validator.validate(cold)
    send=dict(key='R7',kind='delivered',object='draft19',limit=1,
        binding=dict(account='work',object='draft19',revision='rev4',verb='send',
                     destination=dict(kind='recipient_set',id='recipients11'),
                     payload=dict(kind='sealed',id='body-and-attachments-17',revision='p3')))
    validator.validate(dict(calls[0],requirements=[send]))
    invalid=[]
    for k in ('requirement','intent_rev','policy_rev','lease_epoch','snapshot','expect'):
        bad=deepcopy(act)
        del bad[k]
        invalid.append(bad)
    invalid += [dict(act,op={'kind':'select','ref':'x','point':[1,1]}),dict(act,op={'kind':'script'}),
        dict(act,deadline_ms=-1),dict(calls[-1],op=act['op']),dict(calls[-2],operation='duplicate'),
        dict(receipt,evidence=[]),dict(receipt,dispatch='unknown'),dict(receipt,next='finish'),
        dict(receipt,goal=dict(receipt['goal'],state='verified'))]
    bad=deepcopy(view)
    bad['nodes'][0]['name']={'state':'absent'}
    invalid.append(bad)
    bad=deepcopy(view)
    bad['nodes'][0]['selected']={'state':'unknown'}
    invalid.append(bad)
    pending=dict(receipt,dispatch='unknown',effect='unclear',expect='unknown',next='reconcile',
        reason='lost_reply',evidence=[],goal=dict(state='reconciling',open=['R2','R3'],satisfied=[],uncertain=['op317']))
    pending['allowance']=dict(initial,reserved=1,pending=[pending['operation']])
    uncertain=packed(pending,'pending')
    recovery=dict(deadline=packed(receipt,'deadline'),replay=packed(receipt,'replay'),
        pending=uncertain,pending_status=answer(4,seq=185,phase='reconciling',
        reservations=[pending['operation']],allowances=[pending['allowance']],receipt=pending,goal=pending['goal']),
        settled_status=dict(replies[4],receipt=pending))
    for item in recovery.values():
        validator.validate(item)
    invalid.extend([dict(receipt,dispatch='not_sent'),dict(pending,effect='confirmed'),
        dict(replies[5],queue_blocked=False),dict(replies[3],results=[]),
        dict(replies[3],results=[dict(result='satisfied',reason='none',evidence=[])])])
    def linked(r):
        return (r['dispatch']!='unknown' or r['operation'] in r['goal']['uncertain']) and not (
            set(r['goal']['open']) & set(r['goal']['satisfied']))
    assert linked(pending) and linked(receipt)
    assert not linked(dict(pending,goal=dict(pending['goal'],uncertain=['unrelated'])))
    assert not linked(dict(receipt,goal=dict(receipt['goal'],open=['R2'])))
    invalid.extend([dict(act,v=2),dict(act,v=1),dict(calls[0],versions=[1]),dict(calls[0],capture='region'),
        dict(calls[0],budget=dict(calls[0]['budget'],max_prompts=-1)),
        dict(calls[0],perception=dict(calls[0]['perception'],profile='strict')),
        dict(receipt,gate=dict(receipt['gate'],certainty='partial')),
        dict(receipt,gate=dict(receipt['gate'],authority='denied')),
        dict(receipt,gate=dict(receipt['gate'],risk=2)),
        dict(receipt,route=dict(receipt['route'],interaction='background_only')),
        dict(receipt,route=dict(receipt['route'],deliver='foreground')),
        dict(receipt,route=dict(receipt['route'],impact_known=False)),
        dict(receipt,interruption=alternatives[-1]['receipt']['interruption']),
        dict(act,grant='step'),dict(act,registry=rule),dict(act,hint=local['LearningHint'])])
    # Validate malformed receipt variants inside their real v3 envelope.
    invalid=[dict(bundle,receipt=b) if 'dispatch' in b else b for b in invalid]
    invalid.extend([receipt,dict(bundle,next_view=None),dict(uncertain,next_view=bundle['next_view']),
        dict(bundle,next_view={'state':'unavailable'}),dict(replies[4],allowances=[dict(initial,reserved=1)]),
        dict(calls[0],operating_profile='isolated'),dict(calls[0],requirements=[dict(send,limit=0)]),
        dict(calls[0],requirements=[dict(send,binding=dict(send['binding'],destination={'kind':'none'}))]),
        dict(calls[0],requirements=[dict(send,binding=dict(send['binding'],payload={'kind':'none'}))])])
    for msg,keys in [(bundle,['receipt','next_view']), (act,['allowance_id']),
                     (replies[4],['allowances']), (replies[0],['allowances'])]:
        for key in keys:
            invalid.append({k:v for k,v in msg.items() if k!=key})
    invalid.append(detail)
    for bad in invalid:
        if validator.is_valid(bad):
            raise ValueError('Incorrectly accepted invalid example '+str(bad))
    print('Protocol 3, six request/reply pairs, decision alternatives, device records and identity checks passed. Rejected',len(invalid),'invalid messages.')
    dest=root/'examples'
    dest.mkdir(exist_ok=True)
    for name,data in [('Core.schema',doc),('Requests',calls),('Replies',replies),('Uncertain',uncertain),('Recovery',recovery),('ColdAction',cold),('Send',send),
                      ('DeviceRecords',local),('Decisions',alternatives),
                      ('DriverDetail.schema',local_schema),('DriverDetail',detail)]:
        (dest/(name+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

if __name__=='__main__':
    compile_schema(Path(__file__).resolve().parents[1])
