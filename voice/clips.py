"""python3 clips.py SPEECH_COMMANDS_DIR OUT PER_WORD: real people saying one word, after two seconds of quiet.

Source: Google Speech Commands v0.02 test set (CC BY 4.0). One clip per speaker and word, chosen by file name order.
The onset is the first 20 ms frame above a tenth of the clip's loudest frame. It is a label for timing, not a detector.
"""
import json,sys,wave
from pathlib import Path
import numpy as np
RATE=16000
WORDS=dict(stop='stop',go='other',yes='other',no='other',right='other',up='other')
def read(p):
    with wave.open(str(p)) as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(RATE,1,2),p
        return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
def main(src,out,n):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);rows=[];rng=np.random.default_rng(7)
    for word,kind in WORDS.items():
        seen=set();count=int(n) if kind=='stop' else max(1,int(n)//5)
        for p in sorted((Path(src)/word).glob('*.wav')):
            who=p.name.split('_')[0]
            if who in seen:continue
            x=read(p);f=np.sqrt((x[:len(x)//320*320].reshape(-1,320)**2).mean(1)+1e-12)
            if f.max()<.02:continue   # Too quiet to label by loudness.
            seen.add(who);on=int(np.argmax(f>f.max()/10))*20
            quiet=lambda s:rng.normal(0,.0005,int(RATE*s)).astype(np.float32)
            y=np.concatenate([quiet(2),x,quiet(3)]);name=f'{word}-{len(seen):02d}'
            with wave.open(str(out/f'{name}.wav'),'wb') as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes((np.clip(y,-1,1)*32767).astype(np.int16).tobytes())
            rows.append(dict(id=name,word=word,kind=kind,onset_ms=2000+on,speaker=who))
            if len(seen)==count:break
        assert len(seen)==count,(word,len(seen))
    (out/'clips.txt').write_text(''.join(f"{r['id']} {r['kind']} {r['onset_ms']}\n" for r in rows))
    (out/'clips.json').write_text(json.dumps(rows));print(len(rows),'clips')
if __name__=='__main__':main(*sys.argv[1:])
