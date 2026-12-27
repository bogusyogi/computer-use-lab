"""Build the offline edition from the numbered Markdown chapters."""
from pathlib import Path
from html import escape,unescape
import base64,re,subprocess,json,sys
from schema import compile_schema
from lab_report import report

TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
def load(name):
    return (TOOLS/name).read_text(encoding='utf8').strip()

def gate_demo():
    sys.path.insert(0,str(ROOT/'tests'))
    from policy import demo_decision
    rule=json.loads((ROOT/'examples/DeviceRecords.json').read_text(encoding='utf8'))['RegistryEntry']
    table={}
    for case in ('private','scroll','share','unbound','expired','unknown','qualified','ambiguous','protected','sandbox'):
        for mode in ('standard','strict','isolated'):
            for consent in ('plan','step','denied'):
                for remaining in (0,1):
                    value=demo_decision(case,mode,consent,remaining,rule)
                    table[f'{case}/{mode}/{consent}/{remaining}']=value
    return load('gate.html').replace('[[GATE_TABLE]]',json.dumps(table))

def generate():
    compile_schema(ROOT)
    sources=[ROOT/'README.md',*sorted(ROOT.glob('[0-9][0-9]-*.md'))]
    labels=['Overview','Architecture','Device contract','When to use vision','Models and routing','Safety and privacy','Platform drivers','Research evidence','Build and test','Project ledger','Decision record','Source index','Edition 8 studies','Application map','OS capabilities','Nine experiments','Component review','Generated tools','Transfer challenge','Tab safety and model','Restart and bound save','Permission and stop','Review, Windows and Mac']
    assert len(sources)==len(labels)
    anchors={p.name:('c'+p.name[:2] if i else 'intro') for i,p in enumerate(sources)}
    nav,parts='',''
    for i,(p,label) in enumerate(zip(sources,labels)):
        cid=anchors[p.name]
        if i==22:nav+='<div class="group">Edition 15</div>'
        if i==21:nav+='<div class="group">Edition 14</div>'
        if i==20:nav+='<div class="group">Edition 13</div>'
        if i==19:nav+='<div class="group">Edition 12</div>'
        if i==18:nav+='<div class="group">Edition 11</div>'
        if i==17:nav+='<div class="group">Edition 10</div>'
        if i==13:
            nav+='<div class="group">Edition 9</div>'
        if i in (1,7):
            nav+='<div class="group">'+('Specification' if i==1 else 'Evidence &amp; decisions')+'</div>'
        nav+=f'<a href="#{cid}"><b>{i:02}</b>{label}</a>'
        doc=subprocess.check_output(['pandoc','-f','gfm','-t','html5','--section-divs','--no-highlight','--wrap=none','--id-prefix='+cid+'-',str(p)],encoding='utf8')
        toc=re.findall(r'<section id="([^"]+)" class="level2">\s*<h2>(.*?)</h2>',doc)
        if i:
            links=''.join(f'<a href="#{aid}">{heading}</a>' for aid,heading in toc)
            doc=doc.replace('</h1>',f'</h1><div class="chapter-list">{links}</div>',1)
            doc=doc.replace('<h1>',f'<div class="eyebrow">Chapter {i:02} &nbsp; / &nbsp; {"Specification" if i<7 else "Reference"}</div><h1>',1)
        else:
            doc=re.sub(r'<h1>.*?</h1>\s*<p><strong>([^<]+)</strong></p>\s*<p>(.*?)</p>\s*<p>Open <a .*?</p>',r'''<div class="eyebrow">\1</div><h1>Computer use<br><em>across models<br>and harnesses.</em></h1><p class="lead">\2</p>
<div class="jump"><a href="#c22">Edition 15 results</a><a href="#c21">Edition 14 results</a><a href="#c20">Edition 13 results</a><a href="#c19">Edition 12 results</a><a href="#c17">Generated tools</a><a href="#c13">Application map</a><a href="#c14">OS capabilities</a><a href="#c15">Nine experiments</a><a href="#chart-replay">Replay the chart</a><a href="#c12">Edition 8 results</a><a href="#interrupt">Interruption lab</a><a href="#c09-project-26--skydivelight">SkydiveLight review</a><a href="#c02">Protocol 3</a><a href="#boundary">Vision</a><a href="#compare">Models</a><a href="#allowance">Retries</a><a href="#gateDemo">Decisions</a><a href="#c08-cold-start-benchmark">Cold start</a></div>''',doc,count=1)
            assert 'class="lead"' in doc
            def study(stem):
                return json.loads((ROOT/f'lab/map/{stem}.json').read_text(encoding='utf8'))
            data=dict(native=study('native'),actions=study('actions')['snapshot'],queries=study('search')['rows'])
            mapDisplay=load("map.html").replace("[[MAPPED]]",json.dumps(data).replace('<',r'\u003c'))
            def record(stem):
                return json.loads((ROOT/f'lab/tools10/{stem}.json').read_text(encoding='utf8'))
            xdata=dict(session=record('session'),observe=record('observe'),svg=record('transfer')['summary'],drift=record('drift'))
            box=load('tools10.html').replace('[[XDATA]]',json.dumps(xdata).replace('<',r'\u003c'))
            trials=json.loads((ROOT/'lab/blind/race.json').read_text())['rows']
            challenge=load('blind.html').replace('[[RACE]]',json.dumps(trials).replace('<',r'\u003c'))
            doc=doc.replace('</p>\n<div class="jump">','</p>'+challenge+'<div class="jump">',1)
            assert 'id="challenge"' in doc
        if i==17:doc=doc.replace('</h1>','</h1>'+box,1)
        if i==13:doc=doc.replace('</h1>','</h1>'+mapDisplay,1)
        if i==1:
            title='<h2>Design in one view</h2>'
            assert title in doc
            doc=doc.replace(title,title+load('interrupt.html'))
        if i==2:
            doc=doc.replace('<h2>One requested effect, once</h2>','<h2>One requested effect, once</h2>'+load('allowance.html'))
            doc=re.sub(r'(<pre class="yaml">.*?</pre>)',r'<details class="fold"><summary>Show the schema source</summary>\1</details>',doc,flags=re.S)
        if i==3:
            doc=doc.replace('<h2>Let the missing fact choose the sensor</h2>',load('vision.html')+'<h2>Let the missing fact choose the sensor</h2>')
        if i==4:
            doc=doc.replace('<h2>Deployment profiles</h2>','<h2>Deployment profiles</h2>'+load('routing.html'))
        if i==5:
            label='<h3>Three independent decisions</h3>'
            assert label in doc
            doc=doc.replace(label,label+gate_demo())
        if i==8:
            for slug,heading,title in [('Cold-start','Cold-start benchmark','View all ten task cards and scoring rules'),
                                       ('Reliability','Stage 1 exit test','View the schedule and observation format')]:
                guide=(ROOT/'tests'/(slug+'.md')).read_text(encoding='utf8')
                body=guide.split('\n',1)[1]
                appendix=subprocess.check_output(['pandoc','-f','gfm','-t','html5','--no-highlight','--wrap=none','--shift-heading-level-by=2','--id-prefix=details-'+slug+'-'],input=body,encoding='utf8')
                appendix=re.sub(r'href="(?!https?://|#|tests/)([^"]+)"',r'href="tests/\1"',appendix)
                label='<h2>'+heading+'</h2>'
                assert label in doc
                doc=doc.replace(label,label+f'<details class="fold"><summary>{title}</summary>{appendix}</details>')
        if i==12:
            trials=json.loads((ROOT/'lab/active/edges.json').read_text())['trials']
            day_four=[r for r in trials if r['day']==4]
            assert len(day_four)==6
            display=load('chart_replay.html').replace('[[CHARTROWS]]',json.dumps(day_four).replace('<',r'\u003c'))
            doc=doc.replace('<h2>Charts</h2>','<h2>Charts</h2>'+display)
            doc=doc.replace('</h1>','</h1>'+load("experiments.html").replace("[[REPORT]]",report()),1)
            for title,folder in [('Save','native'),('Charts','active'),('Pixels','perception'),('Effects','twins'),('Retries','delivery')]:
                details=(ROOT/'lab'/folder/'README.md').read_text(encoding='utf8').split('\n',1)[1]
                appendix=subprocess.check_output(['pandoc','-f','gfm','-t','html5','--no-highlight','--wrap=none','--shift-heading-level-by=2','--id-prefix=details-'+folder+'-'],input=details,encoding='utf8')
                def resolve_link(m):
                    path=(ROOT/'lab'/folder/m[1]).resolve().relative_to(ROOT)
                    return 'href="'+path.as_posix()+'"'
                appendix=re.sub(r'href="(?!https?://|#)([^"]+)"',resolve_link,appendix)
                tag='<h2>'+title+'</h2>'
                assert tag in doc
                doc=doc.replace(tag,tag+f'<details class="fold"><summary>Full method, measurements and reproduction</summary>{appendix}</details>')
        for name,aid in anchors.items():
            doc=doc.replace('href="'+name+'"','href="#'+aid+'"')
        def inline_file(m):
            sub=unescape(m[1])
            f=(ROOT/sub).resolve()
            if f.parent==ROOT and f.name=='Verification.md':
                data=base64.b64encode(f.read_bytes()).decode()
                return f'download="Verification.md" href="data:application/octet-stream;base64,{data}"'
            if f.parent==ROOT and f.name in anchors:
                return 'href="#'+anchors[f.name]+'"'
            assert (ROOT/'lab').resolve() in f.parents or f.parent in ((ROOT/'examples').resolve(),(ROOT/'evidence').resolve(),(ROOT/'tests').resolve())
            data=base64.b64encode(f.read_bytes()).decode()
            filename = f.parent.name+'-'+f.name if (ROOT/'lab').resolve() in f.parents else f.name
            return f'download="{escape(filename)}" href="data:application/octet-stream;base64,{data}"'
        doc=re.sub(r'href="((?:Verification\.md|(?:examples|evidence|tests|lab)/[^"]+))"',inline_file,doc)
        doc=doc.replace('<table>','<div class="table-wrap" tabindex="0"><table>').replace('</table>','</table></div>')
        parts+=f'<div class="part" id="{cid}">{doc}</div>\n'
    page=load('shell.html').replace('[[STYLE]]',load('style.css')).replace('[[NAV]]',nav).replace('[[BODY]]',parts)
    assert '[[BODY]]' not in page
    (ROOT/'Computer-Use.html').write_text(page+'\n',encoding='utf8')

if __name__=='__main__':
    generate()
