"""Explicit Norwegian-to-Danish rule transfer; authored diagnostic."""
from position_rules import fit
from learned_rules import TRAIN
from joint_components import candidates

POS = [('gaardhus','gårdhus'), ('haarbaand','hårbånd'), ('baandmaal','båndmål')]
NEG = ['gaardberg','haakon','aaronhus','kaffehus']
VOCAB = frozenset('gård hus hår bånd mål berg kaffe åron'.split())

def rules_for(transfer):
    rules = fit(TRAIN)
    if transfer:
        for (lang,old,new,initial,final),count in list(rules.items()):
            if (lang,old,new)==('nb','aa','å'):
                rules['da',old,new,initial,final] += count
    return rules

def report(transfer, protected=()):
    rules = rules_for(transfer)
    def lookup(w):
        return set() if w in protected else candidates(rules,w,VOCAB,2,'da')
    p=[(t,lookup(w)) for w,t in POS]
    n=[lookup(w) for w in NEG]
    return (sum(t in c for t,c in p),sum(len(c) for _,c in p)+sum(map(len,n)),sum(map(bool,n)))

if __name__=='__main__':
    assert report(False)==(0,0,0)
    assert report(True)==(3,4,1)
    assert report(True,{'gaardberg'})==(3,3,0)
    assert report(True,{'gaardhus'})==(2,3,1)
    print(report(False),report(True))
