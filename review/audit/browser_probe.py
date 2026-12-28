"""Run in the comparison root with Playwright for Python and Chromium. Test only the embedded JS."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re,json
patch=Path('browser/rules.patch').read_text()
hold=re.search('const HOLD: &str = r#"(.*?)"#;',patch,re.S)[1].replace('\n+','\n').replace('__SEL__','"#target"')
free=re.search('const FREE: &str = "(.*?)";',patch)[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
 for case in ('plain','replace','rename_same_node','row_reuse','earlier_listener'):
  p=b.new_page()
  p.set_content('<button id="target" style="width:180px;height:50px">Open</button>')
  p.evaluate("""c=>{
   const t=document.querySelector('#target');window.actions=[];let id='A';
   t.onclick=()=>actions.push(t.textContent+' '+id);
   if(c==='earlier_listener')window.addEventListener('pointerdown',e=>actions.push('early '+e.target.id),true);
   t.onpointermove=()=>{
    if(c==='rename_same_node')t.textContent='Other';
    if(c==='row_reuse')id='B';
    if(c==='replace'||c==='earlier_listener'){let v=t.cloneNode(true);v.id='other';v.onclick=()=>actions.push('other');t.replaceWith(v)}
   }
  }""",case)
  assert p.evaluate(hold)=='held'
  p.mouse.move(40,25);p.mouse.down();p.mouse.up()
  print(json.dumps(dict(browser=b.version,case=case,flag=p.evaluate(free),effects=p.evaluate('actions'))))
  p.close()
 b.close()
