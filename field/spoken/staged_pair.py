"""Disposable offline browser. No external service or microphone."""
from playwright.sync_api import sync_playwright
import json

HTML="""<output>Blue</output><button hidden>Open Gold</button>
<script>
let revision=0, target='Gold';
const button=document.querySelector('button'), label=document.querySelector('output');
function stage(){
 const observed=revision, expected=target;
 button.textContent='Open '+target;
 button.hidden=false;
 button.onclick=()=>{
   button.hidden=true;
   button.onclick=null;
   if(button.textContent==='Open '+expected && observed===revision && expected===target && label.textContent==='Blue'){
     label.textContent=expected;
     revision++;
   }
 };
}
</script>"""

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
    p=browser.new_page(offline=True)
    for event in ('unchanged','replacement','away_back','selection','dismiss','relabel'):
        p.goto("about:blank")
        p.set_content(HTML)
        p.evaluate('stage()')
        assert p.inner_text('output')=='Blue'
        if event=='replacement':
            p.evaluate("target='Green';revision++")
        if event=='away_back':
            p.evaluate("target='Green';revision++;target='Gold';revision++")
        if event=='selection':
            p.evaluate("label.textContent='Red';revision++")
        if event=='relabel':
            p.evaluate("button.textContent='Open Green'")
        if event=='dismiss':
            p.evaluate('button.hidden=true;button.onclick=null')
        else:
            p.locator('button').click()
        print(json.dumps([event,p.inner_text('output'),p.locator('button').is_visible()]),flush=True)
    browser.close()
