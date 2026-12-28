"""Pinned CUA fixture only. Only change the two-device scheduling in yes()."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from pathlib import Path
import hashlib,asyncio,time,threading,json
from playwright.async_api import async_playwright
src=Path('control/control.py').read_text()
base=src[src.index('RULES=dict('):src.index('SECRET=')]+src[src.index("PAGE='''"):src.index("class Desk:")]
fn=src[src.index('MSG=dict('):src.index('def lost(')]
old="    await go()\n    if case=='two_devices_say_yes':await go()"
assert old in fn
exec(base+fn)
exec(fn.replace(old,'    await asyncio.gather(go(),go())').replace('async def yes(','async def concurrent('))
exec(fn.replace(old,"    async def stagger():\n        await passed.wait()\n        await go()\n    passed=asyncio.Event()\n    await asyncio.gather(go(),stagger())").replace("        await page.fill('#to'","        if not passed.is_set():\n            passed.set()\n            await asyncio.sleep(.25)\n        await page.fill('#to'").replace("async def yes(","async def staggered("))
async def run():
 svc=Service()
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
  p=await b.new_page()
  for call in (yes,concurrent,staggered):
   for i in range(5):
    verdict=await call(p,svc,FULL,'two_devices_say_yes',None)
    print(call.__name__,i,verdict,len(svc.got))
  await b.close()
 svc.http.shutdown()
asyncio.run(run())
