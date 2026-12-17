"""Training-only lexical coverage augmentation; no evaluation vocabulary used."""
import itertools
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from features import normalize, signed_similarity
from fusion import Fusion


def masked_lexical(relations, pair, hidden):
    a,b = pair
    def compare(x,y):
        if normalize(x) in hidden or normalize(y) in hidden:
            return (0.,0.)
        return relations.compare(x,y)
    p,n = a
    q,m = b
    x,y = compare(p,m),compare(n,q)
    return (*compare(p,q),*compare(n,m),*((i+j)/2 for i,j in zip(x,y)))


def augmented_rows(relations, pair):
    """Enumerate all unique normalized cue-word masks, including no dropout."""
    words = sorted({normalize(w) for mention in pair for w in mention})
    char = signed_similarity(*pair)
    for flags in itertools.product((False,True),repeat=len(words)):
        hidden = {w for w,flag in zip(words,flags) if flag}
        yield np.concatenate((char,masked_lexical(relations,pair,hidden)))


class DropoutFusion(Fusion):
    def __init__(self, relations, *, C=1.0):
        super().__init__(relations,("character","lexical"),C=C)

    def fit(self,pairs,labels):
        pairs,labels = list(pairs),np.asarray(list(labels))
        if labels.shape != (len(pairs),) or set(labels.tolist()) != {0,1}:
            raise ValueError("expected aligned binary labels")
        rows,targets,weights = [],[],[]
        for pair,label in zip(pairs,labels):
            variants = list(augmented_rows(self.relations,pair))
            rows.extend(variants)
            targets.extend([label]*len(variants))
            weights.extend([1/len(variants)]*len(variants))
        model = make_pipeline(StandardScaler(),LogisticRegression(
            C=self.C,solver="lbfgs",max_iter=1000,random_state=0))
        model.fit(np.asarray(rows),targets,
                  standardscaler__sample_weight=weights,
                  logisticregression__sample_weight=weights)
        self.model = model
        return self
