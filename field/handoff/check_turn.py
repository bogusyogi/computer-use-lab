"""Two fresh in-process controllers share every displayed field."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"binding"))
from turn import Origin, Turns


def schedule(cancel):
    origins = [Origin("voice","report","Window","doc",5,3)]
    former, current = Turns(), Turns()
    old = former.begin(origins,12,30)
    fresh = current.begin(origins,12,30)
    early = current.cancel(old) if cancel else current.finish(old,origins,13)
    return dict(old=early,new=current.finish(fresh,origins,13))


if __name__=="__main__":
    print(json.dumps(dict(finish=schedule(False),cancel=schedule(True)),indent=1))
