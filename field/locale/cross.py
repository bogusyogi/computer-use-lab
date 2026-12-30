"""Exclude both app and language prefix from donated catalogue entries."""
from evaluate import sources,propose,grade
from collections import defaultdict,Counter
import re,json,sys
def family(locale):
    return re.split('[-_@.]',locale.lower())[0]
def main():
    info,rows,_=sources()
    english=info['vocabulary_ids']
    stats=defaultdict(Counter)
    for row in rows:
        app,locale=row['app'],row['locale']
        index=defaultdict(set)
        for other in rows:
            if other['app']==app or family(other['locale'])==family(locale):continue
            for key,values in other['mapping']:index[key].update(values)
        labels=[k for k,v in row['deck']]
        ids=[v for k,v in row['deck']]
        receipt=[]
        for i in range(len(english)):
            choice=propose(english,index,{},labels,i,'foreign')
            actual=ids.index(i) if i in ids else None
            result=grade(actual,choice)
            stats['all'][result]+=1
            stats[app][result]+=1
            receipt.append(-1 if choice is None else choice)
        print(json.dumps([app,locale,receipt],separators=(',',':')))
    assert sum(stats['all'].values())==4788
    print(json.dumps(stats,indent=1),file=sys.stderr)
if __name__=='__main__':main()
