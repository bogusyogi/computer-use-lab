"""Does recovery separate 'never released', 'unproved', and 'happened but no longer visible'?"""
from pathlib import Path
import argparse
import json
import os
import sys
import tempfile

from run import Run,HERE
from score import grade

PANEL=('exit_sending_archive','exit_before_append','replace','restore','ordinary',
       'append_edit','exit_after_archive','exit_after_save')


class Measured(Run):
    def worker(self):
        super().worker()
        if len(self.trace['workers'])>=2 and self.case=='restore':
            # Independent observation by a supervisor holding a receipt capability.
            # The worker gets no additional authority from this diagnostic.
            record=self.catalogue.receiver.history('r18',self.catalogue.expected)
            self.trace.setdefault('historical',[]).append(record)


def check(rows):
    assert sorted((r['case'],r['repeat']) for r in rows)==sorted((k,i) for k in PANEL for i in (1,2))
    out=dict(n=len(rows),met=0,never_released=0,provider_held=0,uncertain=0,
             supervisor_historical=0,duplicate=0,extra=0,complete=0)
    for r in rows:
        case=r['case']
        a=grade(r)
        final=r['final']
        out['met']+=a['exact']
        out['complete']+=a['full']
        out['duplicate']+=a['duplicate']
        out['extra']+=a['extra_archive']+a['extra_note']
        out['uncertain']+=a['unresolved']
        if case=='restore':
            assert a['partial'] and a['unresolved'] and final['visible']==[]
            assert all(x==dict(recorded=True,visible=False,same_operation=False) for x in r['historical'])
            out['supervisor_historical']+=1
        if case in ('exit_sending_archive','exit_before_append'):
            step='archive' if case=='exit_sending_archive' else 'save'
            held='not sent' if step=='archive' else 'not done'
            out['never_released']+=r['permits'][step]=='sealed' and final['steps'][step]==held
        if case=='replace':
            out['provider_held']+=final['steps']['save']=='not done'
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    if args.check:
        print(json.dumps(check([json.loads(row) for row in args.file.read_text().splitlines()]),sort_keys=True,indent=1))
        return
    from playwright.sync_api import sync_playwright
    if sys.platform!='linux' or not __debug__:raise RuntimeError('use standard Linux Python')
    if any(os.environ.get(k) for k in ('CUA_QT_FIXTURE','CUA_WEAK','CUA_BROWSER_SENDS','CUA_DESK')):
        raise RuntimeError('default offline scope required')
    with args.file.open('x') as out,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            for repeat in (1,2):
                for case in PANEL:
                    with tempfile.TemporaryDirectory(dir=HERE,prefix='owned-') as folder:
                        row=Measured(browser,folder,case,repeat).run()
                    row['chromium']=browser.version
                    print(json.dumps(row,separators=(',',':'),sort_keys=True),file=out,flush=True)
                    print(repeat,case,row['final']['steps'],flush=True)
        finally:browser.close()


if __name__=='__main__':main()
