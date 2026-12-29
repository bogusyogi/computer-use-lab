"""Run from repo root. Produce the manifest on stdout."""
import hashlib, json
from pathlib import Path
from collections import Counter
root = Path('field/turns')
sources = json.loads((root/'necessity.json').read_text())['source_hashes']
holdout = set('plain crash_after_archive crash_while_sending restored_after_archive taken_back_in_takeover cancel_before cancel_after asked_twice'.split())
cases = Counter()
rows = []
for name, digest in sorted(sources.items()):
    p = Path('results/final/journey')/name
    assert hashlib.sha256(p.read_bytes()).hexdigest() == digest
    for n, row in enumerate(json.loads(p.read_text())['rows']):
        if row['arm'] == 'service' and row.get('talk'):
            case = row['case']
            cases[case] += 1
            rows.append([name,n,case,'test' if case in holdout else 'dev'])
assert len(sources)==18 and len(cases)==16 and set(cases.values())=={18}
assert holdout <= cases.keys()
print(json.dumps(dict(sources=sources,labels=hashlib.sha256((root/'labels.json').read_bytes()).hexdigest(), rows=rows),sort_keys=True))
