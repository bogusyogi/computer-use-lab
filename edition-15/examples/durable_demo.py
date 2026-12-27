"""Watch the durable device survive a restart. Offline, in memory, no browser. Needs jsonschema.

python3 -B examples/durable_demo.py
"""
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab/durable'))
import attention
from device import Device
from harness import Script,grant,token_hash
class Receiver:
    """Counts every write. The first one is accepted and then goes quiet, as a frozen application would."""
    source,rule,rule_rev,op,deliver_kind,impacts='demo','demo.count','1','invoke','typed',[]
    count,answers=0,False
    def observe(self,g):return dict(subject=['item'],instance='one',done=False,value=self.count,node=dict(role='button'))
    def deliver(self,op,g,before,timeout,allowed=None):
        self.count+=1
        return self.outcome(op,g,before,False)
    def outcome(self,op,g,before,cancel):
        return dict(state='applied',basis='receiver_record',evidence={}) if self.answers else dict(state='unknown',basis='no_authoritative_absence',evidence={})
def main():
    with tempfile.TemporaryDirectory() as folder:
        store,receiver,task=folder+'/store.sqlite',Receiver(),grant('item','demo')
        def boot():return Device(store,dict(principals=dict(alice=token_hash('demo')),tasks=[task]),dict(demo=receiver))
        def caller(d,name):
            s=Script(lambda q:d.call('alice',q),task,name)
            s.open()
            return s
        d=boot()
        print('1. first request      ',caller(d,'a').attempt()['error'])
        d.close()
        d=boot()
        print('2. after a restart    ',caller(d,'b').attempt()['error'],'· writes so far',receiver.count)
        while (need:=attention.held(store))[0]['basis']=='not_checked':pass
        print('3. operator sees      ',need[0]['intervention'],'·',need[0]['instruction'])
        receiver.answers=True
        s=caller(d,'c')
        while s.status()['goal']['state']!='verified':pass
        print('4. receiver answers   ',s.status()['goal']['state'],'· writes in total',receiver.count)
        d.close()
        assert receiver.count==1
if __name__=='__main__':main()
