"""Negative semantic cases. Only use invented identifiers and stored inert views."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"allowance"))
from validate_views import frames, change, valid, validate

# These are contradictions in the read-only projection, independent of delivery order.
def faults():
    quiet=frames["ordinary"]
    def wrong(stage,field,value):
        yield stage+"."+field,change(quiet[stage],field,value)
    yield from wrong("archive_pending","next_view.next","observe")
    yield from wrong("note_pending","next_view.next","confirm")
    yield from wrong("lost_proof","next_view.next","held")
    yield from wrong("unselected","next_view.next","reconcile")
    yield from wrong("end","next_view.phase","choose")
    yield from wrong("archive_verified","next_view.phase","confirm")
    yield from wrong("archive_verified","next_view.generation",9007199254740993)
    yield from wrong("archive_pending","next_view.stop_epoch",9007199254740993)
    yield from wrong("archive_pending","next_view.choices",9007199254740993)
    yield from wrong("unselected","next_view.selection",0)
    yield from wrong("unselected","next_view.choices",0)
    yield from wrong("archive_pending","goal.effects.archive.permission","available")
    yield from wrong("archive_verified","goal.effects.archive.consumed",0)
    yield from wrong("end","goal.effects.note.key",quiet["end"]["goal"]["effects"]["archive"]["key"])
    yield from wrong("end","goal.effects.note.object","f"*64)
    yield from wrong("end","goal.effects.note.destination",None)
    yield from wrong("end","goal.effects.archive.payload",None)
    yield from wrong("end","goal.effects.archive.key",None)
    yield from wrong("end","goal.effects.note.permission","review")
    yield from wrong("end","next_view.selection",None)
    yield from wrong("note_pending","goal.open",[])
    yield from wrong("end","goal.effects.note.reserved",1)
    yield from wrong("end","goal.effects.archive.authorized",0)
    yield from wrong("end","goal.effects.note.available",True)
    yield from wrong("end","goal.effects.archive.consumed","1")
    yield from wrong("end","receipt",{})
    yield from wrong("end","goal.effects.note.raw","never present")
    yield from wrong("end","version","report-view/2")
    yield "review.next_view.phase",change(frames["expired"]["review"],"next_view.phase","ready")

if __name__=="__main__":
    import json
    print(json.dumps({label:{"schema":validate.is_valid(x),"combined":valid(x)} for label,x in faults()},indent=2))
