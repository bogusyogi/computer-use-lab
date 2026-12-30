"""Pair both possible answers with the same observed duplicate cards."""
import json,sys
from pathlib import Path
from trial import source,Surface,Hold,choose,sync_playwright

class Check(Surface):
    def question(self):
        flags=[]
        for key in self.trace['candidates']:
            for n in range(4):
                if self.current!=n:self.move(n)
                rows=[v for v in self.view() if v[1]==key]
                if rows:
                    try:self.locate(rows[0][0],key,False)
                    except Hold as e:
                        if str(e)!='covered':raise
                        flags.append(False)
                    else:flags.append(True)
                    break
            else:raise Hold('stale')
        self.trace['available']=flags
        if not any(flags) or (self.strict and not all(flags)):raise Hold('defer')
        return super().question()

def run(out):
    cases,answers=source()
    with sync_playwright() as pw,out.open('x') as f:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        for task in cases:
            if not task['key'].startswith('covered.') or not task['key'].endswith('.double'):continue
            for arm in ('ask','any','all'):
                for key in answers[task['key']]['ids']:
                    reply=next(x['position'] for x in task['cards'] if x['id']==key)
                    env=(Surface if arm=='ask' else Check)(b,task,dict(reply=reply),None)
                    env.strict=arm=='all'
                    try:status=choose(env,task['word'],'structured')
                    except Hold as e:status=str(e)
                    print(json.dumps(env.finish()|dict(case=task['key'],arm=arm,goal=key,status=status)),file=f,flush=True)
        b.close()
if __name__=='__main__':run(Path(sys.argv[1]))
