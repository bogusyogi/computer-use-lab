import json,sys
from pathlib import Path
def check(path):
    cases=set('ordinary existing duplicate unterminated empty crlf early_change invalid blank later_change later_removal later_duplicate later_replacement'.split())
    for r in map(json.loads,Path(path).read_text().splitlines()):
        name=r['case']
        cases.remove(name)
        rejected=name in ('early_change','invalid','blank','duplicate')
        assert r['refused']==rejected and r['ack']!=rejected,name
        want=r['before']
        if not rejected and name!='existing':
            want+=('' if not want or want.endswith('\n') else '\n')+'NW-2042\n'
        assert r['written']==want,name
        assert r['verified']==(not rejected and not name.startswith('later_')),name
    assert not cases,cases
    print('13 generic file cases checked')
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    check(sys.argv[1])
