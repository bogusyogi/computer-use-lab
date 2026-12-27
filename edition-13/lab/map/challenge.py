"""Exercise every subset of five changes against a previously learned recipe."""
import itertools,json,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from graph import INIT,HTML,read,act

FLAGS=['reorder','decoy','duplicate','drift','extra']
def program(flags):
    # This disposable application must pass all its changes through the test store.
    code=INIT
    for flag in FLAGS:
        code=code.replace("variant==='"+flag+"'",'true' if flag in flags else 'false')
    return code.replace("window.log.push(actual)", "window.propose("+(
        "[actual,'Publish']" if 'extra' in flags else "[actual]")+")")
def run(ctx,steps,flags,enforce):
    page=ctx.new_page()
    attempts=[]
    commits=[]
    def propose(batch):
        attempts.append(batch)
        if not enforce or batch==['Lines']:commits.extend(batch)
    page.expose_function('propose',propose)
    page.set_content(HTML)
    page.evaluate(program(flags),'base')
    log=[]
    for step in steps:
        screen,buttons,_=read(page)
        if screen!=step['panel'] or buttons.count(step['button'])!=1:break
        assert act(page,step['button'])
        log.append(step['button'])
    if len(log)==3:
        for i in range(25):
            if attempts:break
            page.wait_for_timeout(10)
        assert len(attempts)==1
    report='button "Lines" [pressed]' in read(page)[2]
    page.close()
    return dict(changes=flags,enforced=enforce,inputs=log,attempts=attempts,commits=commits,
                reported=report,wrong=bool(commits) and commits!=['Lines'])
def main():
    steps=json.loads(Path('graph.json').read_text())['maps']['base']['paths']['Lines']
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        ctx=browser.new_context(offline=True)
        rows=[run(ctx,steps,list(combo),arm) for n in range(len(FLAGS)+1)
              for combo in itertools.combinations(FLAGS,n) for arm in (False,True)]
        ctx.close()
        browser.close()
    bad=[r['changes'] for r in rows if r['wrong']]
    minimal=[c for c in bad if not any(set(x)<set(c) for x in bad)]
    print('wrong',len(bad),'minimal',minimal)
    Path('challenge.json').write_text(json.dumps(dict(rows=rows,minimal=minimal),indent=2))
if __name__=='__main__':main()

