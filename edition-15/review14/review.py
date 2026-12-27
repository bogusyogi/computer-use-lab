import sys,tempfile,json,time
sys.path.insert(0,'lab/durable')
from caller import chromium,grant,Script
from device import Device
from drivers import Page
from oracle import judge
def main():
 with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (url,page,version):
  print(version,flush=True)
  d=Page(url,False)
  for case in ['normal','aria','replacement','stop','expiry','request_time']:
   page.goto("about:blank");page.set_content(open("lab/durable/receiver.html").read())
   page.evaluate("()=>{reset('item','doc19',false);window.other=0}")
   g=grant('item','click',wall=450 if case=='expiry' else 15000)
   out={'case':case}
   def hook(stage,t):
    if stage=='reserved' and case in ['expiry','request_time']:time.sleep(.65 if case=='expiry' else .28)
   dev=Device(tmp+'/'+case,dict(principals={},tasks=[g]),{'click':d},hook)
   s=Script(lambda q:dev.call('alice',q),g,'a')
   s.open()
   if case=='aria':page.evaluate("""()=>{control.setAttribute('aria-label','Different');const b=document.createElement('button');b.textContent='Different';b.setAttribute('aria-label','item');b.onclick=()=>other++;document.body.append(b)}""")
   def gap():
    if case=='replacement':d.page.evaluate("""()=>{let b=control.cloneNode(true);b.onclick=()=>other++;control.replaceWith(b)}""")
    if case=='stop':
     r=s.stop()
     out['ack']=[r['queue_blocked'],len(r['in_flight']),d.page.evaluate('trace().inputs.length')]
   d.at_click=gap
   q=s.action(s.observe())
   if case=='request_time':q['deadline_ms']=150
   start=time.monotonic()
   r=s.send(q)
   out.update(elapsed_ms=round((time.monotonic()-start)*1000),reply=r.get('error','receipt'),target=page.evaluate('trace().count'),other=page.evaluate('other'),next=s.observe().get('error','view'))
   print(json.dumps(out),flush=True)
   dev.close()
  d.lane.run(lambda:d.pw.stop(),timeout=5)
  d.lane.pool.shutdown()
if __name__=='__main__':main()
