"""Two independent, small intent models, with JSON-lines and SQLite bindings."""
import sys,json,sqlite3,time
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import MultinomialNB

samples={'Lines':['display lines','number each row','show line numbers','enable numbered rows','turn on line numbering'],
         'Wrap':['enable wrap','fit text inside margin','turn word wrap on','wrap long rows','break long lines'],
         'Indent':['indent automatically','smart indentation','automatic indent','auto indent text','keep indentation']}
prompts={'Lines':['show lines','display row numbers','number the lines','enable line numbering','label every row','turn on numbered rows'],
         'Wrap':['wrap text','break up long rows','wrap lines','fit text to margin','enable word wrap','keep text inside margin'],
         'Indent':['use auto indent','keep indentation on','automatic indentation','indent my text','smart indent','enable auto indentation']}
def train(kind):
    pairs=[(t,label) for label,examples in samples.items() for t in examples]
    x,y=zip(*pairs)
    if kind=='nb':model=make_pipeline(TfidfVectorizer(),MultinomialNB())
    else:model=make_pipeline(TfidfVectorizer(analyzer='char_wb',ngram_range=(2,4)),KNeighborsClassifier(n_neighbors=1,metric='cosine'))
    return model.fit(x,y)

def solve(model,req):
    label=str(model.predict([req['task']])[0])
    return dict(label=label,proposal=req['options'].get(label),epoch=req['epoch'])

if __name__=='__main__':
    model=train(sys.argv[1])
    if sys.argv[2]=='lines':
        for msg in sys.stdin:print(json.dumps(solve(model,json.loads(msg))),flush=True)
    else:
        db=sqlite3.connect(sys.argv[3],timeout=5)
        while True:
            row=db.execute("SELECT id, request FROM q WHERE reply IS NULL ORDER BY id LIMIT 1").fetchone()
            if row is None:
                time.sleep(.005)
                continue
            if row[1]=='stop':break
            with db:db.execute('UPDATE q SET reply=? WHERE id=?',(json.dumps(solve(model,json.loads(row[1]))),row[0]))

