"""Render the complete design and interactive read-only ledger. Python 3.11 and Pandoc."""
import json
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent
traces=json.loads((HERE.parent/"field/allowance/views.json").read_text(encoding="utf-8"))
article=subprocess.run(["pandoc","--from=gfm","--to=html5","--wrap=none","DESIGN.md"],
                       cwd=HERE,check=True,capture_output=True,encoding="utf-8").stdout
names=["The boundary","Job and receipt","Act, ask or hand over","Operating systems","Learning paths",
       "Where vision helps","Browser delivery","Saving drafts","After a restore","Voice and Stop",
       "Models and clients","Qualification"]
ids=re.findall('<h2 id="([^"]+)">',article)
if len(ids)!=len(names):raise ValueError("guide headings changed")
nav="".join(f'<a href="#{code}"><span>{i:02}</span> {name}</a>' for i,(code,name) in enumerate(zip(ids,names),1))
steps=[
    ("ordinary","selected","Choose","A selection binds the object. Nothing is authorized yet."),
    ("ordinary","authorized","Approve","An accepted approval opens only the first step. The note still depends on proof."),
    ("ordinary","archive_pending","Send","The host has reserved the archive. A lost reply leaves an unknown result."),
    ("ordinary","archive_verified","Verify","The receiver verified the archive. The original grant still covers the note."),
    ("expired","review","Expire","A different run reached the note after expiry. Only the trusted host can offer review."),
    ("cancel_late","cancel","Cancel","In this run the note was already admitted. Cancellation stops new work."),
    ("cancel_late","end","Late proof","Evidence arrived after cancellation. Preserve both facts."),
    ("ordinary","duplicate","Old reply","The original approval was replayed after work finished. This historical reply cannot refresh current status."),
    ("ordinary","end","Finish","A fresh read confirms both effects in the ordinary run."),
    ("ordinary","lost_proof","Lose proof","The worker had recorded done. Missing archive proof now makes completion unconfirmed.")
]
def ledger():
    tabs,panels=[],[]
    for i,(trace,key,title,reason) in enumerate(steps):
        f=traces[trace][key]
        v=f["next_view"]
        rows=[]
        for name,item in f["goal"]["effects"].items():
            counts="".join("<td>"+str(item[k] if item[k] is not None else "?")+"</td>"
                           for k in ("authorized","reserved","consumed","available"))
            rows.append(f'<tr><th scope="row">{name.title()}</th><td><b>{item["outcome"]}</b></td>{counts}</tr>')
        selected=" checked" if not i else ""
        tabs.append(f'<input class="pick" id="s{i}" type="radio" name="snapshot" aria-controls="p{i}"{selected}>'
                    f'<label for="s{i}" id="l{i}">{i+1:02} · {title}</label>')
        panels.append(f"""<div id="p{i}" class="snap" role="region" aria-labelledby="l{i}">
<div class="cap"><span>{trace.replace('_',' ')} / {key.replace('_',' ')}</span>
<span>{'Receipt' if f['receipt'] else 'Read'} · gen {v['generation']}</span></div>
<p>{reason}</p><div class="scroll" tabindex="0"><table>
<thead><tr><th>Effect</th><th>Evidence</th><th>Authorized</th><th>Reserved</th><th>Consumed</th><th>Available</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<div class="footrow"><span>Recorded phase <b>{v['phase']}</b></span>
<span>Next <b>{v['next'].replace('_',' ')}</b></span></div></div>""")
    return f"""<section class="lab" id="examples"><div class="kicker">Explore the evidence</div>
<h2>One job, several possible endings</h2>
<p>Choose an observation. These are saved examples from three runs. The controls only change this page.</p>
<fieldset><legend class="sr">Choose a stored report snapshot</legend>{''.join(tabs)}{''.join(panels)}</fieldset>
<a href="../field/allowance/views.json">Open all 47 stored views</a> <span aria-hidden="true"> · </span> <a href="READER.md">Why order matters</a></section>"""

flow="""<section class="diagram" aria-label="System design">
<div class="cap"><span>Proposed system</span><span>One example workflow</span></div>
<div class="channels"><span>Voice</span><span>Script</span><span>Local model</span><span>Remote host</span></div>
<div class="bridge">↓ &nbsp; scoped proposal</div>
<div class="core"><strong>Trusted host</strong><span>Job · approval · budget · Stop</span>
<div><b>Resolve</b> → <b>Reserve</b> → <b>Dispatch</b> → <b>Verify</b></div></div>
<div class="bridge">↓ &nbsp; checked operation &nbsp; · &nbsp; independent evidence &nbsp; ↑</div>
<div class="routes"><div><b>Application</b>Document API<br>Revision and draft</div><div><b>Desktop</b>AX / UIA / AT-SPI<br>Window and tab</div><div><b>Browser</b>DOM / accessibility<br>Frame and receiver</div></div>
<div class="lens"><b>Missing visual fact?</b> Request only the region needed to resolve it.</div></section>"""

