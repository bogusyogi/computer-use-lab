"""An opt-in local producer for the public save evidence contract. No dialog commands."""
from dataclasses import asdict
import json
from pathlib import Path
import socket
from uuid import uuid4

from save_evidence import Query,Evidence,Signal


class ReviewDocument:
    save_profile='lab-editor-inspect-v1'

    def __init__(self,job,path,identity):
        self.job=job
        self.path=path
        self.identity=identity

    def exchange(self,verb,query):
        if (type(query) is not Query or query.job!=self.job or query.document!=self.path or
                query.identity!=self.identity or query.reference!='NW-2042' or
                not all(type(s) is str and s for s in asdict(query).values())):
            return None
        path=Path(self.path)
        if (path.name!='notes' or path.parent.parent!=Path(__file__).resolve().parent or
                not path.parent.name.startswith('desk-')):
            return None
        packet=dict(op=verb,**asdict(query))
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
            s.settimeout(6)
            s.connect(str(path.parent/'review.sock'))
            s.sendall(json.dumps(packet,separators=(',',':')).encode()+b'\n')
            with s.makefile('rb') as f:
                line=f.readline(4097)
        if not line or len(line)>4096 or not line.endswith(b'\n'):return None
        try:reply=json.loads(line)
        except (UnicodeError,ValueError):return None
        if type(reply) is not dict or reply.pop('query',None)!=asdict(query):return None
        return reply

    def add(self,ref):
        query=Query(uuid4().hex,self.job,self.path,self.identity,ref)
        reply=self.exchange('append',query)
        if reply=={'result':'no delivery'}:return Signal.REFUSED
        if reply=={'result':'review'}:return Signal.PROMPT
        if reply=={'result':'verified'}:return ''
        return None

    def inspect_prompt(self,query):
        data=self.exchange('inspect',query)
        fields=('same_document','prompt_cleared','draft_preserved','disk_count','live_count')
        if type(data) is not dict or set(data)!=set(fields):return None
        if any(type(data[k]) is not bool for k in fields[:3]):return None
        if any(type(data[k]) is not int or data[k]<0 for k in fields[3:]):return None
        return Evidence(query,**data)
