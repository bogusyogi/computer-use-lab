from review import *
with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (url,page,version):
 d=Page(url,False)
 page.evaluate("reset('original','doc19',false)")
 def boot(obj):
  g=grant(obj,'click',task='shared')
  dev=Device(tmp+'/db',dict(principals={},tasks=[g]),{'click':d})
  return dev,Script(lambda q:dev.call('alice',q),g,'a')
 dev,s=boot('original')
 s.open()
 r=s.attempt()
 print('saved',r['receipt']['allowance']['binding']['object'],page.evaluate('trace().count'))
 dev.close()
 dev,t=boot('changed')
 t.session=s.session; t.prefix='new'
 print('observe',t.observe().get('error'))
 r=t.status()
 print('status',r.get('goal'),[(a['binding']['object'],a['consumed']) for a in r['allowances']],r['receipt']['allowance']['binding']['object'])
 dev.close()
 d.lane.run(lambda:d.pw.stop(),timeout=5)
 d.lane.pool.shutdown()
print('mismatched operation',judge('A',dict(inputs=[['A','x']],commits=[['A','x']],pending=0),[['y','consumed','receiver_record','req']]))
