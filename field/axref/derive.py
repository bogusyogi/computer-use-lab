"""Create inert documents from pinned WPT text. Upstream markup is never sent to a browser."""
from collections import Counter
from hashlib import sha1,sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from lxml import html

HERE=Path(__file__).resolve().parent
EXPECTED={'data-expectedlabel':'name','data-expectedrole':'role'}
KEEP={'id','class','for','hidden','role','lang','dir','style','type','value','alt',
      'title','name','size','width','height','cx','cy','r','min','max','step','selected',
      'checked','disabled','scope','placeholder','tabindex','shadowrootmode',
      'data-alt-text-before','data-alt-text-after'}


class Author(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        for k,v in EXPECTED.items():
            if k in a:self.rows.append((tag,v,a[k]))


def css(raw,count):
    value,n=re.subn(r'url\s*\([^)]*\)','none',raw,flags=re.I)
    count['css_url_removed']+=n
    if re.search(r'@import|expression\(|javascript:|</?script|url\s*\(',value,re.I):
        count['css_dropped']+=1
        return ''
    return value


def derive(key,raw):
    t=raw.decode('utf-8')
    parser=Author()
    parser.feed(t)
    parser.close()
    doc=html.document_fromstring(t,parser=html.HTMLParser(remove_comments=True,no_network=True))
    changes=Counter()
    nodes=[]
    for element in doc.iter():
        if type(element.tag)!=str:continue
        for attr,field in EXPECTED.items():
            if attr in element.attrib:nodes.append((element,field,element.get(attr)))
    if [(x.tag,k,v) for x,k,v in nodes]!=parser.rows:raise ValueError(('oracle mismatch',key))
    code='\n'.join(x.text or '' for x in doc.xpath('//script[not(@src)]'))
    for node in doc.xpath('//script|//iframe|//link|//meta|//source|//object|//embed|//base'):
        changes['remove_'+node.tag]+=1
        if node.tag=='source':node.drop_tag()  # HTML source is void. Preserve its image sibling.
        else:node.drop_tree()
    for element in list(doc.iter()):
        if type(element.tag)!=str:continue
        if element.tag=='input' and element.get('type','').lower() in ('file','password'):
            changes['remove_protected']+=1
            element.drop_tree()
            continue
        for attr in list(element.attrib):
            v=element.get(attr)
            if attr=='style':element.set(attr,css(v,changes))
            elif attr=='href' and element.tag=='a':
                if not v.startswith('#'):
                    changes['fragment']+=1
                    element.set(attr,'#example')
            elif attr not in KEEP and not attr.startswith('aria-'):
                changes['remove_attribute_'+attr]+=1
                del element.attrib[attr]
        if element.tag=='style':element.text=css(element.text or '',changes)
    members=set(doc.iter())
    labels=[]
    for n,(element,field,answer) in enumerate(nodes):
        label=f'{key}-{n:03}'
        if element not in members:
            changes['excluded_'+field]+=1
            continue
        if element.get('data-ax-case'):raise ValueError('duplicate field')
        element.set('data-ax-case',label)
        labels.append([label,field,answer,element.tag])
    head=doc.find('head')
    if head is None:raise ValueError('no head')
    head.insert(0,html.Element('meta',**{'http-equiv':'Content-Security-Policy',
        'content':"default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'"}))
    markup='<!doctype html>'+html.tostring(doc,encoding='unicode',method='html')
    if re.search(r'<(?:script|iframe|object|embed)\b|data-(?:testname|expected)|\son[a-z]+\s*=',markup,re.I):
        raise ValueError(('active or annotated markup',key))
    return markup,labels,dict(n_source=len(nodes),n_kept=len(labels),changes=changes,
       inline_script_chars=len(code),potentially_dynamic=bool(re.search(
       r'getElement|querySelector|append|setAttribute|innerHTML|textContent|createElement|classList|\.style|\.remove|\.focus|\.value|promise_test|async_test',code)))


def main(source,out):
    out.mkdir(exist_ok=True,parents=True)
    index=json.loads((HERE/'sources.json').read_text())
    stats=[]
    labels=[]
    for i,r in enumerate(index['files']):
        key=f's{i:02}'
        data=(source/r['path'].replace('/','_')).read_bytes()
        if len(data)!=r['size'] or sha1(b'blob %d\0'%len(data)+data).hexdigest()!=r['sha']:
            raise ValueError(r['path'])
        markup,gold,changes=derive(key,data)
        labels.extend(gold)
        stats.append(dict(file=key,source=r['path'],source_sha256=sha256(data).hexdigest(),
                    derived_sha256=sha256(markup.encode()).hexdigest(),**changes))
        (out/(key+'.json')).write_text(json.dumps(markup,ensure_ascii=False)+'\n')
    (out/'oracle.jsonl').write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in labels))
    (out/'inventory.json').write_text(json.dumps(stats,sort_keys=True,indent=1)+'\n')
    print(len(stats),len(labels),Counter(x[1] for x in labels),sum(x[2]=='' for x in labels))


if __name__=='__main__':main(*map(Path,sys.argv[1:]))
