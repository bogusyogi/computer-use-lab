"""One request per local connection. These channels belong to one disposable operator."""
import json,socket,socketserver,threading,sys,os
from contextlib import contextmanager
from device import decode,failure

class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(5)
        try:
            line=self.rfile.readline(16385)
            if not line.endswith(b'\n'):raise ValueError
            q=decode(line)
        except (TimeoutError,ValueError,RecursionError):
            reply=failure(None,'framing')
        else:
            reply=self.server.device.call(q)
        try:self.wfile.write(json.dumps(reply).encode()+b'\n')
        except BrokenPipeError:pass

@contextmanager
def service(device,path):
    with socketserver.ThreadingUnixStreamServer(str(path),Handler) as server:
        server.device=device
        t=threading.Thread(target=lambda:server.serve_forever(poll_interval=.02))
        t.start()
        try:yield
        finally:
            server.shutdown()
            t.join()
            os.unlink(path)
def rpc(path,msg):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(20)
        s.connect(str(path))
        s.sendall(msg if isinstance(msg,bytes) else json.dumps(msg).encode()+b'\n')
        s.shutdown(socket.SHUT_WR)
        return decode(s.makefile('rb').readline())
def emit(value):print(json.dumps(value),flush=True)
def serve_mcp(path):
    ready=False
    for line in sys.stdin.buffer:
        msg=decode(line)
        method=msg['method']
        if method=='notifications/initialized':
            ready=True
            continue
        response=dict(jsonrpc='2.0',id=msg['id'])
        if method=='initialize':
            value=dict(protocolVersion='2025-06-18',capabilities={'tools':{}},serverInfo=dict(name='lab',version='12'))
        elif method=='ping':value={}
        elif ready and method=='tools/list':
            value=dict(tools=[dict(name='device',description='Send one Protocol 3 request to this isolated task.',
                inputSchema={'type':'object','properties':{'call':{'type':'object'}},'required':['call'],'additionalProperties':False})])
        elif ready and method=='tools/call' and msg['params']['name']=='device' and set(msg['params']['arguments'])=={'call'}:
            result=rpc(path,msg['params']['arguments']['call'])
            value=dict(isError='error' in result,content=[dict(type='text',text=json.dumps(result))])
        else:
            emit(dict(**response,error={'code':-32601,'message':'Unsupported method'}))
            continue
        emit(dict(**response,result=value))
if __name__=='__main__':
    flavor,path=sys.argv[1:]
    if flavor=='mcp':serve_mcp(path)
    elif flavor=='cli':
        for msg in sys.stdin.buffer:emit(rpc(path,msg))
    else:raise ValueError(flavor)
