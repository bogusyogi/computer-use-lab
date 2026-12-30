"""Run the generic closed-file provider directly on isolated local files."""
import hashlib,inspect,json,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/'journey'))
from adapters import Document,Signal

def run(d,case):
    path=d/'note'
    ref='NW-2042'
    start=b'Agenda\n'
    line=(ref+'\n').encode()
    if case=='existing':start+=line
    if case=='duplicate':start+=line*2
    if case=='unterminated':start=b'Agenda'
    if case=='empty':start=b''
    if case=='crlf':start=b'Agenda\r\n'
    path.write_bytes(start)
    base=hashlib.sha256(start).hexdigest()
    doc=Document(path,base) if 'base' in inspect.signature(Document).parameters else Document(path)
    if case=='early_change':path.write_bytes(b'Edited\n')
    if case=='invalid':ref='Two\nlines'
    if case=='blank':ref='  '
    before=path.read_bytes()
    result=doc.add(ref)
    first=path.read_bytes()
    if case=='later_change':path.write_bytes(b'Changed\n'+line)
    if case=='later_removal':path.write_bytes(start)
    if case=='later_duplicate':path.write_bytes(first+line)
    if case=='later_replacement':
        other=d/'copy'
        other.write_bytes(first)
        other.replace(path)
    final=path.read_bytes()
    verify=getattr(doc,'confirm_saved',None)
    decision=(verify(ref) is True if result=='' and callable(verify) else result=='')
    assert path.read_bytes()==final
    return dict(case=case,ack=result=='',refused=result is Signal.REFUSED,verified=decision,
                before=before.decode(),written=first.decode(),final=final.decode())
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    for case in ('ordinary','existing','duplicate','unterminated','empty','crlf','early_change','invalid','blank',
                 'later_change','later_removal','later_duplicate','later_replacement'):
        with tempfile.TemporaryDirectory(dir=root) as d:
            print(json.dumps(run(Path(d),case)))
