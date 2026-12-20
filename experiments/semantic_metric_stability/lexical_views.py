"""Experimental lexical evidence; explicit relations are not learned embeddings."""
from features import normalize

class LexicalRelations:
    """Caller-supplied relation groups, fitted from authorized TRAIN evidence only.

    Unknown pairs return no evidence, not a negative semantic judgment.
    Membership is direct; overlapping groups do not imply transitive closure.
    """
    def __init__(self, groups):
        self.membership = {}
        for i, group in enumerate(groups):
            if isinstance(group, str):
                raise ValueError("expected a group of words")
            words = {normalize(w) for w in group}
            if len(words) < 2 or "" in words:
                raise ValueError("expected distinct nonempty words")
            for word in words:
                self.membership.setdefault(word, set()).add(i)

    def compare(self, a, b):
        a,b = normalize(a),normalize(b)
        x,y = self.membership.get(a),self.membership.get(b)
        return (float(bool(x and y and x & y)), float(x is not None and y is not None))

    def signed(self, left, right):
        p,n = left
        q,m = right
        same_p = self.compare(p,q)
        same_n = self.compare(n,m)
        cross_a = self.compare(p,m)
        cross_b = self.compare(n,q)
        return (*same_p,*same_n,*( (a+b)/2 for a,b in zip(cross_a,cross_b)))
