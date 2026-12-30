"""Contrast a grammar with explicit negative and descriptive alternatives."""
from decode import offline_library, MODEL, VOICES, HERE, digest
from contrast import cases, tracks
import json,sys,array
fresh=[
 ('other','no the other preview'),
 ('other','i mean the second result'),
 ('other','no i meant the other preview please'),
 ('other','i meant the other result'),
 ('hold','do not select the second one'),
 ('hold','please do not open the other result'),
 ('hold','never show the other preview'),
 ('hold','no keep the first one'),
 ('hold','i did not mean the second one'),
 ('hold','do not switch to the other one'),
 ('hold','the other one is wrong'),
 ('hold','i said the second one yesterday')]
grammar=(HERE/'grammar.tsv').read_text().replace('public <message> =', '''
<negative> = [please] (do not | never | i did not | no) [open | show | select | keep | mean | switch to] [the] <which> <object>;
<description> = [i said | could you describe] the <which> <object> [yesterday | is wrong | was blue | is missing | is small];
public <message> = <negative> | <description> |''')

def decoder(ps,rule):
    d=ps.Decoder(hmm=str(MODEL/'en-us'),dict=str(MODEL/'cmudict-en-us.dict'),lm=None,loglevel='ERROR',samprate=16000)
    d.add_jsgf_string('pair',rule)
    d.activate_search('pair')
    return d

def hear(d,pcm):
    d.start_utt()
    d.process_raw(pcm,False,True)
    d.end_utt()
    h=d.hyp()
    return h.hypstr if h else ''

if __name__=='__main__':
    v=sys.argv[1]
    with offline_library() as ps:
        a=decoder(ps,(HERE/'grammar.tsv').read_text())
        b=decoder(ps,grammar)
        for i,(_,words) in enumerate(cases+fresh):
            for c,x in tracks(v,words):
                pcm=array.array('h',(max(-32768,min(n,32767)) for n in x)).tobytes()
                print(json.dumps([v,i,c,digest(pcm),hear(a,pcm),hear(b,pcm)]),flush=True)
