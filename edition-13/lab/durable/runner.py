"""Service process. In the lab the host can arm a named stall over stdin, then kill the process there.

python3 -B runner.py CONFIG   where CONFIG has store, socket, grants, drivers and optional variant (tests only).
"""
import json,sys,threading
from pathlib import Path
from ledger import Busy
from link import service
import drivers
def main(conf):
    armed,release={},threading.Event()
    def hook(place,task):
        if armed.get(task)==place:
            del armed[task]
            print(json.dumps(['at',place,task]),flush=True)
            release.wait()
            release.clear()
    if conf.get('variant','guarded')=='guarded':from device import Device as kind
    else:
        from weakened import VARIANTS
        kind=VARIANTS[conf['variant']]
    try:d=kind(conf['store'],json.loads(Path(conf['grants']).read_text()),drivers.build(conf['drivers']),hook)
    except Busy:
        print(json.dumps(['busy']),flush=True)
        raise SystemExit(3)
    with service(d,conf['socket']):
        print(json.dumps(['ready',d.ledger.generation]),flush=True)
        for line in sys.stdin:
            cmd=json.loads(line)
            if cmd[0]=='arm':armed[cmd[2]]=cmd[1]
            elif cmd[0]=='go':release.set()
            print(json.dumps(['ok']),flush=True)
    d.close()
if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_text()))
