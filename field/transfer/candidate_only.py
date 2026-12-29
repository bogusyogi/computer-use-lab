"""Add development predictions without rerunning untouched baselines."""
from evaluate import BASE, grade, stats, prepare, offline
from contextual import Contextual
import json
import sys

if __name__=='__main__':
    sys.addaudithook(offline)
    original=json.loads((BASE/'A-before.json').read_text())
    events=[grade(row,Contextual) for row in prepare('A')]
    eligible=[e for i,e in enumerate(events)
              if original['events']['GuardedPlanner'][i]['got']!='unavailable']
    print(json.dumps(dict(events=events,all=stats(events),paired=stats(eligible)),separators=(',',':')))
