"""Replay lab proposals on an isolated two-preview document."""
import json
from functools import cache
from pathlib import Path
from playwright.sync_api import sync_playwright
from contrast import cases, VOICES
from repair import repair
from replay import simulate, transcripts

@cache
def decision(words):
    return simulate(words,'current')

def run(page):
    page.set_content("""<button onclick="pick(1)">First</button>
    <button onclick="pick(2)">Second</button>
    <button onclick="pick(0)">Back</button>
    <output></output><script>
    function pick(i){
      document.querySelector("output").textContent=["Results","Blue","Gold"][i];
      document.querySelectorAll("button").forEach((b,j)=>b.hidden=i?j!==2:j===2)
    }
    </script>""")
    for v in VOICES:
        src=Path(f'contrast-{v}.jsonl')
        rows=list(map(json.loads,src.read_text().splitlines()))
        assert len(rows)==32 and all(r['voice']==v for r in rows)
        with Path(f'page-{v}.jsonl').open('w') as f:
            for r in rows:
                i,c=r['case'],r['condition']
                goal,reference=cases[i]
                if c=='cut':
                    goal='hold'
                streams=transcripts(r,reference)
                streams['repair']=repair(streams['grammar'])
                for mode,text in streams.items():
                    if mode=='typed' and c!='clean':
                        continue
                    response=decision(text)
                    assert not response['duplicate_changed']
                    page.evaluate('pick(1)')
                    assert page.inner_text('output')=='Blue'
                    for step in response['new']:
                        button={('back',):'Back',('click',2):'Second'}[tuple(step)]
                        page.get_by_role('button',name=button).click(timeout=2000)
                    result=page.inner_text('output')
                    assert (result=='Gold')==(response['outcome']=='other')
                    print(json.dumps([i,c,mode,goal,text,response['outcome'],response['asked'],result]),file=f)
if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
        print(browser.version)
        run(browser.new_page(offline=True))
        browser.close()
