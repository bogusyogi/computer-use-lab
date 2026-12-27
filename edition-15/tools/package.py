"""Write SHA256SUMS for this folder, then a byte-reproducible ZIP of exactly the listed files.

python3 -B tools/package.py OUTPUT.zip
"""
import hashlib,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(out):
    files=sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='SHA256SUMS')
    assert not any(p.is_symlink() for p in ROOT.rglob('*'))
    (ROOT/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256((ROOT/f).read_bytes()).hexdigest()}  {f}\n' for f in files))
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,'w') as z:
        for f in sorted([*files,'SHA256SUMS']):
            i=zipfile.ZipInfo('Computer-Use-Edition-15/'+f,(1980,1,1,0,0,0))
            i.compress_type=zipfile.ZIP_DEFLATED
            i.external_attr=0o100644<<16
            z.writestr(i,(ROOT/f).read_bytes(),compresslevel=9)
    data=Path(out).read_bytes()
    print(len(files)+1,'files',len(data),'bytes',hashlib.sha256(data).hexdigest())
if __name__=='__main__':main(sys.argv[1])
