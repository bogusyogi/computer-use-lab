"""Nonblocking serialization scoped to one trusted local sender and operation."""
import fcntl
import json
import os
from pathlib import Path
import select
import sys

from windows import OPS,EPOCHS,Stages,new_samples,ready,start,inspect,offline,closing,provider


class Coordinated(Stages):
    def advance(self,op,epoch,at,rollback=False):
        if op not in OPS:
            raise ValueError('unknown operation')
        # Trusted temporary lab directory, independent of the host decision and Stop path.
        with (self.root/('drain-'+op)).open('ab') as lock:
            try:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                return 'busy'
            return super().advance(op,epoch,at,rollback)


def read_char(fd):
    if not select.select([fd],[],[],12)[0]:
        raise TimeoutError('local barrier')
    return os.read(fd,1)


def exit_code(pid):
    return os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])


def trial(stage,serial,fault):
    cls=Coordinated if serial else Stages
    with start('conditional') as flow:
        ready(flow,stage)
        entered,notify=os.pipe()
        proceed,release=os.pipe()
        first=os.fork()
        if first==0:
            os.close(entered)
            os.close(release)
            def freeze(op,point):
                if point=='released':
                    os.write(notify,b'R')
                    if read_char(proceed)!=b'C':
                        os._exit(54)
                    if fault in ('first','both'):
                        os._exit(41)
            try:
                cls(flow.root,flow.arm,new_samples()).advance(stage,1,freeze)
                os._exit(0)
            except BaseException:
                os._exit(53)
        os.close(proceed)
        os.close(notify)
        try:
            if read_char(entered)!=b'R':
                raise RuntimeError('first release was not observed')
            if fault=='stop':
                for h in flow.host.values():
                    h.stop()
                with closing(provider.connect(flow.host[stage].receiver.path)) as db:
                    db.execute('UPDATE ledger SET cancelled=1')
            second=os.fork()
            if second==0:
                def another(op,point):
                    if point=='released' and fault=='both':
                        os._exit(42)
                try:
                    verdict=cls(flow.root,flow.arm,new_samples()).advance(stage,1,another)
                    os._exit(12 if verdict=='busy' else 0)
                except BaseException:
                    os._exit(52)
            b=exit_code(second)
            middle=inspect(flow)
        finally:
            os.close(entered)
            try:
                os.write(release,b'C')
            finally:
                os.close(release)
                a=exit_code(first)
        before=inspect(flow)
        resumed=cls(flow.root,flow.arm,new_samples())
        resumed.run(EPOCHS)
        resumed.run(EPOCHS)
        return dict(op=stage,serial=serial,cut=fault,exits=[a,b],during=middle,
                    before=before,after=inspect(resumed))


def generate():
    for op in OPS:
        for serial in (False,True):
            for fault in ('none','first','both','stop'):
                yield trial(op,serial,fault)


if __name__=='__main__':
    sys.addaudithook(offline)
    with Path(sys.argv[1]).open('x') as sink:
        for r in generate():
            print(json.dumps(r,separators=(',',':')),file=sink,flush=True)
