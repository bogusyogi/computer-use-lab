"""Local transport. The first line authenticates a principal. Every later line is one Protocol 3 request."""
import json,os,socket,socketserver,struct,sys,threading
from contextlib import contextmanager
from device import decode,failure
def peer_uid(sock):
    if sys.platform!='linux':return os.getuid()   # Lab service is qualified on Linux only.
    return struct.unpack('3i',sock.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]
class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(30)
        try:
            who,serve,d=None,None,self.server.device
            if peer_uid(self.connection)==os.getuid():
                auth=decode(self.rfile.readline(16385))
                # The first line picks one role for the whole connection.
                if type(auth)==dict and set(auth)=={'token'}:who,serve=d.principal(auth['token']),d.call
                elif type(auth)==dict and set(auth)=={'operator_token'}:who,serve=d.operator_name(auth['operator_token']),d.operator
            if who is None:return self.reply(failure(None,'unauthenticated'))
            while line:=self.rfile.readline(16385):
                if not line.endswith(b'\n'):raise ValueError
                self.reply(serve(who,decode(line)))
        except (ValueError,RecursionError):self.reply(failure(None,'framing'))
        except (TimeoutError,BrokenPipeError,ConnectionResetError):pass
    def reply(self,r):
        self.wfile.write(json.dumps(r).encode()+b'\n')
        self.wfile.flush()
class Server(socketserver.ThreadingUnixStreamServer):
    daemon_threads=True
    request_queue_size=64
@contextmanager
def service(device,path):
    if os.path.exists(path):os.unlink(path)   # The ledger lock already proves the previous owner is gone.
    with Server(str(path),Handler) as server:
        os.chmod(path,0o600)
        server.device=device
        t=threading.Thread(target=lambda:server.serve_forever(poll_interval=.02),daemon=True)
        t.start()
        try:yield server
        finally:
            server.shutdown()
            t.join()
class Client:
    def __init__(self,path,token,timeout=30):
        self.s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.s.settimeout(timeout)
        self.s.connect(str(path))
        self.r=self.s.makefile('rb')
        self.s.sendall(json.dumps(dict(token=token)).encode()+b'\n')
    def send(self,q):self.s.sendall((q if isinstance(q,bytes) else json.dumps(q).encode())+b'\n')
    def read(self):
        line=self.r.readline()
        if not line:raise ConnectionError('service closed')
        return decode(line)
    def __call__(self,q):
        self.send(q)
        return self.read()
    def close(self):
        self.r.close()
        self.s.close()
if __name__=='__main__':
    # CLI bridge. The token arrives in the environment, never in argv.
    c=Client(sys.argv[1],os.environ['CU_TOKEN'])
    for line in sys.stdin.buffer:print(json.dumps(c(decode(line))),flush=True)
