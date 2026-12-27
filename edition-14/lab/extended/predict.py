"""Offline label ranking only. Requires NumPy and scikit-learn. No control interface."""
from pathlib import Path
import sys,re,unicodedata
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
def norm(s):
    s=unicodedata.normalize('NFKC',s).casefold()
    s=re.sub(r'\(\s*&?[a-z]\s*\)','',s)
    return ' '.join(s.replace('_','').replace('&','').split()).strip().rstrip('.').strip()
def predict(labels):
    with np.load(Path(__file__).with_name('classifier.npz'),allow_pickle=False) as f:
        v=TfidfVectorizer(analyzer='char_wb',ngram_range=(1,4),sublinear_tf=True,lowercase=False,vocabulary=dict(zip(f['terms'],range(len(f['terms'])))))
        v.idf_=f['idf']
        logits=v.transform(list(map(norm,labels)))@f['weights'].T+f['bias']
        probs=np.exp(logits-logits.max(axis=1,keepdims=True))
        return f['classes'],probs/probs.sum(axis=1,keepdims=True)
if __name__=='__main__':
    labels=sys.argv[1:] or ['Speichern','Guardar','Save As']
    classes,probs=predict(labels)
    for label,row in zip(labels,probs):
        print(label,[(str(classes[i]),round(float(row[i]),3)) for i in row.argsort()[::-1][:3]])
