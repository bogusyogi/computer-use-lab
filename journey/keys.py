"""Who may call the service.   python3 -B journey/keys.py

Fails first: before this, any program on the computer, and any web page open in a browser on it, could start and allow jobs.
SECOND_USER=name also tries as another user of the same computer, through sudo (GitHub's Linux machines).
"""
import json,os,socket,subprocess,sys,tempfile,time,urllib.error,urllib.request
from pathlib import Path
H=Path(__file__).parent
def post(port,key=None,**head):
    d=json.dumps(dict(call='begin',request=os.urandom(4).hex(),goal=dict(site='http://127.0.0.1:9/',report='x',document='/x'))).encode()
    if key:head['Authorization']='Bearer '+key
    try:return json.loads(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}',d,{k.replace('_','-'):v for k,v in head.items()}),timeout=10).read())
    except urllib.error.HTTPError as e:return dict(ok=False,code=e.code)
def main():
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    with tempfile.TemporaryDirectory() as d:
        os.chmod(d,0o755);db=f'{d}/record.db';p=subprocess.Popen([sys.executable,'-B',str(H/'service.py'),'serve',db,str(port)],stderr=subprocess.DEVNULL,env=dict(os.environ,CUA_BROWSER='http://127.0.0.1:9'))
        try:
            for _ in range(100):
                try:socket.create_connection(('127.0.0.1',port),1).close();break
                except OSError:time.sleep(.05)
            f=Path(db+'.key');key=f.read_text() if f.exists() else None;jobs=lambda:__import__('sqlite3').connect(db).execute('select count(*) from jobs').fetchone()[0]
            out=dict(no_key=not post(port)['ok'],wrong_key=not post(port,'x'*43)['ok'],web_page=not post(port,Origin='http://evil.example',Content_Type='text/plain')['ok'],web_page_that_has_the_key=not post(port,key or 'x',Origin='http://evil.example')['ok'],
                other_name=not post(port,key or 'x',Host='evil.example')['ok'],nothing_started=jobs()==0,key_is_private=bool(key) and f.stat().st_mode&0o77==0,record_is_private=Path(db).stat().st_mode&0o77==0)
            if u:=os.environ.get('SECOND_USER'):
                for n in(f,db):out[f'second_user_cannot_read_{Path(n).suffix[1:]}']=subprocess.run(['sudo','-u',u,'cat',str(n)],capture_output=True).returncode!=0
            out['right_key_works']=post(port,key)['ok']
        finally:p.kill();p.wait()
    print(json.dumps(out,indent=1));return not all(out.values())
if __name__=='__main__':sys.exit(main())
