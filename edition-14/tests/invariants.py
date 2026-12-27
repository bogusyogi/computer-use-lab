"""Selected checks that require multiple already-typed protocol 3 records.
Illustrations only. A real device also authenticates identities, grants and live data.
"""
def require(ok, name):
    if not ok:
        raise ValueError(name)


def balances(rows, reservations=None):
    seen, pending, requirements = set(), set(), set()
    for x in rows:
        require(x['id'] not in seen and x['requirement'] not in requirements, 'duplicate allowance')
        seen.add(x['id'])
        requirements.add(x['requirement'])
        require(x['reserved'] + x['consumed'] <= x['authorized'], 'overspent')
        require(x['reserved'] == len(set(x['pending'])) == len(x['pending']), 'pending count')
        require(not pending.intersection(x['pending']), 'operation counted twice')
        pending.update(x['pending'])
    if reservations is not None:
        require(set(reservations) == pending and len(reservations) == len(pending), 'status reservations')


def same_row(earlier, later):
    for k in ('id','requirement','binding','authorized'):
        require(earlier[k] == later[k], 'allowance changed: '+k)
    require(earlier['consumed'] <= later['consumed'], 'consumed decreased')


def authorize(row, requirement, allowance_id, actual_effect):
    """actual_effect comes from live resolution of canonical verb, object and operands."""
    balances([row])
    require(row['requirement'] == requirement and row['id'] == allowance_id, 'wrong allowance')
    require(row['binding'] == actual_effect, 'binding drift')
    require(row['reserved'] + row['consumed'] < row['authorized'], 'slot exhausted')


def status_ok(opened, status):
    rows = status['allowances']
    balances(rows, status['reservations'])
    by_id = {x['id']:x for x in rows}
    require(set(by_id) == {x['id'] for x in opened['allowances']}, 'scope changed')
    for k in ('task','session','v'):
        require(status[k] == opened[k], 'status context')
    for initial in opened['allowances']:
        same_row(initial, by_id[initial['id']])
    if 'receipt' in status:
        r = status['receipt']
        require(r['seq'] <= status['seq'], 'future receipt')
        for k in ('task','session','v'):
            require(r[k] == status[k], 'receipt context')
        old = r['allowance']
        balances([old])
        require(old['id'] in by_id and r['requirement'] == old['requirement'], 'orphan receipt')
        same_row(old, by_id[old['id']])


def check_result(opened, before, act, reply):
    """For a single live proposal with no intervening change to the session."""
    r = reply['receipt']
    for k in ('session','task','v'):
        require(len({x[k] for x in (opened,before,act,reply,r)}) == 1, 'session mismatch')
    require(reply['request_id'] == r['request_id'] == act['request_id'], 'request mismatch')
    for k in ('surface','policy_rev','intent_rev','lease_epoch','view_epoch','snapshot'):
        require(before[k] == act[k], 'old proposal: '+k)
    gate = r['gate']
    require(gate['policy_rev'] == act['policy_rev'] == opened['policy_rev'], 'policy changed')
    bounds = opened['limits']
    require(gate['operating_profile'] == bounds['operating_profile'], 'profile changed')
    for k in ('placement','interaction'):
        require(r['route'][k] == bounds[k], 'route changed')
    require(r['interruption']['prompts'] + r['interruption']['remaining'] == bounds['budget']['max_prompts'],
            'prompt drift')
    original = [a for a in opened['allowances'] if a['id'] == act['allowance_id']]
    require(len(original)==1, 'no unique binding')
    row = r['allowance']
    balances([row])
    same_row(original[0], row)
    require(act['requirement']==r['requirement']==row['requirement'], 'requirement changed')
    if r['dispatch']=='unknown':
        require(r['operation'] in row['pending'] and r['operation'] in r['goal']['uncertain'], 'untracked write')
    if r['effect']=='confirmed':
        require(r['operation'] not in row['pending'] and row['consumed']>original[0]['consumed'], 'no spend')
    fresh = reply['next_view']
    if fresh.get('state') == 'unavailable':
        return
    for k in ('session','task','request_id','surface','v','policy_rev','intent_rev','lease_epoch'):
        require(fresh[k] == act[k], 'next view context: '+k)
    require(fresh['scope'] == before['scope'], 'next view scope')
    require(fresh['view_epoch'] > before['view_epoch'] and fresh['snapshot'] != before['snapshot'], 'stale view')
    require(all(n['ref'].startswith(fresh['snapshot']+':') for n in fresh['nodes']), 'old ref')
