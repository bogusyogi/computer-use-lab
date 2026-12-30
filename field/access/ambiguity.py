"""Group by evidence available to the consumer, withholding scenario labels and OS events."""
from collections import defaultdict
import json
from pathlib import Path
from continuity import plan
groups=defaultdict(list)
for task,line in zip(plan(),Path(__file__).with_name('paired.jsonl').read_text().splitlines(),strict=True):
    mode,pos,k,version,page,poll,_,_=json.loads(line)
    if task!=(mode,pos,k):raise ValueError('schedule')
    groups[mode,pos,json.dumps([page,poll])].append(k)
for key,cases in groups.items():
    allowed=[k for k in cases if k in ('steady','counter','reorder','other_tab_edit')]
    held=[k for k in cases if k not in allowed]
    if allowed and held:print(*key,allowed,held)
