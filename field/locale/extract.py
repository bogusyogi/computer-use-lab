"""Read only the specified lab fixtures and translation files. Output numeric equivalence classes."""
from collections import defaultdict
from hashlib import sha256
import gettext
import io
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tarfile
import unicodedata
from xml.etree import ElementTree

HERE=Path(__file__).resolve().parent
COMMANDS='new|open|save|save as|save all|print|close|close all|undo|redo|cut|copy|paste|select all|find|replace|zoom in|zoom out'.split('|')
DOMAINS=('geany','l3afpad','mousepad','featherpad','kate','ktexteditor6')
TOOL='/usr/lib/qt5/bin/lconvert'


def norm(label):
    t=unicodedata.normalize('NFKC',label).casefold()
    t=re.sub(r'\(\s*[_&]?[a-z]\s*\)','',t)
    return ' '.join(t.replace('_','').replace('&','').split()).strip().rstrip('.').strip()


def read_catalogue(path,domain):
    result={}
    with subprocess.Popen(['dpkg-deb','--fsys-tarfile',str(path)],stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout,mode='r|*') as stream:
            for member in stream:
                if not member.isfile():
                    continue
                match=re.search(r'/locale/([^/]+)/LC_MESSAGES/'+domain+r'\.mo$',member.name)
                qm=re.search(r'/featherpad_([^/]+)\.qm$',member.name) if domain=='featherpad' else None
                if not match and not qm:
                    continue
                body=stream.extractfile(member).read()
                if qm:
                    converted=subprocess.run([TOOL,'-if','qm','-of','ts','-i','-','-o','-'],
                        input=body,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=25)
                    pairs=[(m.findtext('source',''),m.findtext('translation',''))
                           for m in ElementTree.fromstring(converted.stdout).iter('message')]
                    locale=qm[1]
                else:
                    pairs=[(k.rsplit('\x04',1)[-1],v) for k,v in
                            gettext.GNUTranslations(io.BytesIO(body))._catalog.items() if isinstance(k,str)]
                    locale=match[1]
                unique=defaultdict(set)
                for source,translated in pairs:
                    if not source or not translated or len(source)>120 or len(translated)>160:
                        continue
                    src,label=norm(source),norm(translated)
                    if not src or not label:
                        continue
                    unique[label].add(COMMANDS.index(src) if src in COMMANDS else -1)
                assert locale not in result
                result[locale]=unique
        assert proc.wait()==0
    return result


def prior(data):
    displayed=[]
    menu_rows=data['locales']['rows']
    reference={r['app']:r for r in menu_rows if r['lang']=='C'}
    for row in menu_rows:
        app,locale=row['app'],row['lang']
        en=reference[app]['menus']
        menus=row['menus']
        positions=[(i,j) for i,m in enumerate(en) for j,(role,title) in enumerate(m['entries'])
                   if role=='menu item' and norm(title)=='save']
        useful=False
        observed=[]
        target=None
        if len(positions)==1:
            i,n=positions[0]
            types=lambda m:[r for r,_ in m['entries']]
            if len(menus)==len(en) and types(menus[i])==types(en[i]):
                useful=True
                for j,(role,title) in enumerate(menus[i]['entries']):
                    if role=='menu item':
                        if j==n:
                            target=len(observed)
                        observed.append(norm(title))
        assert not useful or target is not None
        displayed.append(dict(app=app,locale=locale,aligned=useful,labels=observed,save=target))
    return displayed


def earlier_outcomes(data):
    results=[]
    for label in ('wordcheck','wordcheck-key'):
        for row in data[label]['rows']:
            # Only the categorical predicates over the earlier inert two-file trial leave the reader.
            fk=row['initial']==['one\n','keep\n']
            changed=row['disk'][0]=='z\n'
            same=row['disk'][0]=='one\n'
            sibling=row['disk'][1]=='keep\n'
            options=row.get('options',[])
            results.append(dict(source=label,app=row['app'],lang=row['lang'],known_start=fk,
                                changed=changed,same=same,untouched=sibling,prior=row['result'],
                                key=any('<Primary>s' in o.get('key','') for o in options),
                                meanings=[len(o['meanings']) for o in options]))
    return results


def kate(data):
    tree=data['qt-survey']['tree']
    roles={tuple(p):role for p,role,_ in tree}
    items=[]
    for path,role,text in tree:
        name=norm(text)
        if name.startswith('save'):
            items.append(dict(index=path,role=role,ancestry=[roles[tuple(path[:i])] for i in range(1,len(path))],
                              exact=name=='save'))
    return dict(total=len(tree),save_prefix=items)


def extract(root):
    sources=[]
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        expected,name=line.split('  ',1)
        path=root/name
        if sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('different input '+name)
        sources.append(path)
    archives={k:read_catalogue(p,k) for k,p in zip(DOMAINS,sources[:6],strict=True)}
    data={p.stem:json.loads(p.read_text()) for p in sources[6:]}
    menus=prior(data)
    cohort={m['locale'].split('_')[0] for m in menus if m['locale']!='C'}
    labels=set(COMMANDS)
    for m in menus:
        labels.update(m['labels'])
    for app in archives.values():
        for mappings in app.values():
            labels.update(k for k,meanings in mappings.items() if any(v>=0 for v in meanings))
    tokens={k:i for i,k in enumerate(sorted(labels,key=lambda v:sha256(v.encode()).digest()))}
    for m in menus:
        m['labels']=[tokens[x] for x in m['labels']]
    rows=[]
    for name in DOMAINS[:-1]:
        for loc, own in sorted(archives[name].items()):
            dictionaries=[own]
            if name=='kate':
                dictionaries.append(archives['ktexteditor6'].get(loc,{}))
            table=defaultdict(set)
            choices=defaultdict(list)
            for domain in dictionaries:
                for key,meanings in domain.items():
                    if key in tokens:
                        table[tokens[key]].update(meanings)
                        for v in meanings:
                            if v>=0:
                                choices[v].append(key)
            deck=[(tokens[min(keys)],k) for k,keys in sorted(choices.items())]
            random.Random(f'palette-v1/{name}/{loc}').shuffle(deck)
            rows.append(dict(app=name,locale=loc,old_family=loc.split('_')[0] in cohort,
                             extra=name=='kate' and loc in archives['ktexteditor6'],
                             mapping=sorted([k,sorted(t)] for k,t in table.items()),
                             deck=deck))
    yield 'sources.json',dict(package_locales={n:len(v) for n,v in archives.items()},commands=COMMANDS,
                              vocabulary_ids=[tokens[x] for x in COMMANDS],distinct_labels=len(tokens),
                              palette_count=len(rows),earlier_families=sorted(cohort))
    yield 'archived.json',dict(menus=menus,kate=kate(data),effects=earlier_outcomes(data))
    for i in range(0,len(rows),45):
        yield f'palettes-{i//45}.json',rows[i:i+45]


if __name__=='__main__':
    for name,data in extract(Path(sys.argv[1])):
        value=json.dumps(data,sort_keys=True,separators=(',',':'))+'\n'
        if sys.argv[2:]==['--write']:
            with (HERE/name).open('x') as f:
                f.write(value)
        else:
            assert value==(HERE/name).read_text(),name
        print(name,len(value))
