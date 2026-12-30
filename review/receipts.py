"""Regrade bundled observations. Never launch a browser, model or desktop driver."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
def checks():
    yield "spoken","polarity.tsv","polarity_score.py"
    yield 'spoken','contrast.tsv','grade_contrast.py'
    yield 'reportflow',None,'check_portable.py','portable_after.jsonl'
    for arm in ('before','after'):
        yield 'editor',f'post_{arm}.json','post_score.py',f'post_{arm}.jsonl',f'../reportflow/post_{arm}.jsonl'
    yield 'panels',None,'check_post.py','post_status.jsonl'
    yield 'reportflow','join_cuts.json','check_join.py','join_cuts.jsonl'
    yield 'editor','join_receiver.json','check_receiver.py','join_receiver.jsonl'
    yield 'reportflow',None,'late_status.py','late_status.jsonl'
    for folder,source in [('holdout','raw'),('icons','raw'),('studio','raw'),('editor','jobs'),
                          ('relay','raw'),('spoken','raw')]:
        yield folder,'results.json','score.py' if folder!='relay' else 'audit.py',source
    for panel in ('finals','tabs','audio'):
        yield 'landing',panel+'.json','score.py',panel
    yield 'landing','checked.json','check_worker.py','worker'
    yield 'holdout','cost.json','inspect_results.py','raw','results.json'
    yield 'icons','reads.json','reads.py','raw','bounds'
    yield 'spoken','timing.json','score.py','raw','--segments'
    yield 'spoken','continuous.json','check_continuous.py','raw'
    yield 'locale','contrast.json','contrast.py','raw'
    yield 'relay','windows.json','check_windows.py','window-receipts.jsonl'
    yield 'relay','serial.json','check_serial.py','serial.jsonl'
    yield 'reportflow','summary.json','verify.py','.'
    yield 'mosaic','questions.json','check_questions.py','questions.jsonl'
    yield 'access','target_poll.json','target_poll.py','--check','target_poll.jsonl'
    yield 'access','phase.json','target_poll.py','--check','phase.jsonl','phase'
    yield 'reportflow',None,'check_durable.py'
    yield 'stream',None,'quality.py'
    yield 'stream',None,'summary.py','raw'
    yield 'review','../field/studio/recount.json','recount_offline.py'
def main():
    failures=[]
    for i,(name,expected,script,*args) in enumerate(checks(),1):
        base=Path('review') if name=='review' else Path('field')/name
        params=[s if s.startswith('--') or s=='phase' else str(base/s) for s in args]
        r=subprocess.run([sys.executable,'-S','-B',str(base/script),*params],cwd=ROOT,capture_output=True,timeout=120)
        if r.returncode or (expected and r.stdout!=(ROOT/base/expected).read_bytes()):
            failures.append(str(base/(expected or script)))
            print('FAIL',failures[-1],r.stderr.decode()[-420:] or 'output differs',flush=True)
    print(i-len(failures),'passed of',i)
    return int(bool(failures))
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    sys.exit(main())
