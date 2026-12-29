"""Admission and confirmation on real ephemeral Linux files. Never open another file."""
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'journey'))
from adapters import LockedDocument
from desk import seen
from save_evidence import Signal

CASES={'fresh':'NW-2042','single':'NW-2042','double':'NW-2042','locked':'NW-2042',
       'changed':'NW-2042','two_lines':'NW-2042\nMeeting','blank':'','space':'   ',
       'ending':'NW-2042\n','other_edit':'NW-2042','unicode':'Ångström 東京',
       'busy_then_read':'NW-2042','no_newline':'NW-2042'}


def test(name,ref):
    with TemporaryDirectory(dir=HERE) as folder,ExitStack() as entered:
        path=Path(folder)/'note'
        seed='Draft'+('' if name=='no_newline' else '\n')
        path.write_text(seed+'NW-2042\n'*{'single':1,'double':2}.get(name,0))
        provider=LockedDocument(path,seen(path))
        if name in ('locked','busy_then_read'):
            lock=entered.enter_context(path.open('rb'))
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        if name=='changed':
            path.rename(Path(folder)/'old')
            path.write_text('Replacement\n')
        if name=='other_edit':
            with path.open('a') as f:f.write('A later edit\n')
        initial=path.read_text()
        before=provider.confirm_saved(ref)
        reply=provider.add(ref)
        if name=='busy_then_read':fcntl.flock(lock,fcntl.LOCK_UN)
        after=provider.confirm_saved(ref)
        text=path.read_text()
        want=name in ('fresh','other_edit','single','no_newline','unicode')
        desired=(initial.rstrip('\n')+'\n'+ref+'\n' if want and name!='single' else initial)
        return dict(name=name,ref=ref,initial=initial,prior=before,
                    answer=reply.value if isinstance(reply,Signal) else reply,
                    refused=reply is Signal.REFUSED,confirmed=after,final=text,expected=desired,
                    success=reply=='' and after,expect_success=want,unexpected_change=text!=desired,
                    false_success=reply=='' and not want,
                    exact=(text==desired and after==want and (reply=='' if want else reply is Signal.REFUSED)))


if __name__=='__main__':
    if sys.platform!='linux':raise RuntimeError('run on Linux')
    rows=[test(k,v) for k,v in CASES.items()]
    print(json.dumps(rows,sort_keys=True,indent=1,ensure_ascii=False))
