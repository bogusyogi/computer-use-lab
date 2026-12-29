"""Offline synthesized audio, no microphone. Use PocketSphinx 5.0.4 English data."""
import subprocess,json,os,sys
from pathlib import Path
model=os.environ.get('ASR_DATA','field/audio/pocketsphinx/model/en-us')
for voice in ['slt','kal']:
    for words in (['yes please','stop the job','be quiet','go to wikipedia and search for the moon landing'] if '--additional' in sys.argv else ['no the other one','the first one','yes archive the finance one','cancel that','stop talking','what is happening','do not archive it','no the','it is sunny today','go to wikipedia']):
        filters=f"aresample=16000,apad=pad_dur=1.5,asr=hmm={model}/en-us:dict={model}/cmudict-en-us.dict:lm={model}/en-us.lm.bin,ametadata=mode=print:file=-"
        result=subprocess.check_output(['ffmpeg','-loglevel','error','-f','lavfi','-i',f"flite=text='{words}':voice={voice}",'-af',filters,'-f','null','-'],text=True)
        print(json.dumps(dict(voice=voice,source=words,heard=' '.join(x.split('=',1)[1] for x in result.splitlines() if x.startswith('lavfi.asr.text=')))),flush=True)
