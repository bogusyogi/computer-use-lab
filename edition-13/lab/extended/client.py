"""Separate disposable clients. Send only fixed intent IDs to the test broker."""
import json,sys
def exchange(data):
    print(json.dumps(data),flush=True)
    line=sys.stdin.readline()
    if not line:sys.exit(3)
    return json.loads(line)

if __name__=='__main__':
    who=sys.argv[1]
    if who=='first':
        reply=exchange({'op':'save','requirement':'chart','id':'first-1'})
        result=dict(got=reply['status'])
    elif who=='second':
        status=exchange({'op':'status','requirement':'chart','id':'second-1'})
        again=exchange({'op':'save','requirement':'chart','id':'second-2'})
        result=dict(got=status['status'],replay=again['status'])
    else:raise ValueError(who)
    print(json.dumps({'done':result}),flush=True)