def vision_chart():
    # Extract from the table in the source document so the visual cannot drift.
    text=(HERE/"DESIGN.md").read_text(encoding="utf-8")
    rows=re.findall(r"^\| (All controls exposed|Mixed with canvas|Canvas only) \| (\d+) / (\d+) \| (\d+) / (\d+) \|",text,re.M)
    if len(rows)!=3:raise ValueError("vision rows changed")
    bars=[]
    for label,a,b,c,d in rows:
        lines=[]
        for kind,success,bad in (("Role",a,b),("Role + OCR",c,d)):
            lines.append(f'<div class="row"><span>{kind}</span><span class="track"><i style="width:{int(success)*2.5}%"></i></span>'
                         f'<b>{success}/40</b><em>{bad} inappropriate</em></div>')
        bars.append('<div class="group"><strong>'+label+'</strong>'+''.join(lines)+'</div>')
    return '<figure><figcaption>Clear hits per 40 requests</figcaption>'+''.join(bars)+'<small>Orange counts are inappropriate hits on 120 separate cases for each surface. No overall desktop coverage rate follows.</small></figure>'

article=re.sub(r'<h1 [^>]*>(.+?)</h1>',r'<h1>\1</h1>',article,count=1)
article=article.replace("<table",'<div class="scroll" tabindex="0"><table').replace("</table>","</table></div>")
article=article.replace(f'<h2 id="{ids[0]}">',flow+f'<h2 id="{ids[0]}">')
article=article.replace(f'<h2 id="{ids[2]}">',ledger()+f'<h2 id="{ids[2]}">')
article=article.replace(f'<h2 id="{ids[6]}">',vision_chart()+f'<h2 id="{ids[6]}">')
selectors=",".join(f"#s{i}:checked~#p{i}" for i in range(len(steps)))

