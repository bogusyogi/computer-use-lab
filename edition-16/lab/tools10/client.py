"""Exercise the generated tool surface through an actual stdio subprocess."""
from pathlib import Path
import subprocess,json,sys
from compiler10 import generate,inventory,SETTINGS
here=Path(__file__).resolve().parent
def exercise():
    log=[]
    with subprocess.Popen(['/usr/bin/python3','-B',str(here.parent/'native/run.py'),'--tools'],
                          text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
        def rpc(method,params={},notification=False):
            q=dict(jsonrpc='2.0',method=method,params=params)
            if not notification:q.update(id=len(log)+1)
            print(json.dumps(q),file=p.stdin,flush=True)
            if notification:return
            r=json.loads(p.stdout.readline())
            assert r['id']==q['id']
            out=r.get('result',r.get('error'))
            if 'content' in out:out=json.loads(out['content'][0]['text'])
            log.append(dict(request=q,result=out))
            return out
        def call(name,**kw):
            return rpc('tools/call',dict(name=name,arguments={'target':'scratch',**kw}))
        rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='lab-client',version='1')))
        rpc('notifications/initialized',notification=True)
        tools=rpc('tools/list')['tools']
        for spec in tools:
            key=spec['name']
            if not key.endswith('.set'):continue
            read=key[:-3]+'read'
            before=call(read)['value']
            assert call(key,value=not before)['status']=='confirmed_state'
            assert call(key,value=not before)['input_count']==0
            assert call(key,value=before)['value']==before
            assert call(read)['value']==before
            assert call(key,value=1)['code']==-32602
        save,=[t['name'] for t in tools if t['name'].startswith('lab.window.')]
        assert call(save,target='other')['code']==-32602
        assert call('lab.window.file.save-all')['code']==-32602
        assert call(save)['disk_matches']
        assert call(save)['reason']=='spent'
        p.stdin.close()
        assert p.wait(timeout=15)==0
    return log
if __name__=='__main__':
    data=json.loads((here.parent/'map/actions.json').read_text())['snapshot']
    results=exercise()
    compiled=generate(data)
    assert {x['name'] for x in results[1]['result']['tools']}==set(compiled)
    print('Tools',len(compiled),'responses',len(results))
    Path('session.json').write_text(json.dumps(dict(contracts=compiled,trace=results),indent=2))

