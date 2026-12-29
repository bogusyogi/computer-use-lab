"""Only change the predeclared spoken follow-up schedule, never the listener or provider."""
import json
from pathlib import Path
import sys
from chain_runner import run,VOICES
from score_chains import recount

ARMS=('spoken','host')
SCHEDULE=[('extra_'+key,'ordinary','y04',key,'both' if key=='a01' else 'none')
          for key in ['a01']+[f'b{i:02}' for i in range(6,16)]]


if __name__=='__main__':
    if not __debug__:raise ValueError('use assertions')
    p=Path(sys.argv[1])
    if sys.argv[2:]==['--check']:print(json.dumps(recount(p,SCHEDULE,ARMS),indent=1,sort_keys=True))
    else:run(p,VOICES,ARMS,SCHEDULE)
