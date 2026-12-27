"""Reconstruct the recorded CPU classifier from identical catalogs. Never load pickled estimators."""
import rank,json,sys
from pathlib import Path
import numpy as np
ref=json.loads(Path('rankings.json').read_text())
load=rank.train
def train(pairs):
    f,info=load(pairs)
    parts=dict(zip(f.__code__.co_freevars,[x.cell_contents for x in f.__closure__]))
    fitted.update(parts)
    return f,info
fitted={}
rank.train=train
actual=rank.evaluate(json.load(open('locales.json')),list(map(Path,sys.argv[1:3])))
assert ref['metadata']['inventory_hash']==actual['metadata']['inventory_hash']
for a,b in zip(actual['groups'],ref['groups'],strict=True):
    assert a['questions']==b['questions']
tf=fitted['tf']
clf=fitted['clf']
target=Path(sys.argv[3])
np.savez_compressed(target,terms=np.asarray(tf.get_feature_names_out(),dtype=str),idf=tf.idf_,weights=clf.coef_,bias=clf.intercept_,classes=clf.classes_)
with np.load(target,allow_pickle=False) as saved:
    assert np.array_equal(saved['weights'],clf.coef_)
    print(saved['weights'].shape,sum(len(g['questions']) for g in actual['groups']))
