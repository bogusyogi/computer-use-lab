"""Chromium handoff at the actual mail route, including an unresolved HTTP response."""
import argparse
import asyncio
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.async_api import async_playwright
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'control'))
from control import MSG, PAGE
from wire import Approval, MailGate

SCOPE = dict(actor='user', account='test', chat='chat-1', verb='send')


async def trial(browser, root, mode):
    arrived, release = threading.Event(), threading.Event()
    received = []

    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header('Content-Type','text/html')
            self.end_headers()
            self.wfile.write(PAGE.encode())

        def do_POST(self):
            received.append((self.path, json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
            if mode != 'before_claim' and len(received) == 1:
                arrived.set()
                release.wait(12)
                self.close_connection = True  # deliberately lose only the first reply
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'sent')

    srv = ThreadingHTTPServer(('127.0.0.1',0), Receiver)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    addr = f'http://127.0.0.1:{srv.server_port}'
    host = root/'host.db'
    restored = root/'restored.db'
    old = Approval(host, 'one')
    old.issue(SCOPE, addr+'/send', MSG, time.time()+120)
    first_epoch = old.transfer() if mode == 'before_claim' else None
    if mode == 'rolled_back':
        shutil.copyfile(host, restored)  # closed database before the first claim
    new = Approval(restored if mode == 'rolled_back' else host, 'one')
    pages = []
    try:
        for grant in (old,new):
            page = await browser.new_page(service_workers='block')
            pages.append(page)
            await page.goto(addr)
            await page.fill('#to',MSG['to'])
            await page.fill('#body',MSG['body'])
            await page.evaluate("window.op='op'")
            if grant is old:
                await page.route('**/*',MailGate(grant,SCOPE,owner_epoch=first_epoch))
        first, second = pages
        if mode == 'before_claim':
            transfer = new.transfer()
            await first.click('#send')
            await first.wait_for_function('window.answer')
        else:
            await first.click('#send')
            if not await asyncio.to_thread(arrived.wait, 3):
                raise RuntimeError('first POST did not reach receiver')
            transfer = new.transfer() if mode == 'outside' else None
        await second.route('**/*',MailGate(new,SCOPE,owner_epoch=transfer))
        earlier = len(received)
        pending = await first.evaluate('!window.answer')
        await second.click('#send')
        await second.wait_for_function('window.answer',timeout=4000)
        still_pending = await first.evaluate('!window.answer')
        release.set()
        await first.wait_for_function('window.answer')
        actual = dict(transfer=transfer, before_replacement=earlier, received=len(received),
                      overlap=pending and still_pending, first=await first.evaluate('window.answer'),
                      second=await second.evaluate('window.answer'), state=new.status(),
                      correct_payload=all(x==('/send',MSG) for x in received))
        expected = dict(transfer=2 if mode=='before_claim' else None,
                        before_replacement=0 if mode=='before_claim' else 1,
                        received=2 if mode=='rolled_back' else 1,
                        overlap=mode!='before_claim', first='lost',
                        second='lost' if mode=='outside' else 'sent',
                        state='unknown' if mode=='outside' else 'accepted', correct_payload=True)
        print(json.dumps(dict(mode=mode, chromium=browser.version, expected=expected,
                              actual=actual, passed=actual==expected)),flush=True)
        return actual==expected
    finally:
        release.set()
        for p in pages:
            await p.context.close()
        srv.shutdown()
        srv.server_close()


async def main():
    modes=('rolled_back','outside','before_claim')
    parser=argparse.ArgumentParser()
    parser.add_argument('--case',choices=modes)
    case=parser.parse_args().case
    results=[]
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM'])
        for mode in ([case] if case else modes):
            with tempfile.TemporaryDirectory() as d:
                results.append(await trial(browser,Path(d),mode))
        await browser.close()
    return int(not all(results))


if __name__=='__main__':
    sys.exit(asyncio.run(main()))
