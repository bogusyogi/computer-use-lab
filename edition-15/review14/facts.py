from review import *
with tempfile.TemporaryDirectory(dir='.',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (url,page,version):
 d=Page(url,True)
 for i,kind in enumerate(['fits','unsupported_predicate']):
  page.evaluate("reset('chart1','doc19',false)")
  p=dict(kind=kind,object='chart1')
  g=grant('chart1','keyed',verb='select',checks=[dict(key='R2',limit=0,**p)])
  dev=Device(tmp+'/db'+str(i),dict(principals={},tasks=[g]),{'keyed':d})
  s=Script(lambda q:dev.call('alice',q),g,'a')
  s.open()
  print('write',s.attempt()['receipt']['goal'])
  print('fully clipped',page.evaluate("""()=>{const k=document.querySelector('#key');k.style.top='90px';return k.getBoundingClientRect().top>document.querySelector('#plot').getBoundingClientRect().bottom}"""))
  print(kind,s.send(dict(s.base('check'),scope='chart1',predicates=[p]))['results'],s.status()['goal'])
  dev.close()
 d.lane.run(lambda:d.pw.stop(),timeout=5)
 d.lane.pool.shutdown()
