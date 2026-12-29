"""Recount only the pinned active Store experiment. No dependency on NOCA."""
import json
from pathlib import Path

data=json.loads(Path(__file__).with_name("store.json").read_text())
assert data["store_sha256"]=="26ee8cfa45cd6cbccf568210c9c1f4a772a89a6a87b6dae3298a70ea39b4b155"
rows={(r["case"],r["arm"]):r for r in data["rows"]}
assert len(rows)==len(data["rows"])==28
expected={
    # triples of budget grants, receiver attempts and accepted effects
    "early":("222","111","111","111"),
    "charged":("122","111","111","111"),
    "permission":("122","122","111","111"),
    "lost":("111","111","100","111"),
    "received":("111","111","111","111"),
    "stop":("111","000","000","000"),
    "host_rewind":("222","222","222","221")
}
for case,controls in expected.items():
    for arm,want in zip(("guest","shared_decision","host_dispatch","provider"),controls,strict=True):
        r=rows[case,arm]
        assert r["interrupted"] is True
        assert r["source_stop"]==(case=="stop") and not r["copy_stop"]
        assert r["copy_used"]==int(case in ("charged","permission","lost","received"))
        assert r["source_used"]==int(case!="stop")
        assert tuple(r[k] for k in ("charges","attempts","accepted"))==tuple(map(int,want))
        assert r["decision"]==("accepted" if r["accepted"] else "revoked" if case=="stop" else "unknown")
        if case=="received":assert r["restore"]=="read_receipt"
        if case in ("permission","lost") and arm in ("guest","shared_decision"):
            assert r["restore"]=="copied_answer"
assert rows["lost","provider"]["restore"]=="provider_retry"
print("28 active Store projections verified")
