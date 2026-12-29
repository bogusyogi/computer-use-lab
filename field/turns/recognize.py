"""Generate each clip once, feed identical PCM to the two offline decoding paths."""
import hashlib,json,os,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).parent
plan=json.loads((here/'plan.json').read_text())
model=os.environ.get('ASR_DATA','field/audio/pocketsphinx/model/en-us')
def ff(args,data=None):
    return subprocess.check_output(['ffmpeg','-loglevel','error','-threads','1',*args],input=data,timeout=90)
def run(pair):
    sentence,voice=pair
    pcm=ff(['-f','lavfi','-i',f"flite=text='{sentence}':voice={voice}",'-ar','16000','-ac','1','-f','s16le','-'])
    row=dict(text=sentence,voice=voice,pcm_sha256=hashlib.sha256(pcm).hexdigest())
    for key,prefix in [('original',''),('slow','atempo=0.94,')]:
        af=prefix+f'apad=pad_dur=1.5,asr=hmm={model}/en-us:dict={model}/cmudict-en-us.dict:lm={model}/en-us.lm.bin,ametadata=mode=print:file=-'
        start=time.monotonic()
        data=ff(['-f','s16le','-ar','16000','-ac','1','-i','pipe:0','-af',af,'-f','null','-'],pcm)
        row[key]=' '.join(x.split('=',1)[1] for x in data.decode().splitlines() if x.startswith('lavfi.asr.text='))
        row[key+'_ms']=round((time.monotonic()-start)*1000)
    return row
with ThreadPoolExecutor(2) as pool:
    for row in pool.map(run,[(text,v) for text,_ in [plan['development'],*plan['heldout']] for v in plan['voices']]):
        print(json.dumps(row),flush=True)
