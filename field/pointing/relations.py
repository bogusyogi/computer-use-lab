"""Additional deterministic reading of position and history. No dispatch."""
from collections import Counter
import re
from sources import point


def sole(xs):
    return xs[0]['n'] if len(xs)==1 else 'ask'


def refine(row, default):
    words=' '.join(re.findall(r"[a-z0-9']+",row['said'].lower().replace('’',"'")))
    items=row['screen']
    history=[e['n'] for e in row['before'] if e['did']=='click']
    ids=[o['n'] for o in items]
    if len(ids)!=len(set(ids)) or not all(i in ids for i in history):
        return 'ask','invalid'
    if any(e['did']=='undo' for e in row['before']):
        return default,'base'
    last=history[-1] if history else None
    prior=next((n for n in reversed(history) if n!=last),None)
    def has(pattern):
        return re.search(r"\b(?:"+pattern+r")\b",words)
    def pos(delta):
        i=ids.index(last)+delta
        return ids[i] if 0<=i<len(ids) else 'ask'
    def bottom(o):
        return o['y']+o['h']
    kinds=[k for k,v in point.KIND.items() if has(v)]
    relevant=[o for o in items if not kinds or o['kind'] in kinds]
    if has('not sure|cannot remember|no idea|don\'t know'):
        return 'ask','uncertain'
    # Separate chronological history from a neighboring position.
    if last and has("skip|miss out") and has("next") and has("after"):
        return pos(2),'skip'
    if prior and has(r"back to|previously|was on|was reading") and has("previously|before this|moment ago|just on"):
        return prior,'history'
    if prior and re.fullmatch(r"(?:the )?previous one(?: please)?",words) and prior!=pos(-1):
        return 'ask','history_or_neighbor'
    if history and has("keep coming back|most often"):
        ranked=Counter(history).most_common()
        if len(ranked)>1 and ranked[0][1]>ranked[1][1]:
            return ranked[0][0],'frequency'
        return 'ask','tied_frequency'
    if history and has(r"haven't|have not") and has("tried|had a go|opened"):
        return sole([o for o in items if o['n'] not in history]),'unvisited'
    if last and has('other') and len(relevant)==2 and last in [o['n'] for o in relevant] and not has('not'):
        return sole([o for o in relevant if o['n']!=last]),'pair'
    if last and len({o['x'] for o in items})==1 and not has('not|skip|except'):
        delta=has(r"(?:one|two|three) (?:further )?(?:up|down)|(?:up|down) (?:one|two|three)")
        if delta:
            w=delta.group().split()
            k=next(i for i,n in enumerate(('one','two','three'),1) if n in w)
            return pos(k if 'down' in w else -k),'offset'
    if has('next to last|next from last'):
        return (relevant[-2]['n'] if len(relevant)>=2 else 'ask'),'from_end'
    n=point.number(words)
    if n and n>0 and has('number') and n<=len(relevant):
        by_label=[o['n'] for o in relevant if str(n) in point.words(o['text'])]
        if by_label and by_label!=[relevant[n-1]['n']]:
            return 'ask','number_collision'
    if n and not kinds and re.fullmatch(r"(?:(?:click|select|open) )?(?:the )?\w+ one(?: please)?",words):
        counts=Counter(o['kind'] for o in items)
        if sum(c>=abs(n) for c in counts.values())>=2:
            return 'ask','mixed_order'
    if has('not'):
        if has(r'not the (?:top|bottom) one'):
            pool=[o for o in relevant if not has('not this|not that') or o['n']!=last]
            colours=[c for c in point.COLOURS if has(c)]
            if colours:
                pool=[o for o in pool if o['colour'] in colours]
            if pool:
                extreme=(min if has('not the top') else max)(o['y'] for o in pool)
                return sole([o for o in pool if o['y']!=extreme]),'exclude_edge'
        if has('other') and kinds:
            rejected=[c for c in point.COLOURS if has('not the '+c)]
            if rejected:
                return sole([o for o in relevant if o['colour'] not in rejected]),'exclude_colour'
        excluded=has(r'not the ([a-z]+) one')
        if excluded and any(excluded[1] in point.words(o['text']) for o in relevant):
            pool=[o for o in relevant if excluded[1] not in point.words(o['text'])]
            positive=words.split('not the ')[0].split()
            clues=[w for w in positive if w not in point.STOP and
                   any(w in point.words(o['text']) for o in relevant)]
            if clues:
                pool=[o for o in pool if all(w in point.words(o['text']) for w in clues)]
            return sole(pool),'negated_qualifier'
    if has('square') and default=='ask':
        return sole([o for o in relevant if abs(o['w']-o['h'])<=.05*max(o['w'],o['h'])]),'square'
    if has('banner') and default=='ask':
        return sole([o for o in relevant if o['w']>=4*o['h'] and o['w']>600]),'banner'
    if has('right down at the|very bottom') and has('bottom') and relevant:
        return sole([o for o in relevant if bottom(o)==max(map(bottom,relevant))]),'bottom'
    return default,'base'
