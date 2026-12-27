"""Interpret labels through app-local catalogs. Only the fixed 'save' goal is eligible for the live test."""
from pathlib import Path
import re,unicodedata,gettext,subprocess as sp,xml.etree.ElementTree as ET
from collections import defaultdict
EXTRA=['tr_TR','cs_CZ','uk_UA','nl_NL','sv_SE','fi_FI']
REPAIR=['zh_CN','ko_KR','ja_JP']
def norm(s):
    s=unicodedata.normalize('NFKC',s).casefold()
    s=re.sub(r'\(\s*[_&]?[a-z]\s*\)','',s)
    return ' '.join(s.replace('_','').replace('&','').split()).strip().rstrip('.').strip()
def index(app,lang,base,feather):
    mapping=defaultdict(set)
    languages=[lang,lang.split('_')[0]]
    def save(x,y):
        if x and y and len(x)<70 and len(y)<110 and norm(x):mapping[norm(y)].add(norm(x))
    domains=dict(mousepad=['mousepad','gtk30'],geany=['geany','gtk30'],pluma=['pluma','gtk30'],
        kate=['kate','ktexteditor6','kconfigwidgets6','kxmlgui6'],featherpad=[])
    for domain in domains[app]:
        for k in languages:
            p=Path(base)/k/'LC_MESSAGES'/(domain+'.mo')
            if not p.exists():continue
            with p.open('rb') as f:
                for s,t in gettext.GNUTranslations(f)._catalog.items():
                    if isinstance(s,str):save(s.rsplit('\x04',1)[-1],t)
            break
    if app=='featherpad':
        for k in languages:
            p=Path(feather)/('featherpad_'+k+'.qm')
            if not p.exists():continue
            text=sp.check_output(['/usr/lib/qt5/bin/lconvert','-i',str(p),'-of','ts','-o','-'])
            for m in ET.fromstring(text).iter('message'):
                save(m.findtext('source',''),m.findtext('translation',''))
            break
    return mapping
def select(labels,d):
    found=[i for i,v in enumerate(labels) if d.get(norm(v),set())=={'save'}]
    return found[0] if len(found)==1 else None
