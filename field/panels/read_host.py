"""Read one job, over stdin only. No adapter, network or command router."""
from pathlib import Path
import json
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'journey'),str(HERE.parent/'allowance')]
from service import Service
from validate_views import valid
from report_feed import ReportFeed


def offline(event,args):
    if event.startswith(('socket.','subprocess.','os.system','urllib.')):
        raise RuntimeError('local observations only')


if __name__=='__main__':
    sys.addaudithook(offline)
    feed=ReportFeed(Service(sys.argv[1]),sys.argv[2],valid)
    for line in sys.stdin:
        if json.loads(line)!={'call':'view','job':sys.argv[2]}:raise ValueError('read only')
        t=perf_counter_ns()
        r=feed.read()
        print(json.dumps([r,perf_counter_ns()-t],separators=(',',':'),allow_nan=False),flush=True)
