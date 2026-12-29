"""Offline tag-free callers, typed tags and refusal to infer unobserved aliases."""
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'requests'),str(ROOT/'field/pointing')]
MODES=('rules','relations','trigram','wink','provider',
       'trust.one','pending.one','read.one','trust.critical','pending.critical','read.critical')


class OffsetReader:
    """Offsets into an existing read-only JSON. No upfront knowledge of task vocabulary."""
    def __init__(self,path):
        import mmap
        from retrieve import DIGEST,unit
        self.unit=unit
        self.source=Path(path).open('rb')
        if file_digest(self.source,'sha256').hexdigest()!=DIGEST:
            raise ValueError('different vector bytes')
        self.loaded={}
        self.searched=set()
        with mmap.mmap(self.source.fileno(),0,access=mmap.ACCESS_READ) as data:
            start=data.find(b'"vectors":{')
            if start<0:
                raise ValueError('unrecognized source')
            self.offset={m[1].decode():m.span(2) for m in
                         re.compile(rb'"([a-z0-9]+)":(\[[^\]]+\])').finditer(data,start)}

    def __contains__(self,w):
        self.searched.add(w)
        return w in self.offset

    def __getitem__(self,w):
        if w not in self.loaded:
            lo,hi=self.offset[w]
            self.source.seek(lo)
            v=self.unit(json.loads(self.source.read(hi-lo))[:100])
            assert len(v)==100
            self.loaded[w]=v
        return self.loaded[w]

    def metrics(self):
        return dict(indexed=len(self.offset),tested=len(self.searched),
                    indexed_tests=sum(w in self.offset for w in self.searched),hydrated=len(self.loaded))

    def close(self):
        self.source.close()


def display(name):
    return name.replace('-',' ')


def preview(request):
    return dict(screen=[dict(n=i,kind='image',colour='grey',text=display(key),
                             x=i*111,y=12,w=104,h=75) for i,key in enumerate(request['items'],1)],
                said=request['query'],before=[],undo=True)


def observation(task,mask,tags):
    # Roles and names are still available on the one card whose tags could not be read.
    return tuple((display(k),None if i==mask else tags[k]) for i,k in enumerate(task['items'],1))


def lookup(term,view,method,read_more):
    found=[]
    gaps=[]
    for i,(title,aliases) in enumerate(view,1):
        if title==term or (aliases is not None and term in aliases):
            found.append(i)
        elif aliases is None:
            gaps.append(i)
    if len(found)>=2:
        return 'ask',0
    if gaps and method=='pending':
        return 'unknown',0
    n=0
    if gaps and method=='read':
        if len(gaps)!=1:
            return 'unknown',0
        missing=gaps[0]
        aliases=read_more(missing)
        n+=1
        if aliases is None:
            return 'unknown',n
        if term in aliases:
            found.append(missing)
    result='ask' if len(found)>1 else found[0] if found else 'absent'
    return result,n


class Client:
    def __init__(self,mode,path):
        if mode not in MODES:
            raise ValueError('unknown route')
        self.mode=mode
        self.vectors=None
        if mode in MODES[:4]:
            from point import code
            self.base=code
            if mode=='relations':
                from relations import refine
                self.refine=refine
            if mode in ('trigram','wink'):
                from retrieve import ranked,predict
                self.ranked=ranked
                self.predict=predict
            if mode=='wink':
                self.vectors=OffsetReader(path)
        else:
            self.tags={k:tuple(' '.join(v.casefold().split()) for v in vals)
                       for k,vals in json.loads((HERE/'tags.json').read_text()).items()}

    def choose(self,raw):
        if self.mode not in MODES[:4]:
            method,_,suffix=self.mode.partition('.')
            view=observation(raw,raw['masks'].get(suffix),self.tags)
            return lookup(raw['query'],view,method,lambda i:self.tags[raw['items'][i-1]])
        task=preview(raw)
        pick,reason=self.base(task)
        if self.mode=='relations':
            pick=self.refine(task,pick)[0]
        if self.mode in ('trigram','wink'):
            pick=self.predict(pick,self.ranked(task,reason,self.vectors),
                              (.50,.30) if self.mode=='trigram' else (.70,.25))
        if pick!='ask' and (type(pick) is not int or not 1<=pick<=len(raw['items'])):
            pick='invalid'
        return pick,0


def probes(path):
    from retrieve import vectors
    material=[preview({'query':'symphony','items':['valley','parcel','cinnamon','yesterday','qzxzxq']})]
    old,info=vectors(path,material)
    new=OffsetReader(path)
    try:
        assert len(old)>=3
        assert all(w in new and new[w]==v for w,v in old.items())
        assert 'qzxzxq' not in new
        print('known word parity',len(old),'missing word held')
    finally:
        new.close()
    view=(('alpine',('peak',)),('station',None))
    assert lookup('peak',view,'pending',None)==('unknown',0)
    assert lookup('peak',view,'read',lambda i:None)==('unknown',1)
    assert lookup('peak',view,'read',lambda i:['peak'])==('ask',1)
    assert lookup('station',view,'pending',None)==(2,0)
    assert lookup('peak',view,'trust',None)==(1,0)
    assert lookup('canyon',view,'read',lambda i:['peak'])==('absent',1)
    print('6 scope controls passed')


if __name__=='__main__':
    probes(Path(sys.argv[1]))
