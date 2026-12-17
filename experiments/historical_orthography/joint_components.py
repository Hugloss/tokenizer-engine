"""Joint modern-lexicon compound diagnostic; authored fixtures, not independent."""
from position_rules import fit, predict
from learned_rules import TRAIN

POS = [('lifstid','livstid'),('lifskraft','livskraft'),('hafsvatten','havsvatten'),
       ('brefpapper','brevpapper'),('qvarnsten','kvarnsten'),('lifbref','livbrev')]
NEG = ['chefslön','kaffekopp','stadshus','fiskbåt','qvistberg','dagstid','fara']
VOCAB = frozenset('liv hav brev kvarn tid kraft vatten papper sten chef lön kaffe kopp stad hus fisk båt qvist kvist berg dag tag fara vara'.split())

def candidates(rules, word, vocabulary, maximum=2, language='sv'):
    if maximum not in (1,2):
        raise ValueError('maximum must be 1 or 2')
    def forms(part):
        return ({part} | predict(rules,language,part)) & vocabulary
    result = set()
    for i in range(1,len(word)):
        for link in ('','s'):
            if not word[i:].startswith(link) or i+len(link)>=len(word):
                continue
            a,b=word[:i],word[i+len(link):]
            for x in forms(a):
                for y in forms(b):
                    if 0 < (x!=a)+(y!=b) <= maximum:
                        result.add(x+link+y)
    return result

def report(vocabulary,maximum):
    rules=fit(TRAIN)
    pos=[(t,candidates(rules,w,vocabulary,maximum)) for w,t in POS]
    neg=[candidates(rules,w,vocabulary,maximum) for w in NEG]
    return (sum(t in c for t,c in pos),sum(len(c) for _,c in pos)+sum(map(len,neg)),sum(map(bool,neg)))

if __name__=='__main__':
    assert report(VOCAB,1)==(5,6,1)
    assert report(VOCAB,2)==(6,7,1)
    assert report(VOCAB-{'liv'},2)==(3,4,1)
    assert report(frozenset(),2)==(0,0,0)
    print(report(VOCAB,1),report(VOCAB,2))
