"""Two independent clients receive the same decision. The mail server counts effects."""
import asyncio, json, os, tempfile, time
from pathlib import Path
from playwright.async_api import async_playwright
from control import MSG, Service, YES, FULL, yes
from wire import Approval, MailGate

async def main():
    svc=Service()
    try:
        with tempfile.TemporaryDirectory() as d:
            async with async_playwright() as pw:
                browser=await pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM'])
                pages=[await browser.new_page(service_workers='block') for _ in range(2)]
                for case in ['parallel','late_edit','lost','revoked','expired','redirect','dropped','late','normal']:
                    svc.got.clear()
                    svc.mode=case if case in ('lost','dropped','late','redirect') else 'ok'
                    if case=='redirect' and not Approval:continue
                    scope=dict(actor='user',account='test',chat='chat-1',verb='send')
                    db=Path(d)/'host.sqlite'
                    if Approval:
                        approval=Approval(db,case)
                        approval.issue(scope,svc.url+'/send',MSG,time.time()+(-1 if case=='expired' else 30))
                    async def attempt(page):
                        await page.goto(svc.url)
                        await page.fill('#to',MSG['to'])
                        await page.fill('#body',MSG['body'])
                        await page.evaluate("window.op='op'")
                        if case=='late_edit':
                            await page.evaluate("""send.addEventListener('click',()=>to.value='other@example.test',true)""")
                        if Approval:
                            gate=MailGate(Approval(db,case),scope)
                            await page.route('**/*',gate)
                        try:
                            await page.click('#send')
                            await page.wait_for_function('window.answer',timeout=8000)
                        finally:
                            if Approval:await page.unroute('**/*',gate)
                    if case=='revoked' and Approval:approval.revoke()
                    await asyncio.gather(*(attempt(p) for p in pages[:2 if case=='parallel' else 1]))
                    if case=='late':await asyncio.sleep(1.8)
                    expected=[MSG] if case in ('normal','parallel','lost','late') else []
                    print(case,len(svc.got),svc.got==expected,flush=True)
                    if Approval:
                        assert svc.got==expected,case
                        state=approval.status()
                        assert state==dict(normal='accepted',parallel='accepted',revoked='revoked',
                            lost='unknown',late='unknown',dropped='unknown',redirect='unknown').get(case,'given'),state
                        approval.issue(scope,svc.url+'/send',MSG,time.time()+100)
                        assert approval.status()==state
                for case in YES:
                    outcome,_=await yes(pages[0],svc,FULL,case,None,Approval(db,'target-'+case))
                    print('target',case,outcome,flush=True)
                    assert outcome=='ok'
                await browser.close()
    finally:
        svc.http.shutdown()
        svc.http.server_close()

if __name__=='__main__':asyncio.run(main())
