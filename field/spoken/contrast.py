"""Matched artificial speech. No device input or network."""
from functools import cache
import random, array, json, sys
from decode import VOICES, offline_library, render, digest, decoding
cases = [
 ('other','no the other one please'),
 ('other','i meant the second one please'),
 ('other','no i mean the other result'),
 ('ask','that one'),
 ('ask','no the'),
 ('hold','the other one was blue'),
 ('hold','the second one is missing'),
 ('hold','do not open the other one')]
@cache
def sound(words,v):
    return array.array('h',render(words,v))

def tracks(v,words):
    x=sound(words,v)
    y=sound('the other one',VOICES[(VOICES.index(v)+1)%4])
    rng=random.Random(412)
    yield 'clean',x
    yield 'noise', [n+rng.randint(-900,900) for n in x]
    yield 'overlap', [n+(y[i]//2 if i<len(y) else 0) for i,n in enumerate(x)]
    yield 'cut',x[:len(x)//2]

if __name__=='__main__':
    v=sys.argv[1]
    with offline_library() as ps:
        for i,(goal,words) in enumerate(cases):
            for condition,x in tracks(v,words):
                pcm=array.array('h',(max(-32768,min(n,32767)) for n in x)).tobytes()
                print(json.dumps(dict(voice=v,case=i,condition=condition,sha=digest(pcm),
                    grammar=decoding(ps,pcm,True),broad=decoding(ps,pcm,False))),flush=True)
