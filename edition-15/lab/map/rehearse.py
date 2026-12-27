"""Race a role route and an index route in disposable documents, then rebind live."""
from pathlib import Path
from graph import execute,prompts,sync_playwright,shutil,json

def experiment():
    paths=json.loads(Path('graph.json').read_text())['maps']['base']['paths']
    rows=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        for clone,live in [('base','base'),('rename','rename'),('reorder','reorder'),('decoy','decoy'),
                           ('drift','drift'),('base','drift'),('base','duplicate'),('base','rename')]:
            for goal in prompts:
                attempts={}
                for arm in ('semantic','ordinal'):
                    ctx=browser.new_context(offline=True)
                    attempts[arm]=execute(ctx.new_page(),clone,goal,paths,arm)
                    ctx.close()
                # The disposable copy exposes the actual effect list. No live oracle is available to select a route.
                selected=next((k for k,v in attempts.items() if v['correct']),None)
                r=None
                if selected:
                    ctx=browser.new_context(offline=True)
                    r=execute(ctx.new_page(),live,goal,paths,selected)
                    ctx.close()
                rows.append(dict(clone=clone,live=live,goal=goal,attempts=attempts,selected=selected,execution=r))
        browser.close()
    Path('rehearse.json').write_text(json.dumps(rows,indent=2))
    for match in [True,False]:
        g=[r for r in rows if (r['clone']==r['live'])==match]
        print('same version',match,len(g),sum(bool(r['execution'] and r['execution']['correct']) for r in g),
              sum(bool(r['execution'] and r['execution']['wrong']) for r in g),sum(not r['selected'] for r in g))
if __name__=='__main__':experiment()

