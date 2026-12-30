"""Local receiver exit boundaries and concurrent commit arbitration."""
import os,sys,tempfile,multiprocessing as mp,json
from pathlib import Path
from durable import Durable

def send(path,barrier,key,cut):
    r=Durable(path)
    barrier.wait(timeout=45)
    accepted=r.submit('r18',key,cut)
    sys.exit(0 if accepted else 1)
def run():
    ctx=mp.get_context('spawn')
    for cut in ('before','pending','committed','race'):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
            path=Path(td)/'ledger'
            d=Durable(path)
            keys=['a'*64]*2+['b'*64]*2 if cut=='race' else ['a'*64]
            gate=ctx.Barrier(len(keys))
            jobs=[ctx.Process(target=send,args=(path,gate,key,cut)) for key in keys]
            for p in jobs:p.start()
            for p in jobs:p.join()
            codes=[p.exitcode for p in jobs]
            assert sorted(codes)==([0,1,1,1] if cut=='race' else [27])
            fresh=Durable(path)
            recorded=cut in ('committed','race')
            before=fresh.log
            assert before==['r18']*recorded
            if recorded:
                owner=fresh.inspect('r18')[1]
                assert owner==keys[codes.index(0)] if cut=='race' else owner==keys[0]
                fresh.restore_view()
                assert not fresh.refresh('r17',owner)
                assert not fresh.refresh('r18','c'*64)
                assert not fresh.submit('r18',owner)
                assert not fresh.submit('r17',owner)
                assert fresh.refresh('r18',owner)==1 and not fresh.refresh('r18',owner)
            print(json.dumps(dict(cut=cut,codes=codes,before=before,after=fresh.log,visible=sorted(fresh.visible))),flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    run()
