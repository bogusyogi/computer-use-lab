"""Offline, single-use turn references. No speech, focus or service access."""
from dataclasses import dataclass
from threading import RLock


@dataclass(frozen=True)
class Origin:
    channel:str
    domain:str
    window:str
    surface:str
    revision:int
    question:int


@dataclass(frozen=True,eq=False)
class Ticket:
    """An in-process handle. Never reconstruct from serial and visible fields."""
    turn:int
    origin:Origin|None
    deadline:int


class Turns:
    """One live utterance per controller session. The provider supplies eligible references."""
    def __init__(self):
        self.serial=0
        self.open=None
        self.lock=RLock()

    def begin(self,origins,now,lifetime):
        with self.lock:
            self.serial+=1
            self.open=Ticket(self.serial,origins[0] if len(origins)==1 else None,now+lifetime)
            return self.open

    def cancel(self,ticket):
        with self.lock:
            if ticket is self.open:
                self.open=None

    def finish(self,ticket,live,now):
        """Admit for interpretation only. The application must still check before a change."""
        with self.lock:
            if self.open is not ticket or ticket is None:
                return 'stale'
            self.open=None
            if now>=ticket.deadline:
                return 'stale'
            origin=ticket.origin
            if (origin is None or len(live)!=1 or origin!=live[0]
                    or origin.domain not in ('report','screen')):
                return 'ask_scope'
            return origin.domain
