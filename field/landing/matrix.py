"""Synthetic spoken previews and interventions. No browser, audio or model import."""
import hashlib
import json
from pathlib import Path
import random

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
INPUT=ROOT/'field/spoken'
RAW=INPUT/'raw'
PHASES='normal sibling-active sibling-offered reordered redirected closed history owner-replaced before-back claim-back during-back after-back claim-click after-click deadline-queued deadline-click'.split()
VOICES=('awb','kal','rms','slt')
LANG=('typed','broad','grammar','agreement')
SEED=120530
PHRASES={k:(intent,words) for k,intent,words in (line.split('\t') for line in (INPUT/'scripts.tsv').read_text().splitlines())}


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def tasks(panel):
    out=[]
    if panel=='tabs':
        for phase in PHASES:
            for pick in (1,2):
                for policy in ('queue','release'):
                    out.append(dict(uid=f'{phase}-{pick}-{policy}',phase=phase,pick=pick,policy=policy,
                                    words=PHRASES['a02'][1],intent='other',arm='typed'))
    elif panel=='pilot':
        for pick,word in [(1,'the other one'),(2,'leave the first one open')]:
            out.append(dict(uid='practice'+str(pick),phase='normal',pick=pick,policy='queue',
                            words=word,intent='other' if pick==1 else 'hold',arm='typed'))
    elif panel in ('finals','audio'):
        for voice in VOICES:
            data=lines(RAW/(voice+'.jsonl'))
            assert [r['id'] for r in data]==list(PHRASES)
            for row in data:
                k=row['id']
                kind,typed=PHRASES[k]
                broad,grammar=(' '.join(row[m]['text'].lower().split()) for m in ('broad','grammar'))
                texts=dict(typed=typed,broad=broad,grammar=grammar,agreement=broad if broad==grammar else '')
                for arm in LANG:
                    if panel=='audio' and (arm!='grammar' or k not in ('a02','n05','n22','k01')):continue
                    out.append(dict(uid=f'{voice}-{k}-{arm}',phase='normal',pick=1,policy='queue',
                                    words=texts[arm],intent=kind,arm=arm,source=k,voice=voice,pcm=row['pcm']))
    else:raise ValueError(panel)
    assert len(out)==len({r['uid'] for r in out})=={'tabs':64,'finals':592,'pilot':2,'audio':16}[panel]
    random.Random(SEED).shuffle(out)
    return out


def digest(words):
    return hashlib.sha256(words.encode()).hexdigest()


if __name__=='__main__':
    for name in ('tabs','finals','audio'):
        print(name,len(tasks(name)),digest(json.dumps(tasks(name),sort_keys=True)))
