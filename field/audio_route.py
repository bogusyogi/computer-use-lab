"""Use saved ASR outputs unchanged, with the existing stream fixture and its page log."""
import os,sys,json
from pathlib import Path
sys.path.insert(0,'journey')
from stream import CASES,trial
longer="--chain" in sys.argv
for voice in ('slt','kal'):
    words={x['source']:x['heard'] for x in map(json.loads,Path('field/additional.jsonl' if longer else 'field/speech.jsonl').read_text().splitlines()) if x['voice']==voice}
    events=[dict(kind='draft',text='go to wikipedia')]
    phrases=['go to wikipedia and search for the moon landing'] if longer else ['it is sunny today','do not archive it','go to wikipedia']
    for phrase in phrases:
        events.append(dict(kind='final',text=words[phrase]))
    # Success requires the intended navigation, irrespective of recognition quality.
    CASES[voice]=(events,['/wiki','/wiki/find?the moon landing'] if longer else ['/wiki'],0)
    row=trial(voice,os.environ['CU_CHROMIUM'])
    print(json.dumps(dict(voice=voice,expected=row['want'],actual=row['pages'],result=row['result'],
                      questions=len(row['asks'] or []),error=row['why'])),flush=True)
