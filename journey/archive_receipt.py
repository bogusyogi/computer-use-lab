"""Cooperating report fixture. In-memory receiver data outlives a lab worker only."""
import hashlib
import re
from threading import Lock

HEADER="X-CUA-Lab-Operation"


def valid(value):
    return type(value) is str and bool(re.fullmatch("[0-9a-f]{64}",value))


def identifier(binding):
    """Opaque correlation label derived separately from the approval fingerprint."""
    if not valid(binding):
        raise ValueError("invalid binding")
    return hashlib.sha256(("report-operation-v1/"+binding).encode()).hexdigest()


def matches(state, observed, operation):
    return valid(operation) and state=="archived" and observed==operation


class Receiver:
    """Keep the original untagged arm for negative controls."""
    def __init__(self):
        self.lock=Lock()
        self.log=[]
        self.visible=set()
        self.effects={}

    def submit(self,item,operation):
        with self.lock:
            if operation is not None:
                if (not valid(operation) or item in self.visible or item in self.log
                        or operation in self.effects.values()):
                    return False
                self.effects[item]=operation
            else:
                self.effects.pop(item,None)
            self.log.append(item)
            self.visible.add(item)
            return True

    def inspect(self,item):
        with self.lock:
            if item not in self.visible:
                return "open",""
            return "archived",self.effects.get(item,"")

    def restore_view(self):
        with self.lock:
            self.visible.clear()


    def history(self,item,operation):
        """Read the independent event and current projection under the same receiver lock."""
        if not valid(operation):raise ValueError("invalid operation identity")
        with self.lock:
            recorded=item in self.log and self.effects.get(item)==operation
            visible=item in self.visible
            return dict(recorded=recorded,visible=visible,same_operation=visible and recorded)
