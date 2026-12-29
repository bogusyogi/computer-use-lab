"""Host side of the Python-to-JavaScript ordering experiment. One local pipe only."""
import json
import sys
from inconsistent import frames, faults, valid

if __name__=="__main__":
    # This boundary emits only schema-checked inert data. A refusal becomes an
    # empty response, which must consume its own ticket and nothing else.
    def checked(row):
        return row if valid(row) else None
    wire={case:{name:checked(row) for name,row in trace.items()} for case,trace in frames.items()}
    rejected={key:checked(row) for key,row in faults()}
    if any(x is not None for x in rejected.values()):raise RuntimeError("inconsistent input admitted")
    if any(x is None for trace in wire.values() for x in trace.values()):raise RuntimeError("lost example")
    json.dump(dict(traces=wire,invalid=rejected),sys.stdout,allow_nan=False,separators=(",",":"))
