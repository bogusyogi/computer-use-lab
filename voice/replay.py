"""python3 replay.py EVENTS_DIR WAV: gives back what a front end heard, at the moment it said so.

EVENTS_DIR/<clip id>.jsonl was recorded elsewhere at real-time speed. wall_ms counts from the start of the audio. So the hearing
delay is the recorded one, and it does not include any slowdown from sharing one machine with the job.
"""
import json,sys,time
from pathlib import Path
rows=[json.loads(l) for l in (Path(sys.argv[1])/(Path(sys.argv[2]).stem+'.jsonl')).read_text().splitlines() if l.strip()]
print('{"kind":"ready"}',flush=True);sys.stdin.readline();t=time.perf_counter()
for r in sorted((r for r in rows if r['kind']!='ready'),key=lambda r:r['wall_ms']):
    time.sleep(max(0,t+r['wall_ms']/1000-time.perf_counter()));print(json.dumps(r),flush=True)
