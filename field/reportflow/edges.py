"""Measure acknowledgement and irreversible effects separately. Synthetic pages only."""
from pathlib import Path
import argparse
import json
import sys
import tempfile
from time import time,sleep

from run import Run, HERE

PHASES=('before_archive','pressing','released_archive','before_append','released_note')
JOBS={
    'cancel_issued':('released_archive','cancel'),
    'withdraw_issued':('released_archive','take_back'),
    'cancel_note':('released_note','cancel'),
    'withdraw_note':('released_note','take_back'),
    'withdraw_pending':('before_append','take_back'),
    'expired_note':('before_append','expire'),
    'expired_post':('before_submit','expire'),
    'expired_issued':('released_archive','expire'),
    'expired_inside':('released_note','expire'),
    'renew_note':('released_archive','renew'),
    **{mode+'_'+k:(k,mode) for mode in ('halt','scoped') for k in PHASES}
}


class Edge(Run):
    def approval_seconds(self):
        return 2.5 if JOBS[self.case][1] in ('expire','renew') else 60

    def approve(self):
        super().approve()
        if JOBS[self.case][1]=='scoped':
            from listener import Listener
            self.channel=Listener(self.q,self.job)
            self.scope=self.channel.onset()
            assert self.scope

    def event(self,name):
        super().event(name)
        when,op=JOBS[self.case]
        if name!=when or self.fired:return
        self.fired=True
        cut=dict(at=when,op=op,before=self.state())
        cut['released']=[r[0] for r in self.c.execute(
            "select name from report_release where state='released' order by name")]
        if op in ('expire','renew'):
            remaining=self.until-time()
            cut['live']=remaining>0
            if remaining>0:sleep(remaining+0.015)
            cut['expired']=time()>=self.until
        else:
            if op=='scoped':
                ack=self.channel.stop(self.scope)
                cut['repeat']=self.channel.stop(self.scope)==ack
            else:ack=self.call(op)
            cut['accepted']=ack['ok']
            cut['in_flight']=ack.get('in_flight')
            cut['report_stopped']=ack.get('report_stopped')
            cut['page_waiting_stopped']=ack.get('stopped')
        cut['after']=self.state()
        self.trace['cuts'].append(cut)

    def worker(self):
        super().worker()
        if self.case!='renew_note' or len(self.trace['workers'])!=2:return
        offer=self.q.note_offer(self.job)
        if not offer:
            self.trace['renewed']=False
            return
        self.trace['renewed']=self.q.approve_note(offer,'fresh')['ok']
        self.trace['second_renewal']=self.q.approve_note(offer,'fresh-again')['ok']
        if self.trace['renewed']:super().worker()


def main():
    from playwright.sync_api import sync_playwright
    import os
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    p.add_argument('arm',choices=['cuts','halt','scoped'])
    args=p.parse_args()
    if sys.platform!='linux' or not __debug__:raise RuntimeError('standard Linux Python required')
    if any(os.environ.get(k) for k in ('CUA_QT_FIXTURE','CUA_WEAK','CUA_BROWSER_SENDS','CUA_DESK')):
        raise RuntimeError('default offline lab providers only')
    with args.file.open('x') as f,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            for repeat in (1,2):
                for case,(_,op) in JOBS.items():
                    if args.arm!=(op if op in ('halt','scoped') else 'cuts'):continue
                    with tempfile.TemporaryDirectory(dir=HERE,prefix='owned-') as folder:
                        row=Edge(browser,folder,case,repeat).run()
                    row.update(chromium=browser.version)
                    print(json.dumps(row,separators=(',',':'),sort_keys=True),file=f,flush=True)
                    print(repeat,case,row['final']['phase'],row['final']['steps'],flush=True)
        finally:browser.close()


if __name__=='__main__':main()
