"""Listen to state changes during scripted AT-SPI interactions with a disposable editor."""
import json
def learn(root,groups,walk,app,role,name,call,pump):
    group=groups['APPLICATION']
    bits=[k for k in group.list_actions() if group.get_action_state_type(k) is not None
          and group.get_action_state_type(k).dup_string()=='b']
    def state():return {k:group.get_action_state(k).unpack() for k in bits}
    events=[]
    def record(g,k,v):
        if k in bits:events.append(k)
    group.connect('action-state-changed',record)
    rows=[]
    for label in ('Word Wrap','Auto Indent','Line Numbers'):
        for i in range(4):
            control,=[x for x in walk(app) if 'menu item' in role(x) and name(x)==label]
            pump()
            before=state()
            events.clear()
            ok=call(control,'Action','DoAction','(i)',0)
            pump()
            after=state()
            rows.append(dict(label=label,attempt=i,accepted=ok,events=list(events),
                             changes={k:[before[k],after[k]] for k in bits if before[k]!=after[k]}))
    learned={}
    for label in sorted(set(r['label'] for r in rows)):
        batch=[r for r in rows if r['label']==label]
        common=set.intersection(*(set(r['changes']) & set(r['events']) for r in batch))
        if len(common)==1 and all(len(r['changes'])==1 for r in batch):
            k=next(iter(common))
            if all(a['changes'][k]==b['changes'][k][::-1] for a,b in zip(batch,batch[1:])):
                learned[label]=k
    (root/'measurements.json').write_text(json.dumps(dict(summary=learned,boolean_count=len(bits),rows=rows)))

