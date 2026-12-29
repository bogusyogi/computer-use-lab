"""Read six public system launch descriptors, dry-run candidate selection, then export a local SVG."""
import tempfile,subprocess,configparser,json,os,time,re
from pathlib import Path
from xml.etree import ElementTree
from PIL import Image
from sklearn.feature_extraction.text import HashingVectorizer
apps=['blender','chromium','designer-qt5','gimp','org.inkscape.Inkscape','org.xfce.mousepad']
docs=[]
for app in apps:
    parser=configparser.ConfigParser(interpolation=None,strict=False)
    parser.read('/usr/share/applications/'+app+'.desktop')
    d=parser['Desktop Entry']
    docs.append(' '.join(d.get(k,'') for k in ('Name','GenericName','Comment')))
vec=HashingVectorizer(analyzer='char_wb',ngram_range=(3,5),alternate_sign=False)
for q,want in [('Inkscape',4),('vector graphics editor',4),('edit photographs',3),('simple text editor',5),
               ('3D modeling',0),('interface designer',2),('web browser',1),('Inkscap',4),
               ('editor',None),('calendar',None),('draw scalable images',4),('retouch photos',3)]:
    scores=(vec.transform(docs)@vec.transform([q]).T).toarray().ravel()
    i,j=scores.argsort()[-2:][::-1]
    exact=[k for k,x in enumerate(docs) if q.lower() in x.lower()]
    for arm,out in [('substring',exact[0] if len(exact)==1 else None),
                    ('char_hash',int(i) if scores[i]>=.20 and scores[i]-scores[j]>=.08 else None)]:
        print(json.dumps(dict(query=q,arm=arm,expected=apps[want] if want!=None else None,
                         actual=apps[out] if out!=None else None,matched=out==want)))
# Never launch a candidate selected by similarity. Use an explicitly designated app.
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    for version in ('initial','moved','renamed','ambiguous'):
        pairs=[('q3','Q3','green'),('q4','Q4','red')]
        if version!='initial':pairs.reverse()
        if version=='renamed':pairs[1]=('new','Q3','green')
        if version=='ambiguous':pairs[0]=('q4','Q3','red')
        path=root/'chart.svg'
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="60">'+''.join(
            f'<rect id="{id}" aria-label="{label}" x="{100*i}" width="80" height="60" fill="{color}"/>' for i,(id,label,color) in enumerate(pairs))+'</svg>')
        for arm in ['ordinal_control','mapped_id','checked_label']:
            elements=list(ElementTree.parse(path).getroot())
            matches=[x for x in elements if x.get('aria-label')=='Q3']
            target=elements[0] if arm=='ordinal_control' else (matches[0] if len(matches)==1 else None)
            if arm=='mapped_id' and target is not None and target.get('id')!='q3':target=None
            want='held' if version=='ambiguous' else 'Q3'
            got='held';elapsed=None
            if target is not None:
                dst=root/f'{arm}-{version}.png'
                start=time.monotonic()
                subprocess.run(['inkscape',str(path),'--export-id='+target.get('id'),'--export-id-only','--export-filename='+str(dst)],
                     env=dict(os.environ,HOME=td,INKSCAPE_PROFILE_DIR=td),check=True,timeout=20)
                elapsed=round((time.monotonic()-start)*1000)
                with Image.open(dst) as im:
                    got={(0,128,0):'Q3',(255,0,0):'Q4'}.get(im.convert('RGB').getpixel((40,30)),'unexpected')
            print(json.dumps(dict(version=version,arm=arm,expected=want,actual=got,ms=elapsed,matched=want==got)))
