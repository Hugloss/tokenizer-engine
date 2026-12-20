"""Authored Scandinavian spelling controls, not translation evaluation."""
from position_rules import fit
from learned_rules import TRAIN
from joint_components import candidates

POS = [('baathus','båthus'),('haarborste','hårborste'),
       ('gaardsarbeid','gårdsarbeid'),('baatgaard','båtgård')]
NEG = ['haakon','saarinen','gaardberg','aaronhus']
VOCAB = frozenset('båt hus hår borste gård arbeid berg åron'.split())

def report(language, vocabulary=VOCAB):
    rules = fit(TRAIN)
    pos = [candidates(rules,w,vocabulary,2,language) for w,t in POS]
    neg = [candidates(rules,w,vocabulary,2,language) for w in NEG]
    return (sum(t in c for (_,t),c in zip(POS,pos)),
            sum(map(len,pos+neg)),sum(map(bool,neg)))

if __name__ == '__main__':
    assert report('nb') == (4,5,1)
    assert report('sv') == (0,0,0)
    assert report('da') == (0,0,0)
    assert report('nb',VOCAB-{'gård'}) == (2,2,0)
    print(report('nb'))
