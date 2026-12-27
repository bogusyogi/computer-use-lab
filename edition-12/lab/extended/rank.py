"""Cross-app language benchmark. No action interface. See precommit.md and README.md."""
from pathlib import Path
import re,unicodedata,sys,json,hashlib,gettext,subprocess as sp
from collections import Counter,defaultdict
import xml.etree.ElementTree as ET
import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
import time,warnings
from sklearn.exceptions import ConvergenceWarning
HERE=Path(__file__).parent.resolve()
GOALS=json.loads((HERE/'vocabulary.json').read_text())
SYSTEM=Path('/usr/share/locale')
RESERVED=('mousepad','kate','featherpad','geany','pluma','ktexteditor','libpluma','gtk30','gtksource','kconfigwidgets','kxmlgui','kwidgetsaddons')
HOLD={'ja_JP','pl_PL'}
def norm(s):
    text=unicodedata.normalize('NFKC',s).casefold()
    text=re.sub(r'\(\s*&?[a-z]\s*\)','',text)
    return ' '.join(text.replace('_','').replace('&','').split()).strip().rstrip('.').strip()
def langkey(loc):return loc if loc in ('zh_CN','pt_BR') else loc.split('_')[0]
def load(p):
    if p.suffix=='.mo':
        with p.open('rb') as f:
            table=gettext.GNUTranslations(f)._catalog
        for k,v in table.items():
            if isinstance(k,str) and k:yield k.rsplit('\x04',1)[-1],v
    else:
        text=sp.check_output(['/usr/lib/qt5/bin/lconvert','-i',str(p),'-of','ts','-o','-'])
        for m in ET.fromstring(text).iter('message'):
            yield m.findtext('source',''),m.findtext('translation','')
def catalogs(roots,langs):
    # Keep class features only. The target translations never enter vectorizer.fit.
    paired=set()
    signs={}
    unread=[]
    other=defaultdict(set)
    app=defaultdict(set)
    def take(p,scope,language,apps):
        if not p.exists():return
        ident='/'.join([scope,language,p.name])
        signs[ident]=hashlib.sha256(p.read_bytes()).hexdigest()
        try:
            for k,v in load(p):
                if not v or len(k)>42 or len(v)>72:continue
                goal=norm(k)
                if goal not in GOALS:continue
                val=norm(v)
                if not val:continue
                if apps:
                    for a in apps:app[(a,language,val)].add(goal)
                elif language not in HOLD:
                    other[(language,val)].add(goal)
                    paired.add((language,val,goal))
        except Exception as e:unread.append([ident,type(e).__name__])
    for lang in sorted(langs):
        k=langkey(lang)
        direct=SYSTEM/k/'LC_MESSAGES'
        if lang not in HOLD:
            for p in sorted(direct.glob('*.mo')):
                if not p.stem.startswith(RESERVED):take(p,'other',lang,())
        for domain in ('mousepad','gtk30','gtksourceview-4'):
            take(direct/(domain+'.mo'),'gtk',lang,['mousepad'] if domain=='mousepad' else ['mousepad','pluma','geany'])
        for d in ('kconfigwidgets6','kxmlgui6','kwidgetsaddons6_qt'):
            take(direct/(d+('.qm' if d.endswith('_qt') else '.mo')),'kde',lang,['kate'])
        for prefix,domain,a in [(roots[0],'geany','geany'),(roots[1],'pluma','pluma'),(roots[1],'kate','kate'),(roots[1],'ktexteditor6','kate')]:
            take(prefix/'usr/share/locale'/k/'LC_MESSAGES'/(domain+'.mo'),'app',lang,[a])
        take(roots[1]/'usr/share/featherpad/translations'/('featherpad_'+k+'.qm'),'app',lang,['featherpad'])
    metadata=dict(used=len(signs),unread=unread,inventory_hash=hashlib.sha256(json.dumps(signs,sort_keys=True).encode()).hexdigest(),
                  pairs=len(paired),unseen=sorted(HOLD),by_language=dict(Counter(x[0] for x in paired)))
    return other,app,sorted(paired),metadata
def align(rows):
    base={r['app']:r for r in rows if r['lang']=='C'}
    assert len(base)==5
    for r in rows:
        if r['lang']=='C':continue
        ref=base[r['app']]['menus']
        current=r.get('menus',[])
        aligned=[]
        if len(current)==len(ref):
            for i,(a,b) in enumerate(zip(ref,current)):
                aa,bb=a['entries'],b['entries']
                if [k for k,s in aa]!=[k for k,s in bb]:continue
                for j,((role,x),(_,y)) in enumerate(zip(aa,bb)):
                    if role in ('menu item','check menu item','radio menu item') and x and y:
                        aligned.append((f'{i}.{j}',norm(x),norm(y)))
        yield r,aligned
