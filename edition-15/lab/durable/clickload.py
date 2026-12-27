"""Why does a click sometimes give up on a busy machine? python3 -B clickload.py OUTPUT COHORT RUNS [SHARD SHARDS]
Each run connects a new driver, as a new device process does, and clicks once through the real device. The exact step, the
time it took and the error text are kept. limit is the longest the click call may wait, in milliseconds.
"""
import json,platform,sys,tempfile,time
from collections import Counter
from pathlib import Path
import drivers,shards
from device import Device
from drivers import NotStarted,Page
from harness import Browser,Script,chromium,grant
LIMITS=(100,250,1000)
def main(out,cohort,runs,shard=0,shards_=1):
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-load-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version):
        host=Browser(page)
        for n in range(1,int(runs)+1):
            if n%int(shards_)!=int(shard):continue
            item=f'item-{n:05d}'
            host.reset(item,False)
            drivers.CLICK_MS=limit=LIMITS[n//int(shards_)%len(LIMITS)]
            d=Page(endpoint,False)
            r=dict(id=n,variant='guarded',limit=limit,marks={})
            zero=time.monotonic()
            def mark(k):return lambda:r['marks'].__setitem__(k,round(1000*(time.monotonic()-zero)))
            d.before_click,d.at_admit,d.at_click=mark('settled'),mark('checked'),mark('admitted')
            real=d.deliver
            def deliver(*a,**k):
                mark('deliver')()
                try:
                    x=real(*a,**k)
                    r['state']=x['state']
                    return x
                except BaseException as e:
                    r['error']=type(e).__name__
                    r['text']=str(e)[:900]
                    raise
                finally:mark('returned')()
            d.deliver=deliver
            g=grant(item,'click',wall=30000)
            dev=Device(f'{tmp}/{n}.sqlite',dict(principals={},tasks=[g]),dict(click=d))
            try:
                s=Script(lambda q:dev.call('alice',q),g,'a')
                s.open()
                act=s.action(s.observe())
                zero=time.monotonic()
                r['reply']=s.send(act).get('error','receipt')
                time.sleep(.3)
                t=host.trace()
                r.update(commits=len(t['commits']),inputs=len(t['inputs']),phases=[x[0] for x in dev.ledger.db.execute('select phase from operation')])
            except Exception as e:r['harness']=repr(e)[:300]
            finally:
                dev.close()
                try:d.lane.run(lambda:d.pw.stop(),timeout=5)
                except Exception:pass
                d.lane.pool.shutdown()
            r['result']='error' if 'harness' in r else 'clicked' if r['reply']=='receipt' and r['commits']==1 else 'gave_up' if not r['commits'] else 'unclear'
            rows.append(r)
    data=dict(cohort=cohort,browser=version,platform=platform.platform(),sources=shards.sources('clickload.py'),rows=rows)
    with Path(out).open('x') as f:json.dump(data,f)
    print(Counter((r['limit'],r['result']) for r in rows))
if __name__=='__main__':main(*sys.argv[1:])
