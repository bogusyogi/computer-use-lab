"""Pass each distinct synthetic transcript once to the real service queue, including disagreement."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'journey'),str(HERE.parent/'spoken')]
from replay import simulate,offline,norm


def main(records,out):
    texts={''}
    for path in records.glob('*.jsonl'):
        for r in map(json.loads,path.read_text().splitlines()):
            if r['arm']=='paired':continue
            texts.update(norm(r[m]) for m in ('broad','grammar'))
    with out.open('x') as f:
        for text in sorted(texts):
            result=simulate(text,'current')
            assert not result['duplicate_changed'] and result['outcome'] in ('other','stop','hold')
            print(json.dumps([text,result['outcome'],int(result['asked'])],separators=(',',':')),file=f)
    print('distinct',len(texts))


if __name__=='__main__':
    sys.addaudithook(offline)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