def train(pairs):
    xy=sorted(set((x,k) for _,x,k in pairs)|{(k,k) for k in GOALS})
    xx,yy=zip(*xy)
    tf=TfidfVectorizer(analyzer='char_wb',ngram_range=(1,4),sublinear_tf=True,lowercase=False,dtype=np.float64)
    mat=tf.fit_transform(xx)
    # Fixed CPU baselines. Only the translation pairs and 35 canonical literals are training examples.
    svd=TruncatedSVD(n_components=64,random_state=508)
    low=normalize(svd.fit_transform(mat))
    clf=LogisticRegression(C=18.0,solver='lbfgs',max_iter=600,tol=1e-6)
    with warnings.catch_warnings():
        warnings.simplefilter('error',ConvergenceWarning)
        clf.fit(mat,yy)
    goals=np.array(GOALS)
    mask=np.array(yy)[:,None]==goals[None,:]
    def run(xs):
        q=tf.transform(xs)
        dense=normalize(svd.transform(q))@low.T
        lexical=(q@mat.T).toarray()
        out={}
        for name,data in [('sparse',lexical),('dense',dense)]:
            out[name]=np.stack([data[:,v].max(axis=1) for v in mask.T],axis=1)
        out['model']=clf.predict_proba(q)[:,[list(clf.classes_).index(g) for g in GOALS]]
        return out
    return run,dict(training=len(xy),features=mat.shape[1],coefficients=int(clf.coef_.size+clf.intercept_.size),
        classifier_bytes=int(clf.coef_.nbytes+clf.intercept_.nbytes),svd_dims=64,iterations=int(clf.n_iter_.max()))
def best(scores,floor,margin):
    idx=np.argsort(-scores,kind='stable')
    x=idx[0]
    return int(x) if scores[x]>=floor and (len(idx)<2 or scores[x]-scores[idx[1]]>=margin) else None
def choose(keys,goal):
    hits=[i for i,k in enumerate(keys) if k=={goal}]
    return hits[0] if len(hits)==1 else None
def evaluate(data,roots):
    rows=data['rows']
    langs={x['lang'] for x in rows}-{'C'}
    other,local,pairs,meta=catalogs(roots,langs)
    start=time.monotonic()
    infer,dim=train(pairs)
    meta.update(dim,train_ms=round((time.monotonic()-start)*1000),sklearn=sklearn.__version__,numpy=np.__version__)
    result=[]
    for r,triples in align(rows):
        a=r['app']
        lang=r['lang']
        part=dict(app=a,lang=lang,held_out=lang in HOLD,aligned=len(triples),questions=[])
        result.append(part)
        if not triples:continue
        paths,en,foreign=zip(*triples)
        part['changed']=sum(x!=y for x,y in zip(en,foreign))
        # Fixed permutation prevents menu order serving as a tie-breaker.
        perm=sorted(range(len(triples)),key=lambda i:hashlib.sha256((foreign[i]+paths[i]).encode()).digest())
        text=[foreign[i] for i in perm]
        start=time.monotonic()
        scores=infer(text)
        part['model_set_ms']=round((time.monotonic()-start)*1000,3)
        literal=[{x} if x in GOALS else set() for x in text]
        cross=[other.get((lang,x),set())|y for x,y in zip(text,literal)]
        native=[local.get((a,lang,x),set())|y for x,y in zip(text,literal)]
        for j,g in enumerate(GOALS):
            matches=[i for i,k in enumerate(en) if k==g]
            if len(matches)>1:continue
            expected=paths[matches[0]] if matches else None
            ids={'literal':choose(literal,g),'dictionary':choose(cross,g),'catalog':choose(native,g)}
            for name,arr in scores.items():
                ids[name]=best(arr[:,j],.55 if name=='model' else .75,.08)
            # A deliberately permissive control, useful for measuring overreach.
            ids['force_model']=int(np.argmax(scores['model'][:,j]))
            ids['mixed']=next((ids[k] for k in ('catalog','dictionary','model') if ids[k] is not None),None)
            ids['tables']=ids['catalog'] if ids['catalog']!=None else ids['dictionary']
            out={k:(paths[perm[i]] if i!=None else None) for k,i in ids.items()}
            question=dict(goal=g,expected=expected,translated=bool(matches and foreign[matches[0]]!=g),answers=out)
            part['questions'].append(question)
    return dict(metadata=meta,groups=result,summary=summarize(result))
def summarize(parts):
    counters=defaultdict(Counter)
    for d in parts:
        for q in d['questions']:
            for k,v in q['answers'].items():
                counters[k]['absent_hold' if not v else 'overreach']+=int(not q['expected'])
                if q['expected']:
                    counters[k]['right' if v==q['expected'] else 'wrong' if v else 'hold']+=1
    return dict(counters)
if __name__=='__main__':
    source,g,q,out=sys.argv[1:]
    obj=evaluate(json.load(open(source)),[Path(g),Path(q)])
    print(obj['metadata'])
    print(obj['summary'])
    with open(out,'x') as f:json.dump(obj,f,ensure_ascii=False,separators=(',',':'))

