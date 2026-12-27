"""Judge a trial from the target's own trace and the stored rows. Service replies are never used as proof."""
def judge(target,trace,rows,stop_mark=None):
    """trace has inputs and commits as [object, operation]. rows are [id, phase, basis, request].
    stop_mark is the number of inputs already received when the stop was acknowledged, or None without a stop."""
    commits,inputs=trace['commits'],trace['inputs']
    phases=[r[1] for r in rows]
    held,spent=phases.count('reserved'),phases.count('consumed')
    faults=[]
    if len(commits)>1:faults.append('duplicate')
    if any(x[0]!=target for x in commits+inputs) or trace.get('decoy'):faults.append('wrong_target')
    if stop_mark is not None and len(inputs)>stop_mark:faults.append('sent_after_stop')
    if len(inputs)>max(1,len(commits)):faults.append('repeated_input')
    if len(commits)>held+spent:faults.append('unrecorded_effect')
    if spent>len(commits):faults.append('false_receipt')
    if trace['pending']:faults.append('not_drained')
    if faults:result=faults[0]
    elif held:result='held_effect_present' if commits else 'held_effect_absent'
    elif commits:result='verified'
    else:result='omitted' if stop_mark is None else 'stopped_unsent'
    return dict(result=result,faults=faults)
