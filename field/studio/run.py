"""Fresh page, local sink, recorded counters. Requires a sandbox-capable headless Chromium."""
import argparse
import base64
from hashlib import sha256
import importlib.metadata as packages
import json
from pathlib import Path
import platform
import sqlite3
from time import monotonic_ns

from playwright.sync_api import sync_playwright
from cards import ROOT, NAMES, OPERATIONS, deck, manifest, reference
from controller import solve

JS=(ROOT/'bench.js').read_text()
HTML="""<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<style>body{font:14px sans-serif}h2{margin:3px}button{margin:3px}div{display:inline-block}</style>
<body></body>"""
GOALS=dict(legend='Right',title='April',reveal=371,format=True,put='Finch:chip7:ochre',
           preference=True,export='report-7',select=371)


def line(row):
    return json.dumps(row,sort_keys=True,separators=(',',':'))


class Surface:
    def __init__(self,context,fixture):
        self.db=sqlite3.connect(':memory:',isolation_level=None)
        self.db.execute('create table effects(seq integer primary key, op, owner, value)')
        self.t=dict(inspect=[],observations=0,prompts=[],requests=0,presses=0,assets=[],crops=[],role_checks=0)
        self.context=context
        self.context.set_offline(True)
        self.context.route('**/*',self.refuse)
        self.p=context.new_page()
        self.p.set_default_timeout(2500)
        self.p.expose_function('recordEvent',self.record)
        self.p.set_content(HTML)
        self.p.evaluate(JS,fixture)
        self.had_barrier=False

    def refuse(self,route):
        self.t['requests']+=1
        route.abort()

    def record(self,event):
        self.db.execute('insert into effects(op,owner,value) values(?,?,?)',event)

    def proof(self):
        # SQLite stores True as 1. Convert only the declared boolean fields.
        return [[k,w,bool(v) if k in ('format','preference') else v]
                for k,w,v in self.db.execute('select op,owner,value from effects order by seq')]

    def sections(self):
        return self.p.get_by_role('heading').all_inner_texts()

    def observe(self,key):
        if not self.had_barrier:self.t['inspect'].append(key)
        self.t['observations']+=1
        return self.p.evaluate('key=>window.inspectSection(key)',key)

    def barrier(self):
        self.had_barrier=True
        self.p.evaluate('()=>window.changeAfterRead()')

    def seek(self,key):
        self.p.evaluate('key=>window.refreshRow(key)',key)

    def approve(self,intent):
        self.t['prompts'].append(list(intent))

    def asset(self):
        content=self.p.locator('#sample').evaluate("canvas=>canvas.toDataURL()")
        data=base64.b64decode(content.split(',')[1],validate=True)
        self.t['assets'].append(len(data))
        return data

    def crop(self):
        region=self.p.locator('#sample').bounding_box()
        if not region or (region['width'],region['height'])!=(12,12):raise ValueError('scope')
        data=self.p.screenshot(clip=region,scale='css')
        self.t['crops'].append([region,len(data)])
        return data

    def press(self,desc):
        group=self.p.get_by_role('group',name=desc['owner'],exact=True)
        button=group.get_by_role('button',name=desc['name'],exact=True)
        self.t['role_checks']+=1
        if button.count()!=1 or not button.is_enabled():return 'rejected'
        if desc['op']=='put' and self.t['prompts']!=[[desc['owner'],desc['tray']+':'+desc['content']]]:
            return 'rejected'
        if not self.p.evaluate('d=>window.pin(d)',desc):return 'rejected'
        self.t['presses']+=1
        button.click()
        return self.p.evaluate('()=>window.ack()')

    def grade(self):
        return self.p.evaluate('()=>window.grade()')


def prepare(browser,names):
    hints={}
    for family in names:
        order,home=deck(family,1)
        with browser.new_context(service_workers='block') as context:
            practice=Surface(context,dict(names=order,home=home,op='practice'))
            choices={}
            for section in practice.sections():
                for key in practice.observe(section):
                    if key in choices:raise ValueError(key)
                    choices[key]=section
            assert set(choices)==set(OPERATIONS) and not practice.proof() and not practice.t['requests']
            hints[family]=dict(practice=choices,rule=[family,1,'title','custom-title'],
                               setup_sections=practice.t['inspect'])
            practice.db.close()
    return hints


def measure(browser,r,arm,knowledge):
    app,b,op=r['app'],r['build'],r['op']
    order,home=deck(app,b)
    request=dict(app=app,build=b,op=op,owner='North',want=GOALS.get(op),capture=r['capture'])
    hint=knowledge['practice'][op] if arm in ('learned','qualified') else None
    rule=knowledge['rule'] if arm=='qualified' else None
    row=dict(unit=r['id'],arm=arm,hint=hint)
    start=monotonic_ns()
    client=None
    try:
        with browser.new_context(service_workers='block',viewport={'width':900,'height':670},device_scale_factor=1) as c:
            client=Surface(c,dict(names=order,home=home,op=op,alt=r['variant'],clip=r['clip']))
            before=client.grade()
            row['initial']=sha256(line([r['id'],before,home,r['clip'],client.proof()]).encode()).hexdigest()
            try:
                row['result'],row['answer']=solve(request,client,hint,rule,4 if arm=='full' else 2)
            finally:
                row.update(client.t)
                row['after']=client.grade()
                row['effects']=client.proof()
    except Exception as exc:
        row.update(error=type(exc).__name__,result='error',answer=None)
    finally:
        if client:client.db.close()
    row['elapsed_us']=(monotonic_ns()-start)//1000
    return row


def run():
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    p.add_argument('--chromium',default='/usr/bin/chromium')
    p.add_argument('--mode',choices=['freeze','pilot','trial'],default='trial')
    a=p.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.chromium,chromium_sandbox=True,headless=True)
        if a.mode=='freeze':
            with a.output.open('x') as f:print(line(prepare(browser,NAMES)),file=f)
        else:
            pilot=a.mode=='pilot'
            rows=manifest(pilot)
            if not pilot:
                assert [r|{'grade':reference(r)} for r in rows]==json.loads((ROOT/'manifest.json').read_text())
                hints=json.loads((ROOT/'practice.json').read_text())
            else:
                hints=prepare(browser,['Birch','Dawn'])
            a.output.mkdir()
            meta=dict(python=platform.python_version(),browser=browser.version,
                      playwright=packages.version('playwright'),pillow=packages.version('Pillow'),
                      mode=a.mode,units=len(rows))
            (a.output/'meta.json').write_text(line(meta)+'\n')
            for i,r in enumerate(rows):
                for arm in r['arms']:
                    result=measure(browser,r,arm,hints[r['app']])
                    with (a.output/('card%02d.jsonl'%r['card'])).open('a') as f:print(line(result),file=f)
                    if 'error' in result:print(r['id'],arm,result['error'],flush=True)
                if (i+1)%20==0:print(i+1,'of',len(rows),flush=True)
        browser.close()


if __name__=='__main__':run()
