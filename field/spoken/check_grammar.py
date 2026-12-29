"""Compare the short lexical marker with actual, inert admission on each distinct segment text."""
from pathlib import Path
import sys
from check_continuous import CORRECTION, lines
from replay import offline, simulate


if __name__=='__main__':
    sys.addaudithook(offline)
    raw=Path(sys.argv[1])
    data={' '.join(r[mode].lower().split()) for f in raw.glob('*-slices.jsonl')
          for r in lines(f) for mode in ('broad','grammar')}
    assert data
    print(len(data),'observed texts, adding empty control')
    data.add('')
    matches=0
    for words in sorted(data):
        expected=simulate(words,'current')['outcome']=='other'
        assert bool(CORRECTION.fullmatch(words))==expected,words
        matches+=expected
    print(len(data),'cases including empty control,',matches,'accepted forms, zero differences')