style="""
:root{--paper:#faf9f4;--ink:#182c32;--soft:#486168;--line:#c8d4cd;--leaf:#076052;--pale:#e7f0eb;--amber:#993e1f}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.62 ui-sans-serif,system-ui,sans-serif}
a{color:var(--leaf);text-decoration-thickness:1px;text-underline-offset:3px}
a:hover{color:#9c411c}a:focus-visible,.scroll:focus-visible{outline:3px solid #bc541f;outline-offset:3px}
.wrap{max-width:1320px;display:grid;margin:auto;grid-template-columns:240px minmax(0,1fr);gap:clamp(36px,5.6vw,90px);padding:0 4vw}
aside{position:sticky;top:0;height:100vh;overflow:auto;padding:42px 22px 28px 0;border-right:1px solid var(--line)}
.brand{letter-spacing:-.04em;font-weight:800;font-size:20px;line-height:1.1;display:flex;gap:10px;align-items:center}
.mark{height:30px;width:30px;border:7px solid var(--leaf);border-radius:50%;box-shadow:inset 0 0 0 3px var(--paper);background:var(--amber);flex:none}
.small,.cap,.kicker,nav a span{font:600 11px/1.4 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.09em;text-transform:uppercase}
.small{color:var(--soft);margin:14px 0 32px}nav a{display:block;text-decoration:none;font-size:14px;font-weight:540;margin:1px 0;padding:6px 0}
nav a span{color:var(--soft);margin-right:5px}nav .quick{padding:10px 12px;background:var(--pale);border-radius:6px;margin-bottom:14px}
aside footer{border-top:1px solid var(--line);margin-top:24px;padding:16px 0;font-size:14px}
main{min-width:0;padding:60px 0 90px;max-width:910px}main>p,main>ol,main>ul{max-width:78ch}
h1,h2,h3{line-height:1.1;text-wrap:balance;scroll-margin-top:2rem}
h1,h2{font-family:Georgia,'Times New Roman',serif;font-weight:400;letter-spacing:-.037em}
h1{font-size:clamp(42px,5.8vw,77px);margin:.35em 0 .4em;max-width:19ch}
h1+p{font-size:1.18em;color:var(--soft);line-height:1.57}
h2{font-size:clamp(31px,3.4vw,46px);margin:1.7em 0 .6em;padding-top:.8em;border-top:1px solid var(--line)}
h3{font-size:23px;margin-top:1.6em;letter-spacing:-.03em}.kicker{color:var(--amber)}
li{padding-left:.35em;margin:.65em 0}li::marker{color:var(--leaf);font-weight:bold}
code{font-size:.89em;overflow-wrap:anywhere;background:var(--pale);border-radius:4px;padding:.13em .32em}
.scroll{overflow-x:auto;margin:1.5em 0;max-width:100%;border:1px solid var(--line);border-radius:10px;background:#fff}
table{border-collapse:collapse;width:100%;font-size:14.5px;line-height:1.48;text-align:left}
th,td{padding:13px 15px;vertical-align:top;border-bottom:1px solid #dae0de}
thead{background:var(--pale);color:var(--leaf)}tbody tr:last-child>*{border-bottom:0}
td:first-child{font-weight:620;min-width:9em}td{min-width:5em}tbody tr:nth-child(even){background:#fcfcf9}
.cap,.footrow,.channels,.routes{display:flex;gap:8px;justify-content:space-between;align-items:center}
.diagram,.lab,figure{margin:40px 0;padding:clamp(18px,3.3vw,40px);border-radius:18px}
.diagram{background:#123a3d;color:#f1f8ef;text-align:center;font-size:14px;line-height:1.45}
.cap{color:#c1dfd3;text-align:left;flex-wrap:wrap}.channels{margin-top:26px}
.channels span,.routes>div{border:1px solid #69928c;flex:1;border-radius:8px;padding:12px 6px}
.bridge{color:#c6e1dd;padding:13px 0;font-size:13px}
.core{background:#dff0d2;color:#143b35;padding:18px;border-radius:10px}
.core strong{font-size:24px;display:block;line-height:1.2;letter-spacing:-.03em}
.core div{margin-top:13px;line-height:1.65}.core div b{padding:0 7px}
.routes{align-items:stretch}.routes b{display:block;color:#e1efbc;margin-bottom:4px}.lens{margin-top:24px;color:#d8e9e3}
.lab{background:#f4ebdc;border:1px solid #ded1b8;scroll-margin-top:15px}
.lab h2{border:none;padding:0;margin:12px 0;font-size:clamp(28px,3.2vw,42px)}
fieldset{padding:0;border:0;min-width:0;margin:24px 0}.pick,.sr{position:absolute;height:1px;width:1px;overflow:hidden;clip-path:inset(50%)}
label{display:inline-block;border:1px solid #a49575;padding:7px 12px;margin:0 5px 7px 0;border-radius:24px;font-size:14px;font-weight:600;cursor:pointer}
.pick:focus-visible+label{outline:3px solid var(--amber);outline-offset:2px}.pick:checked+label{background:var(--ink);color:white;border-color:var(--ink)}
.snap{display:none;background:white;border-radius:10px;margin-top:16px;padding:20px;break-inside:avoid}
.snap .cap{color:var(--leaf)}.snap .scroll{margin:16px 0}.snap table{font-size:13px}
.snap th,.snap td{padding:9px}.snap td:first-child{min-width:0}.footrow{font-size:14px;flex-wrap:wrap}
figure{background:white;border:1px solid var(--line)}figcaption{font-weight:750;letter-spacing:-.03em;font-size:23px}
.group{margin:20px 0;font-size:15px}.row{display:grid;grid-template-columns:90px 1fr 52px 130px;align-items:center;gap:12px;font-size:13px;margin:5px 0}
.track{height:11px;background:#e5ece6;border-radius:2px}.track i{height:100%;display:block;background:#08725e;border-radius:2px}
.row em{color:var(--amber);font-weight:550;font-style:normal}small{color:var(--soft);font-size:14px}
.bottom{display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-top:60px;padding-top:24px;border-top:1px solid var(--line);font-size:14px}
"""+selectors+"""{display:block}
@media(max-width:940px){.wrap{display:block;padding:0 5vw}aside{position:static;height:auto;padding:25px 0 14px;border:0;border-bottom:1px solid var(--line)}
nav{display:flex;gap:10px 16px;overflow:auto;align-items:center}nav a{white-space:nowrap}nav .quick{margin:0}aside footer{display:none}.small{margin:9px 0 17px}main{padding-top:34px}}
@media(max-width:600px){body{font-size:16px}.routes{flex-direction:column}.channels{display:grid;grid-template-columns:repeat(2,1fr)}
.row{grid-template-columns:80px 1fr 46px}.row em{grid-column:2/4}.snap{padding:14px}.lab label{font-size:13px;padding:6px 10px}.cap{font-size:10px}
.scroll table{font-size:13px}td:first-child{min-width:7em}td,th{padding:10px}ol,ul{padding-left:1.3em}}
@media print{body{background:white;font-size:10pt}.wrap{display:block;padding:0}aside,label,.pick,.bottom{display:none}main{padding:0}h1{font-size:35pt}h2{font-size:23pt}
.snap{display:block}.lab,.diagram,figure{padding:10pt}.diagram,.core{background:white;color:#173632;border:1px solid #59726b}.cap,.routes b,.bridge,.lens{color:#173632}
.scroll{overflow:visible}.scroll table{font-size:8pt}th,td{padding:5pt;min-width:0!important}tr,figure,.diagram{break-inside:avoid}h2,h3{break-after:avoid}}
"""
page=f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Computer Use Lab · Design and evidence</title><style>{style}</style></head>
<body id="top"><div class="wrap"><aside>
<div class="brand"><span class="mark" aria-hidden="true"></span>Computer Use Lab</div>
<div class="small">Design · 29 Dec 2026</div>
<nav aria-label="Guide"><a class="quick" href="#examples">Explore a job ↗</a>{nav}</nav>
<footer><a href="STATUS.md">Lab status</a> · <a href="TRACKER.md">Open checks</a></footer>
</aside><main><div class="kicker">Desktop &nbsp; / &nbsp; browser &nbsp; / &nbsp; voice</div>
{article}
<div class="bottom"><a href="#top">Back to the top ↑</a>
<a href="DESIGN.md">Markdown source</a><a href="TRACKER.md">All 62 original questions</a></div>
</main></div></body></html>
"""
(HERE/"guide.html").write_bytes(page.encode("utf-8"))
