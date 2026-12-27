"""Compile a live Gio snapshot into an inventory and a strict lab-only tool projection."""
import json
from collections import Counter

SETTINGS=('preferences.view.word-wrap','preferences.view.auto-indent','preferences.view.show-line-numbers')
SAVE='file.save'
def inventory(snapshot):
    records=[]
    for group,items in snapshot.items():
        for x in items:
            key=group+'.'+x['action']
            records.append(dict(key=key,group=group,verb=x['action'],parameter=x['parameter'],
                                state=x['state'],initially_enabled=x['enabled'],source='Gio.DBusActionGroup'))
    return records

def generate(snapshot):
    rows=inventory(snapshot)
    count=Counter(x['key'] for x in rows)
    tools={}
    for r in rows:
        setting=r['group']=='APPLICATION' and r['verb'] in SETTINGS and r['state']=='b'
        save=r['group']=='WINDOW' and r['verb']==SAVE and r['state']=='i'
        if count[r['key']]!=1 or r['parameter'] is not None or not (setting or save):continue
        for op in (('read','set') if setting else ('save',)):
            key='lab.'+r['key'].lower()+('' if save else '.'+op)
            fields={'target':{'type':'string','enum':['scratch']}}
            if op=='set':fields['value']={'type':'boolean'}
            schema=dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
            check='file bytes and Save availability' if save else 'provider state'
            public=dict(name=key,inputSchema=schema,description=f'{op} {r["verb"]} in the disposable lab. Check {check}.')
            tools[key]=dict(tool=public,source=r,op=op,scope='current private editor only',
                       precondition='one launch, one file, live contract match',verification=check,
                       effects={'read':'observation','set':'in-memory preference','save':'one scratch file'}[op])
    return tools

def allowed(record,args):
    schema=record['tool']['inputSchema']
    return (type(args) is dict and set(args)==set(schema['required']) and args['target']=='scratch'
            and ('value' not in args or type(args['value']) is bool))

def serve(invoke,records):
    """Minimal JSON-lines MCP tools subset. Only a private disposable worker calls this."""
    import sys
    phase=0
    for line in sys.stdin:
        try:m=json.loads(line)
        except ValueError: m=None
        valid=type(m) is dict and m.get('jsonrpc')=='2.0' and type(m.get('method')) is str
        msg=m if valid else {}
        res={'jsonrpc':'2.0','id':msg.get('id')}
        method=msg.get('method')
        params=msg.get('params',{})
        if valid and 'id' not in msg:
            if method=='notifications/initialized' and phase==1:phase=2
            continue
        if not valid or type(params) is not dict or type(res['id']) not in (int,str):
            res.update(id=None,error=dict(code=-32600,message='Invalid request'))
        elif method=='initialize' and phase==0:
            phase=1
            res['result']=dict(protocolVersion='2025-06-18',capabilities={'tools':{}},
                               serverInfo=dict(name='isolated-editor-lab',version='10.0'))
        elif method=='ping':res['result']={}
        elif phase!=2:res['error']=dict(code=-32002,message='Initialize first')
        elif method=='tools/list':
            res['result']=dict(tools=[x['tool'] for x in records.values()])
        elif method=='tools/call':
            key=params.get('name')
            r=records.get(key) if isinstance(key,str) else None
            if not r or not allowed(r,params.get('arguments')):
                res['error']=dict(code=-32602,message='Tool or arguments outside this projection')
            else:
                state=invoke(r,params['arguments'])
                res['result']=dict(isError=state['status'] in ('blocked','uncertain'),
                          content=[dict(type='text',text=json.dumps(state))])
        else:res['error']=dict(code=-32601,message='Unknown method')
        print('LAB_RPC '+json.dumps(res),flush=True)

