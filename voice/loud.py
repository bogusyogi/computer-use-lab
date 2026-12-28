"""Control front end: any sound counts as stop. python3 loud.py WAV

It shows what the link itself costs, and what happens to words that should not stop anything. The contract every front end keeps:
print {"kind":"ready"} once loaded, wait for one line on stdin, take the audio at real-time speed, print one JSON line per event.
"""
import json,sys,time,wave
import numpy as np
say=lambda **k:print(json.dumps(k),flush=True)
with wave.open(sys.argv[1]) as w:x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
say(kind='ready');sys.stdin.readline()
t=time.perf_counter();run=0;done=False
for i in range(len(x)//320):
    time.sleep(max(0,t+(i+1)*.02-time.perf_counter()))
    run=run+1 if np.sqrt((x[i*320:(i+1)*320]**2).mean())>.01 else 0
    if run==3 and not done:
        done=True
        say(kind='stop',audio_ms=(i+1)*20,wall_ms=round(1000*(time.perf_counter()-t)),text='',final=False)
