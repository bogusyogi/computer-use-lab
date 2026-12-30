"""Replay the recorded dual reads and measure the interval after observation in isolated Chromium."""
from pathlib import Path
from collections import Counter
import json
HERE=Path(__file__).resolve().parent

def match(r):
    if r['identity']!='same target':return False
    return r['web']['dom']==['north','Preview',None,True] and (r['web']['ax'] or [])[:3]==['button','Preview',True]

def run():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        ctx=b.new_context(offline=True,service_workers='block')
        ctx.route('**/*',lambda r:r.abort())
        p=ctx.new_page()
        for mode in ['snapshot','key','version']:
            for event in ['quiet','counter','move','rename','replace','return','transfer','other','disabled']:
                for cut in ['before','after']:
                    p.goto("about:blank")
                    p.set_content("""<input id="editor"><button id="north">Preview</button><span></span>
                    <script>
                    const btn=document.querySelector('button');
                    let rev=1, owner=1, receipts=[];
                    const observe=()=>[btn.id,btn.textContent,!btn.disabled,rev,owner];
                    function alter(k){
                      if(k==='counter')document.querySelector('span').textContent='3';
                      if(k==='move')btn.id='west';
                      if(k==='rename')btn.textContent='Open';
                      if(k==='replace')rev++;
                      if(k==='return'){btn.id='west';rev++;btn.id='north';rev++}
                      if(k==='transfer')owner++;
                      if(k==='other')document.querySelector('span').remove();
                      if(k==='disabled')btn.disabled=true;
                    }
                    function preview(mode){
                      let now=observe();
                      if(mode==='version' && JSON.stringify(now)!==JSON.stringify(initial))return false;
                      if(mode==='key' && now.slice(0,3).some((v,i)=>v!==initial[i]))return false;
                      receipts.push(now);return true;
                    }
                    const initial=observe();
                    document.querySelector('input').focus();
                    </script>""")
                    if cut=='before':p.evaluate('alter',event)
                    read=p.evaluate('observe()')
                    if cut=='after':p.evaluate('alter',event)
                    if read[:3]==['north','Preview',True]:p.evaluate('preview',mode)
                    out=p.evaluate('[receipts,document.activeElement.id]')
                    print(json.dumps([b.version,mode,event,cut,read,out],separators=(',',':')))
        b.close()

def check():
    rows=[json.loads(l) for i in range(2) for l in (HERE/'later'/f'view{i}.jsonl').read_text().splitlines()]
    assert len(rows)==42
    print('replay',Counter((r['case'],match(r)) for r in rows))
    counts=Counter()
    keys=set()
    for line in (HERE/'keycheck.jsonl').read_text().splitlines():
        _,m,e,c,view,(effects,focus)=json.loads(line)
        assert len(effects)<=1 and focus=='editor'
        keys.add((m,e,c))
        expected=e in ('quiet','counter','other')
        counts[m,'right preview' if expected and effects else 'wrong preview' if effects else 'miss' if expected else 'hold']+=1
    assert len(keys)==sum(counts.values())==54
    print(counts)
if __name__=='__main__':
    import sys
    if not __debug__:raise RuntimeError('assertions required')
    if '--check' in sys.argv:check()
    else:run()
