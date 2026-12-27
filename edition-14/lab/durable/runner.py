"""Service process. In the lab the host can arm a named stall over stdin, then kill the process there.

python3 -B runner.py CONFIG   where CONFIG has store, socket, grants, drivers and optional variant (tests only).
"""
import json,sys,threading
from pathlib import Path
from ledger import Busy
from link import service
import drivers
def main(conf):
    armed,gates,out={},{},threading.Lock()
    def say(*x):
        with out:print(json.dumps(x),flush=True)
    def hook(place,task):
        if armed.get(task)==place:
            del armed[task]
            gate=gates[task]=threading.Event()
            say('at',place,task)
            gate.wait()
    if conf.get('variant','guarded')=='guarded':from device import Device as kind
    else:
        from weakened import VARIANTS
        kind=VARIANTS[conf['variant']]
    try:d=kind(conf['store'],json.loads(Path(conf['grants']).read_text()),drivers.build(conf['drivers']),hook)
    except Busy:
        say('busy')
        raise SystemExit(3)
    with service(d,conf['socket']):
        say('ready',d.ledger.generation)
        for line in sys.stdin:
            verb,*args=json.loads(line)
            if verb=='arm':armed[args[1]]=args[0]
            elif verb=='go':[gates.pop(t).set() for t in args]
            say('ok')
    d.close()
if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_text()))
